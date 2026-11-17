"""Audit a corpus release for wrong or confusable structured facts (no LLM calls).

Converted infoboxes, tables and match boxes can be wrong in ways that read as
true (a Golden Boot row labelled "Golden Ball", shoot-out takers listed as
scorers, two cities paired as if one were a stadium). This audit checks every
structured line against internal invariants and against an independent reference
table, and lists lines that need a human look:

  A. match lines: listed goals per side equal the score;
  B. standings rows: Pld = W + D + L, GD = GF − GA, Pts = win points × W + D;
  C. infobox Champions / Runners-up agree with the final's match line;
  D. award lines (Golden Ball / Boot / Glove, Yashin Award) name the reference winner;
  E. the sum of the goal-scorer list equals the infobox goal total;
  F. infobox host, champion, runner-up, goal total and final score equal the reference
     (``benchmark/annotations/reference_facts.json``, compiled independently of the corpus);
  G. residue: footnote digits after names, byte-order marks, duplicated words.

Example:
    python -m scripts.audit_corpus --corpus-version v1.1
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.io_utils import corpus_paths, load_json, load_jsonl

MATCH_RE = re.compile(r"^(?P<title>\d{4} FIFA World Cup) – (?P<stage>.*?) ?match on (?P<date>[^:]+): (?P<home>.+?) "
                      r"(?P<hs>\d+)–(?P<as>\d+)(?P<extra> \([^)]*\))? (?P<away>[^.]+?)\.(?P<rest>.*)$")
MINUTE_RE = re.compile(r"\d+(?:\+\d+)?'")
STANDING_RE = re.compile(r"Pld: (\d+); W: (\d+); D: (\d+); L: (\d+); GF: (\d+); GA: (\d+); GD: ([+−-]?\d+); Pts: (\d+)")
AWARD_RE = re.compile(r"(?:^|; |— |\n)(Golden Ball|Golden Boot|Golden Shoe|Golden Glove|Yashin Award)"
                      r"(?: Award| Winner)?: ([^;.\n]+)")


def norm(name: str) -> str:
    name = re.sub(r"\(.*?\)|\[.*?\]", "", name)
    name = re.sub(r"\s+\d+ (?:goals?|assists?)\b.*$", "", name)  # "Kylian Mbappé 8 goals, 2 assists"
    return re.sub(r"\s+", " ", name).strip().casefold()


def parse_match(line):
    match = MATCH_RE.match(line)
    if not match:
        return None
    item = match.groupdict()
    item["hs"], item["as"] = int(item["hs"]), int(item["as"])
    goals = re.search(r"Goals – (.*?)(?: Penalties:| Venue:|$)", item["rest"])
    item["home_goals"] = item["away_goals"] = None
    if goals:
        text = goals.group(1)
        marker = f"; {item['away'].strip()}: "
        if text.startswith(item["home"].strip() + ": ") and marker in text:
            home_part, away_part = text[len(item["home"].strip()) + 2:].split(marker, 1)
            item["home_goals"] = len(MINUTE_RE.findall(home_part))
            item["away_goals"] = len(MINUTE_RE.findall(away_part))
    penalties = re.search(r"Penalties: .*? (\d+)–(\d+) ", item["rest"])
    item["pens"] = (int(penalties.group(1)), int(penalties.group(2))) if penalties else None
    return item


def winner(match):
    if match["pens"]:
        home_wins = match["pens"][0] > match["pens"][1]
    elif match["hs"] != match["as"]:
        home_wins = match["hs"] > match["as"]
    else:
        return None, None
    return (match["home"], match["away"]) if home_wins else (match["away"], match["home"])


def audit(chunks, reference, stats=None):
    """Return issues by check; ``stats`` (a Counter) records how many items each check examined."""
    stats = stats if stats is not None else Counter()
    issues = defaultdict(list)
    by_year = defaultdict(list)
    for chunk in chunks:
        for line in chunk["text"].split("\n")[1:]:
            by_year[chunk["year"]].append((chunk["chunk_id"], chunk["section"], line))
    seen_lines = set()
    for year, lines in sorted(by_year.items(), key=lambda kv: kv[0] or 0):
        title = f"{year} FIFA World Cup"
        infobox = {}
        finals = []
        scorer_total, scorer_lines = 0, 0
        for chunk_id, section, line in lines:
            if (year, line) in seen_lines:  # sentence overlap repeats lines; audit each once
                continue
            seen_lines.add((year, line))
            if line.startswith(title + " – ") and " match on " not in line and ": " in line:
                key, value = line[len(title) + 3:].split(": ", 1)
                infobox[key] = value.rstrip(".")
            match = parse_match(line) if " match on " in line else None
            if " – " in line and " match on " in line:
                stats["match lines"] += 1
                stats["match lines parsed"] += bool(match)
            if match:
                stats["A. scores compared with listed goals"] += match["home_goals"] is not None
                if match["home_goals"] is not None and (match["home_goals"], match["away_goals"]) != (match["hs"], match["as"]):
                    issues["A. match goals ≠ score"].append(
                        f"{chunk_id}: {match['home']} {match['hs']}–{match['as']} {match['away']} but listed goals "
                        f"{match['home_goals']}–{match['away_goals']}")
                if re.fullmatch(r"(Knockout stage > )?Final|.*> Final", section) or match["stage"].strip().endswith("Final"):
                    finals.append(match)
            standing = STANDING_RE.search(line)
            if standing:
                stats["B. standings rows checked"] += 1
                pld, w, d, l, gf, ga, gd, pts = standing.groups()
                pld, w, d, l, gf, ga, pts = map(int, (pld, w, d, l, gf, ga, pts))
                gd = int(gd.replace("−", "-"))
                win_points = 3 if year and year >= 1994 else 2
                problems = []
                if pld != w + d + l:
                    problems.append("Pld ≠ W+D+L")
                if gd != gf - ga:
                    problems.append("GD ≠ GF−GA")
                if pts != win_points * w + d:
                    problems.append(f"Pts ≠ {win_points}W+D")
                if problems:
                    issues["B. standings arithmetic"].append(f"{chunk_id}: {', '.join(problems)} | {line[:140]}")
            scorers = re.match(r"^(?:(\d+) (?:own )?goals?|(Own goals?)): ", line, re.I)
            if scorers and section.endswith("Goalscorers"):
                scorer_total += int(scorers.group(1)) if scorers.group(1) else 1
                scorer_lines += 1
            for award, name in AWARD_RE.findall(line):
                award = "Golden Boot" if award == "Golden Shoe" else ("Golden Glove" if award == "Yashin Award" else award)
                expected = reference.get(str(year), {}).get(award)
                if expected is None or not name.strip() or name.strip().startswith(("Awarded", "Winner")):
                    continue
                stats["D. award lines checked"] += 1
                if norm(name) not in {norm(e) for e in expected}:
                    issues["D. award line ≠ reference winner"].append(
                        f"{chunk_id}: '{award}: {name.strip()}' (reference: {', '.join(expected)}) | {line[:120]}")
            for award_value in re.findall(r"(?:Golden|Silver|Bronze) (?:Ball|Boot|Shoe|Glove)[^:;]*: ([^;.]+)", line):
                if re.search(r"[A-Za-zÀ-ž] \d{1,2}$", award_value.strip()):
                    issues["G. residue: digit after a name"].append(f"{chunk_id}: {award_value.strip()} | {line[:120]}")
            if "﻿" in line:
                issues["G. residue: byte-order mark"].append(f"{chunk_id}: {line[:100]}")
            dup = re.search(r"\b([A-Z][a-z]{3,})\s+\1\b", line)
            if dup:
                issues["G. residue: duplicated word"].append(f"{chunk_id}: '{dup.group(0)}' | {line[:120]}")
        ref = reference.get(str(year))
        for key, award in (("Best player", "Golden Ball"), ("Best goalkeeper", "Golden Glove"),
                           ("Top scorer", "Golden Boot"), ("Top scorer(s)", "Golden Boot")):
            expected = (ref or {}).get(award)
            if infobox.get(key) and expected:
                stats["D. infobox award fields checked"] += 1
                if not any(norm(e) in norm(infobox[key]) for e in expected):
                    issues["D. infobox award field ≠ reference"].append(
                        f"{year}: infobox {key} '{infobox[key]}', reference {award} {expected}")
        for match in finals[-1:]:
            stated = re.search(r"Winner: ([^.(]+)", match["rest"])
            computed, _ = winner(match)
            stats["A. winner clauses checked"] += bool(stated)
            if stated and computed and norm(stated.group(1)) != norm(computed):
                issues["A. winner clause ≠ score"].append(f"{year}: Winner '{stated.group(1)}' vs score → {computed}")
        final = finals[-1] if finals else None
        if final:
            stats["C/F. final match lines found"] += 1
            won, lost = winner(final)
            for key, expected in (("Champions", won), ("Runners-up", lost)):
                value = infobox.get(key)
                if value and expected and norm(expected) not in norm(value):
                    issues["C. infobox ≠ final match"].append(f"{year}: {key} '{value}' but final line gives {expected}")
        if ref:
            stats["F. tournaments compared with reference"] += 1
            stats["E. scorer lists summed"] += bool(scorer_lines)
            for key, field in (("Champions", "champion"), ("Runners-up", "runner_up")):
                value = infobox.get(key)
                if value is None:
                    issues["F. missing infobox field"].append(f"{year}: no infobox {key}")
                elif norm(ref[field]) not in norm(value):
                    issues["F. infobox ≠ reference"].append(f"{year}: {key} '{value}', reference {ref[field]}")
            host = infobox.get("Host country") or infobox.get("Host countries")
            if host is None or not all(norm(h) in norm(host) for h in ref["hosts"]):
                issues["F. infobox ≠ reference"].append(f"{year}: host '{host}', reference {ref['hosts']}")
            goals = infobox.get("Goals scored")
            if goals is None or int(re.sub(r"\D", "", goals.split("(")[0]) or -1) != ref["goals"]:
                issues["F. infobox ≠ reference"].append(f"{year}: goals scored '{goals}', reference {ref['goals']}")
            if scorer_lines and scorer_total != ref["goals"]:
                issues["E. scorer list total ≠ tournament goals"].append(
                    f"{year}: goal-scorer lines sum to {scorer_total}, reference total {ref['goals']}")
            if ref.get("final"):
                if not final:
                    issues["F. final match line missing"].append(f"{year}: no final match line found")
                else:
                    won, _ = winner(final)
                    score = "–".join(map(str, sorted((final["hs"], final["as"]), reverse=True)))
                    expected = ref["final"]
                    if norm(won or "") != norm(ref["champion"]) or score != expected["score"] or \
                            (expected.get("pens") and final["pens"] and
                             "–".join(map(str, sorted(final["pens"], reverse=True))) != expected["pens"]):
                        issues["F. final line ≠ reference"].append(
                            f"{year}: final line {final['home']} {final['hs']}–{final['as']} {final['away']}"
                            f"{' pens ' + str(final['pens']) if final['pens'] else ''}; reference {ref['champion']} {expected}")
    return issues


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus-version", default="v1.1")
    parser.add_argument("--reference", default="benchmark/annotations/reference_facts.json")
    parser.add_argument("--out", default="outputs/results/corpus_v1_1/audit")
    args = parser.parse_args(argv)
    chunks = load_jsonl(str(corpus_paths(args.corpus_version)["chunks"]))
    reference = load_json(str(PROJECT_ROOT / args.reference))["tournaments"]
    stats = Counter()
    issues = audit(chunks, reference, stats)
    acknowledged = load_json(str(PROJECT_ROOT / args.reference)).get("acknowledged", {})
    accepted = defaultdict(list)
    for name in list(issues):
        for item in list(issues[name]):
            reason = next((why for key, why in acknowledged.items() if key in item), None)
            if reason:
                issues[name].remove(item)
                accepted[name].append(f"{item} — acknowledged: {reason}")
        if not issues[name]:
            del issues[name]
    out = PROJECT_ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / f"audit_{args.corpus_version}.json").write_text(
        json.dumps({"corpus_version": args.corpus_version, "checked": stats, "issues": issues,
                    "acknowledged": accepted}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    lines = [f"# Corpus audit: {args.corpus_version}", "", f"{len(chunks)} chunks; reference: `{args.reference}`.", "",
             "## Coverage of the checks", "", "| Check | Items |", "|---|---:|"]
    lines += [f"| {key} | {value} |" for key, value in sorted(stats.items())] + [""]
    if not issues:
        lines += ["## Open issues", "", "None.", ""]
    for name in sorted(issues):
        lines += [f"## {name} ({len(issues[name])})", ""] + [f"- {item}" for item in issues[name]] + [""]
    if accepted:
        lines += ["## Acknowledged (checked by hand, not conversion errors)", ""]
        lines += [f"- {name}: {item}" for name in sorted(accepted) for item in accepted[name]] + [""]
    (out / f"audit_{args.corpus_version}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for key, value in sorted(stats.items()):
        print(f"checked {key}: {value}")
    for name in sorted(issues):
        print(f"OPEN {name}: {len(issues[name])}")
    print(f"acknowledged: {sum(len(v) for v in accepted.values())}")
    print("Results:", out)
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
