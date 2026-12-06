"""Synthetic benchmark, step 2: questions from the reviewed fact list (no LLM calls).

Input: ``benchmark/synthetic/facts.json`` (reviewed; schema gold-evidence-2, one fact per item).
Output, written deterministically from a fixed seed:

* ``benchmark/synthetic/questions.json``: single-fact questions for every fact stated in
  at least one corpus, plus composite questions that need two facts;
* ``benchmark/synthetic/gold_evidence.json``: gold-evidence-2 keyed by question ID (the
  facts each question needs), for ``scripts/resolve_gold.py --evidence``.

Wording is neutral: no infobox label ("Champions", "Runners-up", "Host country",
"Goals scored", "Top scorer", "Best player", "Best goalkeeper"). Each fact type has two or
three templates; the template is chosen per question with ``random.Random(f"{seed}:{id}")``,
so adding or removing a question does not change the others.

Composite questions (two facts each, graded correct only when both are answered):

* ``multi_document``: the same fact type for two tournaments;
* ``multi_fact``: two fact types for one tournament.

Pairs never share an answer (both parts would be satisfied by one mention). A composite is in
stratum ``both`` only if both of its facts are; otherwise ``v1.1-only`` (no fact is v1-only).

Example:
    python -m scripts.build_synthetic_questions
"""
import argparse
import hashlib
import json
from pathlib import Path
import random
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

SEED = 2026
FORBIDDEN = ("champions", "runners-up", "host country", "goals scored", "top scorer",
             "best player", "best goalkeeper")

SINGLE_TEMPLATES = {
    "champion": [
        "Which team won the {y} FIFA World Cup?",
        "Which national team lifted the trophy at the {y} FIFA World Cup?",
        "Who were the winners of the {y} FIFA World Cup?",
    ],
    "host": [
        "Which country or countries hosted the {y} FIFA World Cup?",
        "In which country or countries was the {y} FIFA World Cup staged?",
    ],
    "runner_up": [
        "Which team finished second at the {y} FIFA World Cup?",
        "Which team was beaten in the deciding match of the {y} FIFA World Cup?",
    ],
    "final_score": [
        "What was the score in the final of the {y} FIFA World Cup?",
        "How did the {y} FIFA World Cup final end? Give the score.",
        "By what score was the final of the {y} FIFA World Cup decided?",
    ],
    "total_goals": [
        "What was the total number of goals in all matches of the {y} FIFA World Cup?",
        "How many goals did the {y} FIFA World Cup produce across all of its matches?",
    ],
    "golden_ball": [
        "Who received the Golden Ball at the {y} FIFA World Cup?",
        "Which player was given the Golden Ball award at the {y} FIFA World Cup?",
    ],
    "golden_boot": [
        "Which player or players received the Golden Boot at the {y} FIFA World Cup?",
        "Who won the Golden Boot award at the {y} FIFA World Cup?",
    ],
    "top_scorer": [
        "Which player scored the most goals at the {y} FIFA World Cup?",
        "Who was the leading goalscorer of the {y} FIFA World Cup?",
    ],
    "golden_glove": [
        "Which goalkeeper received the Golden Glove (called the Lev Yashin Award before 2010) at the {y} FIFA World Cup?",
        "Who won the goalkeeping award of the {y} FIFA World Cup (the Golden Glove, formerly the Lev Yashin Award)?",
    ],
}

PAIR_TEMPLATES = {
    "champion": ["Which teams won the {a} and the {b} FIFA World Cups?",
                 "Who were the winners of the {a} FIFA World Cup and of the {b} FIFA World Cup?"],
    "host": ["Which countries hosted the {a} and the {b} FIFA World Cups?",
             "In which countries were the {a} and the {b} FIFA World Cups staged?"],
    "runner_up": ["Which teams finished second at the {a} and at the {b} FIFA World Cups?"],
    "final_score": ["What were the scores in the finals of the {a} and the {b} FIFA World Cups?"],
    "total_goals": ["What were the total numbers of goals at the {a} and at the {b} FIFA World Cups?"],
    "golden_ball": ["Who received the Golden Ball at the {a} and at the {b} FIFA World Cups?"],
    "golden_boot": ["Who received the Golden Boot at the {a} and at the {b} FIFA World Cups?"],
    "top_scorer": ["Which players scored the most goals at the {a} and at the {b} FIFA World Cups?"],
    "golden_glove": ["Which goalkeepers received the Golden Glove (formerly the Lev Yashin Award) at the {a} and at the {b} FIFA World Cups?"],
}
MULTI_DOCUMENT_QUOTA = {"champion": 3, "host": 3, "runner_up": 2, "final_score": 3, "total_goals": 3,
                        "golden_ball": 2, "golden_boot": 2, "top_scorer": 1, "golden_glove": 1}

# (first type, second type, template); {y} is the year.
FACT_PAIRS = [
    ("host", "champion", "Which country or countries hosted the {y} FIFA World Cup, and which team won it?"),
    ("champion", "runner_up", "Which team won the {y} FIFA World Cup, and which team finished second?"),
    ("champion", "final_score", "Which team won the final of the {y} FIFA World Cup, and what was the score?"),
    ("total_goals", "golden_boot", "How many goals were there in all matches of the {y} FIFA World Cup, and who received the Golden Boot?"),
    ("total_goals", "top_scorer", "How many goals were there in all matches of the {y} FIFA World Cup, and which player scored the most of them?"),
    ("champion", "golden_ball", "Which team won the {y} FIFA World Cup, and who received the Golden Ball?"),
]
MULTI_FACT_COUNT = 20
# Extra pair types for synthetic-questions-2 only (FACT_PAIRS alone give ~90 options, fewer than 100).
FACT_PAIRS_V2_EXTRA = [
    ("host", "runner_up", "Which country or countries hosted the {y} FIFA World Cup, and which team finished second?"),
    ("host", "total_goals", "Which country or countries hosted the {y} FIFA World Cup, and how many goals were there in all of its matches?"),
]

# synthetic-questions-2 (benchmark/synthetic_v2): about 100 questions per composite type, plus multi_hop.
DESIGNS = {
    1: {"version": "synthetic-questions-1", "out_dir": "benchmark/synthetic", "md_scale": 1, "mf_count": 20,
        "mh_count": 0},
    2: {"version": "synthetic-questions-2", "out_dir": "benchmark/synthetic_v2", "md_scale": 5, "mf_count": 100,
        "mh_count": 100},
}
# multi_hop: a country fact of tournament y1 (r1) names a team; the question asks about the only tournament of a
# given decade at which that team has role r2, and about fact r3 of that tournament. Germany / West Germany are
# never the bridge: FIFA counts their records together, so "the next tournament it won/hosted" is ambiguous.
BRIDGE_ROLES = ("champion", "runner_up", "host")
BRIDGE_BANNED = {"Germany", "West Germany"}
BRIDGE_SUBJECT = {"champion": "the team that won the {y1} edition",
                  "runner_up": "the team that finished second at the {y1} edition",
                  "host": "the country that hosted the {y1} edition"}
BRIDGE_ROLE = {"champion": "that was won by {s}", "runner_up": "at which {s} finished second",
               "host": "that was hosted by {s}"}
HOP_QUESTION = {
    "champion": "Which team won {t}?",
    "runner_up": "Which team finished second at {t}?",
    "host": "Which country or countries hosted {t}?",
    "final_score": "What was the score in the final of {t}?",
    "total_goals": "How many goals were there in all matches of {t}?",
    "golden_ball": "Who received the Golden Ball at {t}?",
    "golden_boot": "Who received the Golden Boot at {t}?",
    "top_scorer": "Which player scored the most goals at {t}?",
    "golden_glove": "Which goalkeeper received the Golden Glove (formerly the Lev Yashin Award) at {t}?",
}


def _rng(key: str) -> random.Random:
    return random.Random(f"{SEED}:{key}")


def _distinct(f1: dict, f2: dict) -> bool:
    """No alias of one fact appears among the other's (one mention must not answer both)."""
    a = {x.casefold() for part in f1["answer_parts"] for x in part}
    b = {x.casefold() for part in f2["answer_parts"] for x in part}
    return not (a & b) and not any(x in y or y in x for x in a for y in b)


def _gold_fields(facts: list[dict]) -> dict:
    strata = {f["stratum"] for f in facts}
    return {
        "gold_answer": facts[0]["answer"] if len(facts) == 1 else "; ".join(f["fact"] for f in facts),
        "answer_parts": [part for f in facts for part in f["answer_parts"]],
        "exclude": sorted({x for f in facts for x in f.get("exclude", [])}),
        "stratum": "both" if strata == {"both"} else "v1.1-only",
    }


def _multi_hop(usable: dict, count: int) -> list[dict]:
    """One question per sampled bridge (r1, y1) -> team -> the only tournament of a decade with role r2 -> fact r3.

    The decade makes y2 unique, so the three facts used are enough evidence: no "next / previous" wording, which
    would need every tournament in between (a smoke test with that wording abstained on every question)."""
    by_type: dict[str, dict[int, dict]] = {}
    for fid, f in usable.items():
        by_type.setdefault(f["type"], {})[f["year"]] = f | {"id": fid}
    roles: dict[tuple[str, str], list[int]] = {}  # (role, team) -> sorted years
    for role in BRIDGE_ROLES:
        for year, f in by_type[role].items():
            for part in f["answer_parts"]:
                roles.setdefault((role, part[0]), []).append(year)
    bridges = []
    for r1 in BRIDGE_ROLES:
        for y1, f1 in sorted(by_type[r1].items()):
            if len(f1["answer_parts"]) != 1 or f1["answer_parts"][0][0] in BRIDGE_BANNED:
                continue
            team = f1["answer_parts"][0][0]
            for r2 in BRIDGE_ROLES:
                years = roles.get((r2, team), [])
                for y2 in years:
                    if y2 != y1 and sum(y // 10 == y2 // 10 for y in years) == 1:
                        bridges.append((r1, y1, r2, y2))
    questions = []
    for r1, y1, r2, y2 in _rng("multi_hop").sample(bridges, len(bridges)):
        if len(questions) == count:
            break
        f1, f2 = by_type[r1][y1], by_type[r2][y2]
        targets = [r3 for r3 in HOP_QUESTION if r3 != r2 and y2 in by_type.get(r3, {})
                   and _distinct(f1, by_type[r3][y2]) and _distinct(f2, by_type[r3][y2])]
        if not targets:
            continue
        key = f"syn_mh_{r1}_{y1}_{r2}_{y2 // 10 * 10}s"
        r3 = targets[_rng(key).randrange(len(targets))]
        f3 = by_type[r3][y2]
        target = f"the FIFA World Cup of the {y2 // 10 * 10}s {BRIDGE_ROLE[r2].format(s=BRIDGE_SUBJECT[r1].format(y1=y1))}"
        chain = [f1, f2, f3]
        questions.append({
            "id": f"{key}_{r3}", "question": HOP_QUESTION[r3].format(t=target), "question_type": "multi_hop",
            "composition": "multi_hop", "facts": [f["id"] for f in chain], "years": [y1, y2],
            "template": f"mh_{r1}_{r2}_{r3}",
            # Graded on the final answer only; the bridge facts are gold evidence, not answer parts.
            "gold_answer": f3["answer"], "answer_parts": f3["answer_parts"], "exclude": sorted(f3.get("exclude", [])),
            "stratum": "both" if all(f["stratum"] == "both" for f in chain) else "v1.1-only",
        })
    if len(questions) < count:
        raise ValueError(f"only {len(questions)} multi_hop questions available, {count} wanted")
    return questions


def build(facts_doc: dict, design: int = 1) -> tuple[list[dict], dict]:
    spec = DESIGNS[design]
    facts = {fid: items[0] for fid, items in facts_doc["items"].items()}
    usable = {fid: f for fid, f in facts.items() if f["stratum"] != "neither"}
    if any(f["stratum"] == "v1-only" for f in usable.values()):
        raise ValueError("v1-only facts need their own stratum rule for composites")
    questions = []
    for fid, f in usable.items():
        templates = SINGLE_TEMPLATES[f["type"]]
        if f["type"] == "runner_up" and f["year"] == 1950:
            templates = [t for t in templates if "final" not in t]
        index = _rng(fid).randrange(len(templates))
        questions.append({"id": fid, "question": templates[index].format(y=f["year"]),
                          "question_type": f["type"], "composition": "single", "facts": [fid],
                          "years": [f["year"]], "template": f"{f['type']}/{index}", **_gold_fields([f])})

    for kind, quota in MULTI_DOCUMENT_QUOTA.items():
        quota *= spec["md_scale"]
        pool = sorted(fid for fid, f in usable.items() if f["type"] == kind)
        rng = _rng(f"multi_document:{kind}")
        chosen: list[tuple[str, str]] = []
        attempts = 0
        while len(chosen) < quota:
            attempts += 1
            if attempts > 1000:
                raise ValueError(f"cannot draw {quota} distinct pairs for {kind}")
            a, b = sorted(rng.sample(pool, 2), key=lambda x: usable[x]["year"])
            if (a, b) in chosen or not _distinct(usable[a], usable[b]):
                continue
            chosen.append((a, b))
        for a, b in chosen:
            qid = f"syn_md_{kind}_{usable[a]['year']}_{usable[b]['year']}"
            templates = PAIR_TEMPLATES[kind]
            index = _rng(qid).randrange(len(templates))
            pair = [usable[a], usable[b]]
            questions.append({"id": qid, "question": templates[index].format(a=pair[0]["year"], b=pair[1]["year"]),
                              "question_type": "multi_document", "composition": "multi_document",
                              "facts": [a, b], "years": [p["year"] for p in pair],
                              "template": f"md_{kind}/{index}", **_gold_fields(pair)})

    years = sorted({f["year"] for f in usable.values()})
    rng = _rng("multi_fact")
    options = []
    for year in years:
        for first, second, template in FACT_PAIRS + (FACT_PAIRS_V2_EXTRA if design == 2 else []):
            a, b = f"syn_{first}_{year}", f"syn_{second}_{year}"
            if a in usable and b in usable and _distinct(usable[a], usable[b]):
                options.append((year, first, second, template))
    if design == 1:  # one pair type per sampled year
        picked = []
        for year in sorted(rng.sample(sorted({o[0] for o in options}), MULTI_FACT_COUNT)):
            year_options = [o for o in options if o[0] == year]
            picked.append(year_options[_rng(f"multi_fact:{year}").randrange(len(year_options))])
    else:  # any (year, pair type); there are only ~22 years
        picked = sorted(_rng("multi_fact_v2").sample(options, spec["mf_count"]), key=lambda o: o[0])
    for year, first, second, template in picked:
        pair = [usable[f"syn_{first}_{year}"], usable[f"syn_{second}_{year}"]]
        qid = f"syn_mf_{first}_{second}_{year}"
        questions.append({"id": qid, "question": template.format(y=year), "question_type": "multi_fact",
                          "composition": "multi_fact", "facts": [f"syn_{first}_{year}", f"syn_{second}_{year}"],
                          "years": [year], "template": f"mf_{first}_{second}", **_gold_fields(pair)})

    if spec["mh_count"]:
        questions += _multi_hop(usable, spec["mh_count"])
    for q in questions:
        lowered = q["question"].casefold()
        bad = [term for term in FORBIDDEN if term in lowered]
        if bad:
            raise ValueError(f"{q['id']}: template uses an infobox label {bad}")

    evidence = {key: facts_doc[key] for key in ("criterion", "semantics") if key in facts_doc}
    evidence.update({
        "schema_version": "gold-evidence-2",
        "benchmark": f"{spec['out_dir']}/questions.json",
        "procedure": "Derived by scripts/build_synthetic_questions.py from benchmark/synthetic/facts.json "
                     "(reviewed): each question lists the facts it needs, with their quotes unchanged.",
        "annotator": facts_doc.get("annotator"),
        "review_status": facts_doc.get("review_status"),
        "items": {q["id"]: [{k: v for k, v in facts[fid].items() if k != "rejected"} for fid in q["facts"]]
                  for q in questions},
    })
    return questions, evidence


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--facts", default="benchmark/synthetic/facts.json")
    parser.add_argument("--design", type=int, choices=sorted(DESIGNS), default=1,
                        help="1 = frozen synthetic-questions-1 (benchmark/synthetic); 2 = synthetic_v2")
    parser.add_argument("--out-dir", help="default: the design's directory")
    args = parser.parse_args(argv)
    facts_path = PROJECT_ROOT / args.facts
    facts_doc = json.loads(facts_path.read_text(encoding="utf-8"))
    if facts_doc.get("review_status") != "reviewed":
        raise SystemExit("facts.json is not reviewed")
    questions, evidence = build(facts_doc, args.design)
    for q in questions:
        q["design_version"] = DESIGNS[args.design]["version"]
        q["facts_sha256"] = hashlib.sha256(facts_path.read_bytes()).hexdigest()
    out = PROJECT_ROOT / (args.out_dir or DESIGNS[args.design]["out_dir"])
    out.mkdir(parents=True, exist_ok=True)
    (out / "questions.json").write_text(json.dumps(questions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "gold_evidence.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    counts: dict[str, int] = {}
    for q in questions:
        key = f"{q['composition']}/{q['stratum']}"
        counts[key] = counts.get(key, 0) + 1
    print(f"{len(questions)} questions -> {out / 'questions.json'}")
    for key in sorted(counts):
        print(f"  {key}: {counts[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
