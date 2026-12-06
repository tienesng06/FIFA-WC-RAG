import json
from collections import Counter

from scripts import build_synthetic_facts as bsf


REFERENCE = {"tournaments": {
    "1950": {"hosts": ["Brazil"], "champion": "Uruguay", "runner_up": "Brazil", "goals": 88, "final": None,
             "Golden Boot": ["Ademir"]},
    "1994": {"hosts": ["United States"], "champion": "Brazil", "runner_up": "Italy", "goals": 141,
             "final": {"score": "0–0", "pens": "3–2"}, "Golden Ball": ["Romário"],
             "Golden Boot": ["Oleg Salenko", "Hristo Stoichkov"], "Golden Glove": ["Michel Preud'homme"]},
    "2002": {"hosts": ["South Korea", "Japan"], "champion": "Brazil", "runner_up": "Germany", "goals": 161,
             "final": {"score": "2–0"}},
}}


def test_make_facts_types_and_parts():
    facts = {f["id"]: f for f in bsf.make_facts(REFERENCE)}
    assert Counter(f["type"] for f in facts.values()) == Counter(
        champion=3, host=3, runner_up=3, total_goals=3, final_score=2,
        golden_ball=1, golden_boot=1, top_scorer=1, golden_glove=1)
    assert "syn_final_score_1950" not in facts  # 1950 had no final
    assert facts["syn_top_scorer_1950"]["answer"] == "Ademir"  # pre-1982 Golden Boot = top scorer
    assert len(facts["syn_golden_boot_1994"]["answer_parts"]) == 2
    assert len(facts["syn_host_2002"]["answer_parts"]) == 2
    assert facts["syn_final_score_1994"]["pens"] == "3–2"
    assert set(facts["syn_final_score_2002"]["answer_parts"][0]) >= {"2–0", "0–2"}
    assert facts["syn_runner_up_2002"]["exclude"] == ["East Germany", "West Germany"]


def test_units_keep_structured_lines_and_abbreviations():
    text = ("1994 FIFA World Cup – Final match on July 17, 1994: Brazil 0–0 (a.e.t.) Italy. Winner: Brazil.\n"
            "The U.S. staged the event. It was a success.")
    assert bsf.units(text) == [
        "1994 FIFA World Cup – Final match on July 17, 1994: Brazil 0–0 (a.e.t.) Italy. Winner: Brazil.",
        "The U.S. staged the event.", "It was a success."]


def test_team_guard_and_score_order():
    assert not bsf.has_name("West Germany won.", ["Germany"])
    assert bsf.has_name("Germany won.", ["Germany"])
    assert bsf.has_score("Brazil 0–3 France", bsf.score_variants("3–0"))
    assert not bsf.has_score("won 13–0", bsf.score_variants("3–0"))


def test_auto_decisions_and_trim():
    facts = {f["id"]: f for f in bsf.make_facts(REFERENCE)}
    final = ("1994 FIFA World Cup – Final match on July 17, 1994: Brazil 0–0 (a.e.t.) Italy. "
             "Penalties: Brazil 3–2 Italy. Winner: Brazil (3–2 on penalties). Venue: Rose Bowl.")
    assert bsf.auto_decision(facts["syn_runner_up_1994"], final, own=True)[0] == "accept"
    assert bsf.auto_decision(facts["syn_runner_up_1994"], final, own=False)[0] == "review"
    award = "Golden Shoe: Hristo Stoichkov; Oleg Salenko; Golden Ball: Romário; Yashin Award: Michel Preud'homme"
    for fid, expected in (("syn_golden_boot_1994", "Golden Shoe: Hristo Stoichkov; Oleg Salenko"),
                          ("syn_golden_ball_1994", "Golden Ball: Romário"),
                          ("syn_golden_glove_1994", "Yashin Award: Michel Preud'homme")):
        decision, rule = bsf.auto_decision(facts[fid], award, own=True)
        assert decision == "accept"
        assert bsf.trim_quote(facts[fid], award, rule) == expected
    assert bsf.infobox_rejections(facts["syn_golden_ball_1994"], "1994 FIFA World Cup – Best player: Romário.",
                                  own=True)


def test_refresh_recomputes_found_in_and_strata(monkeypatch, tmp_path):
    paths = {}
    for corpus, text in (("v1", "Brazil won the 2002 final."), ("v1.1", "2002 FIFA World Cup – Champions: Brazil.")):
        path = tmp_path / f"{corpus}.jsonl"
        path.write_text(json.dumps({"chunk_id": "c", "doc_id": "2002_FIFA_World_Cup", "text": text}) + "\n",
                        encoding="utf-8")
        paths[corpus] = path
    monkeypatch.setattr(bsf, "corpus_paths", lambda version: {"chunks": paths[version]})
    facts_path = tmp_path / "facts.json"
    facts_path.write_text(json.dumps({"items": {
        "a": [{"fact": "a", "type": "champion", "quotes": [
            {"doc_id": "2002_FIFA_World_Cup", "quote": "Brazil  won the 2002 final"},
            {"doc_id": "2002_FIFA_World_Cup", "quote": "Champions: Brazil"}]}],
        "b": [{"fact": "b", "type": "champion", "quotes": [
            {"doc_id": "2002_FIFA_World_Cup", "quote": "Champions: Brazil"}]}],
        "c": [{"fact": "c", "type": "champion", "quotes": [
            {"doc_id": "1998_FIFA_World_Cup", "quote": "Champions: Brazil"}]}],
    }}), encoding="utf-8")
    result = bsf.refresh(facts_path)
    data = json.loads(facts_path.read_text(encoding="utf-8"))
    assert data["items"]["a"][0]["quotes"][0]["found_in"] == ["v1"]
    assert [data["items"][k][0]["stratum"] for k in "abc"] == ["both", "v1.1-only", "neither"]
    assert result["summary"]["strata"] == {"both": 1, "v1.1-only": 1, "neither": 1}
    assert len(result["problems"]) == 1  # the quote in the wrong article is found nowhere
