"""The corpus audit catches the conversion errors it was written for."""
from scripts.audit_corpus import audit, parse_match, winner

REFERENCE = {"2022": {"hosts": ["Qatar"], "champion": "Argentina", "runner_up": "France", "goals": 172,
                      "final": {"score": "3–3", "pens": "4–2"}, "Golden Ball": ["Lionel Messi"],
                      "Golden Boot": ["Kylian Mbappé"], "Golden Glove": ["Emiliano Martínez"]}}
GOOD = ["2022 FIFA World Cup – Host country: Qatar.", "2022 FIFA World Cup – Champions: Argentina (3rd title).",
        "2022 FIFA World Cup – Runners-up: France.", "2022 FIFA World Cup – Goals scored: 172 (2.69 per match).",
        "2022 FIFA World Cup – Best player: Lionel Messi.",
        "2022 FIFA World Cup – Final match on 18 December 2022: Argentina 3–3 (a.e.t.) France. Goals – Argentina: "
        "Messi 23', 108'; Di María 36'; France: Mbappé 80', 81', 118'. Penalties: Argentina 4–2 France (takers – "
        "Argentina: Messi; France: Coman). Winner: Argentina (4–2 on penalties). Venue: Lusail Stadium, Lusail.",
        "Golden Ball: Lionel Messi; Silver Ball: Kylian Mbappé.", "Golden Boot: Kylian Mbappé 8 goals, 2 assists.",
        "Pos: 1; Team: Argentina; Pld: 3; W: 2; D: 0; L: 1; GF: 5; GA: 2; GD: +3; Pts: 6; Qualification: Advance."]


def chunks(lines, section="Final"):
    return [{"chunk_id": "2022_FIFA_World_Cup_chunk_001", "year": 2022, "section": section,
             "text": "2022 FIFA World Cup — " + section + "\n" + "\n".join(lines)}]


def test_clean_lines_pass():
    assert dict(audit(chunks(GOOD), REFERENCE)) == {}


def test_known_conversion_errors_are_flagged():
    bad = [line.replace("Golden Ball: Lionel Messi; Silver Ball: Kylian Mbappé.",
                        "Golden Ball: Kylian Mbappé 8 goals; Silver Ball: Lionel Messi 7 goals.")
           .replace("Mbappé 80', 81', 118'", "Mbappé 80', 81', 118'; Coman 120'")
           .replace("Pts: 6", "Pts: 7").replace("Champions: Argentina", "Champions: France") for line in GOOD]
    issues = audit(chunks(bad), REFERENCE)
    assert issues["D. award line ≠ reference winner"]
    assert issues["A. match goals ≠ score"]
    assert issues["B. standings arithmetic"]
    assert issues["C. infobox ≠ final match"] and issues["F. infobox ≠ reference"]


def test_parse_match_and_winner():
    match = parse_match(GOOD[5])
    assert (match["hs"], match["as"], match["home_goals"], match["away_goals"], match["pens"]) == (3, 3, 3, 3, (4, 2))
    assert winner(match) == ("Argentina", "France")
