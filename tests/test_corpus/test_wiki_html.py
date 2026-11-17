"""Corpus v1.1: HTML conversion keeps infobox, tables, match boxes and goal lists."""
from src.corpus.wiki_html import html_to_text

HTML = """<div class="mw-parser-output">
<table class="infobox"><tr><th colspan="2">Tournament details</th></tr>
<tr><th>Host country</th><td>Mexico</td></tr>
<tr><th>Goals scored</th><td>95 (2.97 per match)</td></tr>
<tr><th>←</th><td>1966 1974 →</td></tr></table>
<p>The 1970 World Cup was held in Mexico.<sup class="reference">[1]</sup></p>
<div class="mw-heading mw-heading2"><h2>Knockout stage<span class="mw-editsection">[edit]</span></h2></div>
<div class="mw-heading mw-heading3"><h3>Final</h3></div>
<div class="footballbox"><div class="fleft"><div class="fdate">21 June 1970</div></div>
<table class="fevent"><tr><th class="fhome">Brazil</th><th class="fscore">4–1</th><th class="faway">Italy</th></tr>
<tr class="fgoals"><td class="fhgoal"><ul><li>Pelé 18'</li></ul></td><td class="fagoal"><ul><li>Boninsegna 37'</li></ul></td></tr></table>
<div class="fright"><div>Estadio Azteca, Mexico City</div><div>Attendance: 107,412</div></div></div>
<div class="mw-heading mw-heading2"><h2>Statistics</h2></div>
<table class="wikitable"><caption>Group 1</caption>
<tr><th>Pos</th><th>Team</th><th>Pts</th></tr>
<tr><td>1</td><td>Soviet Union</td><td>5</td></tr>
<tr><td rowspan="2">2</td><td>Mexico</td><td>5</td></tr>
<tr><td>Belgium</td><td>2</td></tr></table>
<p><b>10 goals</b></p><div class="div-col"><ul><li>Gerd Müller</li></ul></div>
<div class="navbox">FIFA World Cup navigation</div>
<div>^ a footnote</div>
<div class="mw-heading mw-heading2"><h2>References</h2></div>
<p>Should be cut.</p>
</div>"""


def test_html_to_text_keeps_structured_facts():
    text = html_to_text(HTML, "1970 FIFA World Cup")
    lines = text.splitlines()
    assert lines[0] == "== Tournament summary =="
    assert "1970 FIFA World Cup – Host country: Mexico." in lines
    assert "1970 FIFA World Cup – Goals scored: 95 (2.97 per match)." in lines
    assert "== Knockout stage > Final ==" in lines
    match = next(line for line in lines if "match on" in line)
    assert match.startswith("1970 FIFA World Cup – Final match on 21 June 1970: Brazil 4–1 Italy.")
    assert "Goals – Brazil: Pelé 18'; Italy: Boninsegna 37'." in match
    assert "Venue: Estadio Azteca, Mexico City. Attendance: 107,412." in match
    assert "Group 1 — Pos: 1; Team: Soviet Union; Pts: 5." in lines
    assert "Group 1 — Pos: 2; Team: Belgium; Pts: 2." in lines  # rowspan carried down
    assert "10 goals: Gerd Müller" in lines
    for dropped in ("[1]", "[edit]", "navigation", "footnote", "Should be cut", "←"):
        assert dropped not in text


def test_shootout_and_mid_table_headers():
    html = """<div class="mw-parser-output">
<div class="mw-heading mw-heading2"><h2>Final</h2></div>
<div class="footballbox"><table class="fevent">
<tr><th class="fhome">Argentina</th><th class="fscore">3–3 (a.e.t.)</th><th class="faway">France</th></tr>
<tr class="fgoals"><td class="fhgoal"><ul><li>Messi 23'</li></ul></td><td class="fagoal"><ul><li>Mbappé 80'</li></ul></td></tr>
<tr><th colspan="3">Penalties</th></tr>
<tr class="fgoals"><td class="fhgoal"><ul><li>Messi</li></ul></td><th>4–2</th><td class="fagoal"><ul><li>Coman</li></ul></td></tr>
</table></div>
<table class="wikitable"><tr><th>Golden Ball</th><th>Silver Ball</th></tr><tr><td>Messi</td><td>Mbappé</td></tr>
<tr><th>Golden Boot</th><th>Silver Boot</th></tr><tr><td>Mbappé</td><td>Messi</td></tr>
<tr><th colspan="2">Golden Glove</th></tr><tr><td colspan="2">Martínez</td></tr></table>
</div>"""
    lines = html_to_text(html, "2022 FIFA World Cup").splitlines()
    match = next(line for line in lines if "match on" in line or "Final match" in line)
    assert "Goals – Argentina: Messi 23'; France: Mbappé 80'." in match
    assert "Penalties: Argentina 4–2 France (takers – Argentina: Messi; France: Coman)." in match
    assert "Golden Ball: Messi; Silver Ball: Mbappé." in lines
    assert "Golden Boot: Mbappé; Silver Boot: Messi." in lines
    assert "Golden Glove: Martínez." in lines


def test_layout_tables_titles_nested_tables_and_footnote_marks():
    html = """<div class="mw-parser-output">
<table class="wikitable"><tr><th>Berlin</th><th>Munich</th></tr>
<tr><td>Olympiastadion</td><td>Allianz Arena</td></tr>
<tr><th>Gelsenkirchen</th><td rowspan="2"><div class="locmap">Berlin Munich Gelsenkirchen Hamburg</div></td><th>Hamburg</th></tr>
<tr><td>Arena AufSchalke</td><td>AOL Arena</td></tr></table>
<table class="wikitable"><tr><th colspan="2">Teams listed by ranking</th></tr><tr><th>Rank</th><th>Country</th></tr>
<tr><td>1</td><td>Brazil</td></tr></table>
<table class="wikitable"><tr><td><table class="wikitable"><tr><th>Team</th><th>City</th></tr>
<tr><td>Angola</td><td>Celle</td></tr></table></td></tr></table>
<table class="wikitable"><tr><th>Golden Ball</th></tr><tr><td>Oliver Kahn<sup>1</sup></td></tr></table>
<p>1 Oliver Kahn is the only goalkeeper to have won the Golden Ball.</p>
<p>Own goals</p><ul><li>Jozef Barmoš (against England)</li></ul>
</div>"""
    lines = html_to_text(html, "2006 FIFA World Cup").splitlines()
    assert "Berlin: Olympiastadion; Munich: Allianz Arena." in lines
    assert "Gelsenkirchen: Arena AufSchalke; Hamburg: AOL Arena." in lines  # map cell blanked, no city pairs
    assert not any("Berlin: Gelsenkirchen" in line or "Munich Gelsenkirchen" in line for line in lines)
    assert "Teams listed by ranking — Rank: 1; Country: Brazil." in lines
    assert "Team: Angola; City: Celle." in lines
    assert "Golden Ball: Oliver Kahn." in lines
    assert "Own goals: Jozef Barmoš (against England)" in lines


def test_match_line_names_the_winner():
    from src.corpus.wiki_html import _match_winner
    assert _match_winner("Brazil", "0–3", "France") == "France"
    assert _match_winner("Argentina", "3–3 (a.e.t.)", "France", "4–2") == "Argentina (4–2 on penalties)"
    assert _match_winner("Italy", "0–0", "Israel") == ""
