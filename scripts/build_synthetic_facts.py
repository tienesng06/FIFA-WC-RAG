"""Synthetic benchmark, step 1: fact list and answerability strata (no LLM calls).

Facts come from ``benchmark/annotations/reference_facts.json`` (compiled independently of
both corpora). For every fact this script finds candidate sentences in corpora v1 and v1.1
and decides which state the fact explicitly, using the rule of
``benchmark/annotations/v1_acceptable_passages.json`` (``criterion``):

* the sentence is in the tournament's own article, or in another article only when it
  names the tournament year;
* no inference from outside knowledge; "top scorer" / "best player" / "best goalkeeper"
  do not name the Golden Boot / Ball / Glove.

Subcommands:

``candidates``
    Write every candidate sentence per fact and corpus with an automatic decision:
    ``accept`` (unambiguous structured line in the tournament's own article),
    ``reject`` (infobox line that does not name the award) or ``review`` (everything else,
    decided by a person). Output is a working file, not an annotation.
``refresh``
    Recompute, in an existing facts file, each quote's ``found_in`` and each fact's
    per-corpus answerability and ``stratum`` (both / v1.1-only / v1-only / neither).
    Run it after any edit of the quotes.

Example:
    python -m scripts.build_synthetic_facts candidates --out outputs/logs/synthetic_candidates.json
    python -m scripts.build_synthetic_facts refresh --facts benchmark/synthetic/facts.json
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.io_utils import corpus_paths, load_jsonl

CORPORA = ("v1", "v1.1")
REFERENCE = "benchmark/annotations/reference_facts.json"

# Answer variants for grading and candidate search. Surnames are listed only when no
# other reference fact uses the same surname (Gerd / Thomas Müller are kept full).
ALIASES = {
    "United States": ["USA", "United States of America"],
    "South Korea": ["Korea Republic", "Republic of Korea"],
    "West Germany": ["FR Germany", "Federal Republic of Germany"],
    "Netherlands": ["Holland"],
    "Guillermo Stábile": ["Stábile"],
    "Oldřich Nejedlý": ["Nejedlý"],
    "Leônidas": ["Leônidas da Silva"],
    "Ademir": ["Ademir de Menezes", "Ademir Marques de Menezes"],
    "Sándor Kocsis": ["Kocsis"],
    "Just Fontaine": ["Fontaine"],
    "Eusébio": ["Eusébio da Silva Ferreira"],
    "Gerd Müller": ["Gerd Mueller"],
    "Grzegorz Lato": ["Lato"],
    "Mario Kempes": ["Kempes"],
    "Paolo Rossi": ["Rossi"],
    "Diego Maradona": ["Maradona", "Diego Armando Maradona"],
    "Gary Lineker": ["Lineker"],
    "Salvatore Schillaci": ["Schillaci", "Totò Schillaci"],
    "Romário": [],
    "Oleg Salenko": ["Salenko"],
    "Hristo Stoichkov": ["Stoichkov"],
    "Michel Preud'homme": ["Preud'homme", "Preud’homme"],
    "Ronaldo": ["Ronaldo Nazário", "Ronaldo Luís Nazário de Lima"],
    "Davor Šuker": ["Šuker"],
    "Fabien Barthez": ["Barthez"],
    "Oliver Kahn": ["Kahn"],
    "Zinedine Zidane": ["Zidane"],
    "Miroslav Klose": ["Klose"],
    "Gianluigi Buffon": ["Buffon"],
    "Diego Forlán": ["Forlán"],
    "Thomas Müller": ["Thomas Mueller"],
    "Iker Casillas": ["Casillas"],
    "Lionel Messi": ["Messi", "Leo Messi"],
    "James Rodríguez": [],
    "Manuel Neuer": ["Neuer"],
    "Luka Modrić": ["Modrić"],
    "Harry Kane": ["Kane"],
    "Thibaut Courtois": ["Courtois"],
    "Kylian Mbappé": ["Mbappé"],
    "Emiliano Martínez": ["Dibu Martínez"],
}
# Strings that contain an alias but name something else.
EXCLUDE = {
    "Germany": ["West Germany", "East Germany"],
    "Ronaldo": ["Cristiano Ronaldo"],
}

TYPES = ("champion", "host", "runner_up", "final_score", "total_goals",
         "golden_ball", "golden_boot", "top_scorer", "golden_glove")
# A score counts only next to a cue that the match decided the title ("final", "champions",
# "claiming their second World Cup"); "finals" is kept because prose uses it for the final match.
FINAL_RE = re.compile(r"(?<![-–])\bfinals?\b|\b(champions?|titles?|crowned|triumph\w*)\b|"
                      r"\b(claim\w*|won|win\w*|secur\w*) (the |their |its )?(\w+ ){0,2}World Cup", re.I)
GOALLESS_RE = re.compile(r"\b(goalless|scoreless)\b", re.I)
TEAM_GUARD = {"Germany": r"(?<!West )(?<!East )"}


def fold(text: str) -> str:
    """ASCII-fold accents (Modrić -> Modric)."""
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def variants(name: str) -> list[str]:
    out = [name, *ALIASES.get(name, [])]
    out += [fold(item) for item in out]
    return list(dict.fromkeys(out))


def score_variants(score: str) -> list[str]:
    a, b = score.split("–")
    return list(dict.fromkeys([f"{a}–{b}", f"{b}–{a}", f"{a}-{b}", f"{b}-{a}"]))


def make_facts(reference: dict) -> list[dict]:
    """One fact per (type, year). Golden Boot before 1982 is the top scorer as named by
    FIFA, so it becomes type ``top_scorer`` (the award did not exist under that name)."""
    facts = []
    for year, t in reference["tournaments"].items():
        year_i = int(year)

        def add(kind, answer, parts, fact, **extra):
            item = {"id": f"syn_{kind}_{year}", "type": kind, "year": year_i, "answer": answer,
                    "answer_parts": parts, "fact": fact}
            exclude = sorted({x for part in parts for name in part for x in EXCLUDE.get(name, [])})
            if exclude:
                item["exclude"] = exclude
            item.update(extra)
            facts.append(item)

        add("champion", t["champion"], [variants(t["champion"])], f"{year} champion: {t['champion']}")
        hosts = " and ".join(t["hosts"])
        add("host", hosts, [variants(h) for h in t["hosts"]], f"{year} host{'s' if len(t['hosts']) > 1 else ''}: {hosts}")
        add("runner_up", t["runner_up"], [variants(t["runner_up"])], f"{year} runner-up: {t['runner_up']}")
        if t.get("final"):
            score = t["final"]["score"]
            answer = score + (f" (after extra time; {t['champion']} won {t['final']['pens']} on penalties)"
                              if t["final"].get("pens") else "")
            extra = {"pens": t["final"]["pens"]} if t["final"].get("pens") else {}
            add("final_score", answer, [score_variants(score)],
                f"{year} final: {t['champion']} {score} {t['runner_up']}", **extra)
        add("total_goals", str(t["goals"]), [[str(t["goals"])]], f"{year} total goals scored: {t['goals']}")
        for award, kind in (("Golden Ball", "golden_ball"), ("Golden Glove", "golden_glove")):
            if award in t:
                names = t[award]
                add(kind, " and ".join(names), [variants(n) for n in names], f"{year} {award}: {' and '.join(names)}")
        if "Golden Boot" in t:
            names = t["Golden Boot"]
            kind = "golden_boot" if year_i >= 1982 else "top_scorer"
            label = "Golden Boot" if kind == "golden_boot" else "top scorer (as named by FIFA)"
            add(kind, " and ".join(names), [variants(n) for n in names], f"{year} {label}: {' and '.join(names)}")
    order = {kind: i for i, kind in enumerate(TYPES)}
    return sorted(facts, key=lambda f: (order[f["type"]], f["year"]))


# --- sentences -------------------------------------------------------------------------

STRUCTURED_LINE = re.compile(r"^\d{4} FIFA World Cup – ")
ABBREV_END = re.compile(r"(?:\b(?:U\.S|U\.K|St|Mr|Dr|Jr|No|vs|Mt|Ft|Nos)\.|(?:^|\s)[A-Z]\.)$")


def units(text: str) -> list[str]:
    """Lines, then sentences; a split after an abbreviation or initial is undone."""
    out = []
    for line in text.split("\n"):
        if STRUCTURED_LINE.match(line):  # v1.1 infobox / match line: one unit (score and winner together)
            out.append(line.strip())
            continue
        pieces = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"“‘(\[])", line.strip())
        merged: list[str] = []
        for piece in pieces:
            if merged and ABBREV_END.search(merged[-1]):
                merged[-1] += " " + piece
            else:
                merged.append(piece)
        out += [p.strip() for p in merged if p.strip()]
    return out


def norm(text: str) -> str:
    return " ".join(text.split()).casefold()


def corpus_units(chunks: list[dict]) -> dict[str, list[tuple[str, list[str]]]]:
    """doc_id -> [(unit, chunk_ids)], dropping units contained in a longer unit of the same
    doc (fragments cut at chunk boundaries)."""
    by_doc: dict[str, dict[str, list[str]]] = {}
    for chunk in chunks:
        doc = by_doc.setdefault(chunk["doc_id"], {})
        for unit in units(chunk["text"]):
            doc.setdefault(unit, []).append(chunk["chunk_id"])
    result = {}
    for doc_id, found in by_doc.items():
        texts = sorted(found, key=len, reverse=True)
        kept: list[str] = []
        for unit in texts:
            if not any(unit in longer for longer in kept):
                kept.append(unit)
        result[doc_id] = [(unit, found[unit]) for unit in kept]
    return result


# --- candidate rules -------------------------------------------------------------------

def has_name(text: str, names: list[str]) -> bool:
    for name in names:
        guard = TEAM_GUARD.get(name, "")
        if re.search(guard + r"(?<![\w])" + re.escape(name) + r"(?![\w])", text):
            return True
    return False


def has_score(text: str, scores: list[str]) -> bool:
    return any(re.search(r"(?<![\d–-])" + re.escape(s) + r"(?![\d–-])", text) for s in scores)


CUES = {
    # Generic "won"/"beat" without a title or final cue matches every group game; left out.
    "champion": re.compile(r"\b(champions?|championship|titles?|winners?|triumph\w*|crowned|lifted|final|"
                           r"(won|wins|win|winning|claim\w*|secur\w*) (the |their |its )?(\w+ ){0,3}"
                           r"(World Cup|tournament|trophy|cup|competition|Jules Rimet))\b", re.I),
    "runner_up": re.compile(r"\b(runners?-up|final|second place|finished second)\b", re.I),
    "host": re.compile(r"\b(host\w*|held in|took place in|staged|organi[sz]\w*|awarded)\b", re.I),
    "total_goals": re.compile(r"\bgoals?\b", re.I),
    "golden_ball": re.compile(r"Golden Ball"),
    "golden_boot": re.compile(r"Golden (Boot|Shoe)"),
    "top_scorer": re.compile(r"Golden (Boot|Shoe)|top (goal)?scorer|leading (tournament )?(goal)?scorer|scored the most|most goals", re.I),
    "golden_glove": re.compile(r"Golden Glove|Yashin Award"),
}


TITLE_CUE = re.compile(r"\b(champions?|titles?|crowned|(won|win|claim\w*|secur\w*) (the |their |its )?(\w+ ){0,2}World Cup)\b", re.I)
MATCH_LINE = re.compile(r"^\d{4} FIFA World Cup – .*?match on ")


def is_candidate(fact: dict, unit: str) -> bool:
    if MATCH_LINE.match(unit) and not re.match(r"^\d{4} FIFA World Cup – Final match on ", unit):
        return False  # other matches never state the title, runner-up or final score
    kind = fact["type"]
    if kind == "final_score":
        stated = has_score(unit, fact["answer_parts"][0]) or (fact["answer"].startswith("0–0") and GOALLESS_RE.search(unit))
        return bool(stated) and bool(FINAL_RE.search(unit))
    if kind == "total_goals":
        n = fact["answer"]
        return bool(re.search(rf"(?<![\d,.]){n}(?![\d,]) goals|goals[^.;]{{0,40}}(?<![\d,.]){n}(?![\d,])", unit, re.I))
    if not all(has_name(unit, part) for part in fact["answer_parts"]):
        return False
    if kind == "runner_up":  # "A beat B ... to become champions" also states the loser
        return bool(CUES["runner_up"].search(unit) or TITLE_CUE.search(unit))
    return bool(CUES[kind].search(unit))


def auto_decision(fact: dict, unit: str, own: bool) -> tuple[str, str]:
    """('accept' | 'reject' | 'review', rule). Only own-article structured lines are automatic."""
    title = f"{fact['year']} FIFA World Cup – "
    kind, names = fact["type"], fact["answer_parts"]
    first = names[0][0]
    if not own:
        return "review", "other article"
    final_line = unit.startswith(title + "Final match on")
    if kind == "champion":
        if unit.startswith(title + f"Champions: {first}") and has_name(unit, names[0]):
            return "accept", "infobox Champions"
        if final_line and re.search(r"Winner: " + re.escape(first) + r"\b", unit):
            return "accept", "final match line, winner clause"
    if kind == "runner_up":
        if unit.startswith(title + f"Runners-up: {first}"):
            return "accept", "infobox Runners-up"
        if final_line and has_name(unit, names[0]) and not re.search(r"Winner: " + re.escape(first) + r"\b", unit):
            return "accept", "final match line, losing side"
    if kind == "host" and re.match(re.escape(title) + r"Host countr(y|ies): ", unit) \
            and all(has_name(unit, part) for part in names):
        return "accept", "infobox Host country"
    if kind == "final_score" and final_line:
        return "accept", "final match line"
    if kind == "total_goals" and unit.startswith(title + f"Goals scored: {fact['answer']} "):
        return "accept", "infobox Goals scored"
    if kind == "top_scorer" and re.match(re.escape(title) + r"Top scorer(\(s\))?: ", unit):
        return "accept", "infobox Top scorer"
    award = {"golden_ball": r"Golden Ball", "golden_boot": r"Golden (?:Boot|Shoe)",
             "golden_glove": r"(?:Golden Glove|Yashin Award)", "top_scorer": r"Golden (?:Boot|Shoe)"}.get(kind)
    if award:
        names_alt = "|".join(re.escape(v) for part in names for v in part)
        labelled = re.compile(rf"(?:^|; ){award}(?: Award| Winner)?: (?:{names_alt})\b")
        ranked = re.compile(rf"^{award} — (?:Rank|#):{{1,2}} 1(?:st)?; Player:{{1,2}} (?:{names_alt})\b")
        single = re.compile(rf"^Award: {award}; Winner: (?:{names_alt})(?: \([^)]*\))?; Other nominees")
        if labelled.search(unit) or ranked.search(unit) or single.search(unit):
            if len(names) == 1 or all(has_name(unit, part) for part in names):
                return "accept", "labelled award line"
    return "review", "prose or unlabelled line"


AWARD_LABEL = {"golden_ball": "Golden Ball", "golden_boot": "Golden (?:Boot|Shoe)",
               "top_scorer": "Golden (?:Boot|Shoe)", "golden_glove": "(?:Golden Glove|Yashin Award)"}


def trim_quote(fact: dict, unit: str, rule: str) -> str:
    """Shortest verbatim span of an auto-accepted line that still states the fact (same style as
    ``gold_evidence/v1.json``): infobox label and value without the parenthesis, the award's own
    segment of a multi-award line, a ranked row up to the player; final match lines stay whole."""
    if rule.startswith("infobox"):
        return unit.split(" (")[0].rstrip(".;")
    if rule == "labelled award line":
        if unit.startswith(("Golden Ball —", "Award: ")):
            return re.split(r"; (?:Points|Votes|Other nominees)", unit)[0].rstrip(".")
        segments = re.split(r"; (?=[A-Z][\w' ]*?: )", unit)
        label = re.compile(rf"^{AWARD_LABEL[fact['type']]}(?: Award| Winner)?: ")
        for segment in segments:
            if label.match(segment):
                return segment.rstrip(".")
    return unit.rstrip(".")


def infobox_rejections(fact: dict, unit: str, own: bool) -> str | None:
    """Infobox lines that must not count for an award fact (they do not name the award)."""
    if not own or not all(has_name(unit, part) for part in fact["answer_parts"]):
        return None
    title = f"{fact['year']} FIFA World Cup – "
    label = {"golden_ball": "Best player", "golden_boot": "Top scorer", "golden_glove": "Best goalkeeper"}.get(fact["type"])
    if label and unit.startswith(title + label):
        return f"infobox '{label}' does not name the award"
    return None


def find_candidates(facts: list[dict]) -> list[dict]:
    rows = []
    for corpus in CORPORA:
        chunks = load_jsonl(str(corpus_paths(corpus)["chunks"]))
        by_doc = corpus_units(chunks)
        for fact in facts:
            own_doc = f"{fact['year']}_FIFA_World_Cup"
            year_re = re.compile(rf"(?<!\d){fact['year']}(?!\d)")
            for doc_id, doc_units in by_doc.items():
                own = doc_id == own_doc
                for unit, chunk_ids in doc_units:
                    if not own and not year_re.search(unit):
                        continue
                    reason = infobox_rejections(fact, unit, own)
                    if reason:
                        decision, rule = "reject", reason
                    elif is_candidate(fact, unit):
                        decision, rule = auto_decision(fact, unit, own)
                    else:
                        continue
                    key = hashlib.sha1(f"{fact['id']}|{doc_id}|{unit}".encode()).hexdigest()[:10]
                    rows.append({"cid": key, "fact_id": fact["id"], "corpus": corpus, "doc_id": doc_id,
                                 "own_article": own, "chunk_ids": chunk_ids, "unit": unit,
                                 "quote": trim_quote(fact, unit, rule) if decision == "accept" else unit.rstrip("."),
                                 "auto": decision, "rule": rule})
    return rows


# --- refresh ----------------------------------------------------------------------------

def found_in(quote: dict, chunk_text: dict[str, dict[str, list[str]]]) -> list[str]:
    needle = norm(quote["quote"])
    return [c for c in CORPORA if needle and any(needle in text for text in chunk_text[c].get(quote["doc_id"], []))]


def refresh(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    chunk_text = {}
    for corpus in CORPORA:
        docs: dict[str, list[str]] = {}
        for chunk in load_jsonl(str(corpus_paths(corpus)["chunks"])):
            docs.setdefault(chunk["doc_id"], []).append(norm(chunk["text"]))
        chunk_text[corpus] = docs
    strata, problems = Counter(), []
    by_type: dict[str, Counter] = {}
    for fact_id, facts in data["items"].items():
        for fact in facts:
            for quote in fact["quotes"]:
                quote["found_in"] = found_in(quote, chunk_text)
                if not quote["found_in"]:
                    problems.append(f"{fact_id}: quote not in any corpus: {quote['quote']!r}")
            stated = {c: any(c in q["found_in"] for q in fact["quotes"]) for c in CORPORA}
            fact["stated_in"] = [c for c in CORPORA if stated[c]]
            fact["stratum"] = ("both" if all(stated.values()) else "v1.1-only" if stated["v1.1"]
                               else "v1-only" if stated["v1"] else "neither")
            strata[fact["stratum"]] += 1
            by_type.setdefault(fact["type"], Counter())[fact["stratum"]] += 1
    data["summary"] = {"facts": sum(strata.values()), "strata": dict(strata),
                       "by_type": {k: dict(v) for k, v in by_type.items()}}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"summary": data["summary"], "problems": problems}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    cand = sub.add_parser("candidates")
    cand.add_argument("--reference", default=REFERENCE)
    cand.add_argument("--out", default="outputs/logs/synthetic_candidates.json")
    ref = sub.add_parser("refresh")
    ref.add_argument("--facts", default="benchmark/synthetic/facts.json")
    args = parser.parse_args(argv)
    if args.command == "candidates":
        reference = json.loads((PROJECT_ROOT / args.reference).read_text(encoding="utf-8"))
        facts = make_facts(reference)
        rows = find_candidates(facts)
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"facts": facts, "candidates": rows}, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
        counts = Counter((r["corpus"], r["auto"]) for r in rows)
        print(f"{len(facts)} facts, {len(rows)} candidates -> {out}")
        for key in sorted(counts):
            print(f"  {key[0]:5} {key[1]:7} {counts[key]}")
        return 0
    result = refresh(Path(args.facts))
    print(json.dumps(result["summary"], indent=1))
    for line in result["problems"]:
        print(line)
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
