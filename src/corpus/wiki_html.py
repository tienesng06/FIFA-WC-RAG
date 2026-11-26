"""Convert Wikipedia article HTML (MediaWiki ``action=parse``) to retrieval text.

Corpus v1 (Kaggle) and ``explaintext`` extracts keep prose only: infoboxes,
tables and match boxes are dropped, so facts such as a final's score, a
tournament's goal total or award winners are missing or survive only as
year-less lists. This converter keeps them as self-contained lines:

* ``== Section > Subsection ==`` heading lines (read by ``DocumentChunker``);
* paragraphs and list items as text (goal-count headings such as "10 goals"
  are attached to the following list items);
* the infobox as ``Key: value.`` lines under ``== Tournament summary ==``;
* each ``wikitable`` row as ``Column: value; Column: value.`` (row/col spans
  expanded, caption prefixed);
* each ``footballbox`` as one match sentence with date, score, goals, venue,
  attendance and referee.

Reference, navigation and media elements are dropped, and the article stops
at closing sections such as "References" or "See also".
"""
from __future__ import annotations

import re

from bs4 import BeautifulSoup, NavigableString, Tag

STOP_SECTIONS = {"references", "notes", "external links", "see also", "further reading",
                 "bibliography", "sources", "citations", "footnotes", "notes and references"}
DROP_SELECTORS = ("sup.reference", "span.mw-editsection", ".navbar", "style", "link", "meta",
                  "span.sortkey", ".noprint", ".mw-empty-elt", "sup.noprint")
SKIP_CLASSES = {"navbox", "navbox-styles", "hatnote", "sistersitebox", "side-box", "portal-bar",
                "shortdescription", "sports-table-notes", "reflist", "mw-references-wrap",
                "thumb", "tright", "tleft", "metadata", "ambox", "toc", "authority-control"}
GOAL_HEADING = re.compile(r"^(?:\d+\s+(?:own\s+)?goals?|own\s+goals?)$", re.I)


def _norm(text: str) -> str:
    text = text.replace("\xa0", " ").replace("\ufeff", "")
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+([,.;:)\]])", r"\1", text)
    text = re.sub(r"([(\[])\s+", r"\1", text)
    return text


def _text(element: Tag, separator: str = "") -> str:
    """Element text; a line break inside a phrase ("Eliminated in<br>group stage") becomes a
    space, one between items ("Pelé<br>Gérson") becomes "; "."""
    for br in element.find_all("br"):
        br.replace_with(NavigableString("\x00"))
    text = re.sub(r"\s*\x00\s*(?=[a-z])", " ", element.get_text(separator))
    return _norm(text.replace("\x00", "; "))


def _classes(element: Tag) -> set[str]:
    return set(element.get("class") or [])


def _hidden(element: Tag) -> bool:
    return "display:none" in (element.get("style") or "").replace(" ", "")


def _strip_noise(root: Tag) -> None:
    for selector in DROP_SELECTORS:
        for element in root.select(selector):
            element.decompose()
    for element in root.find_all(_hidden):
        element.decompose()
    _drop_table_footnote_marks(root)


def _drop_table_footnote_marks(root: Tag) -> None:
    """Drop bare ``<sup>1</sup>`` marks in a table when a note right after the table
    starts with the same mark ("1 Oliver Kahn is the only goalkeeper ..."); otherwise
    the mark reads as part of the value ("Golden Ball: Oliver Kahn 1"). Superscripts
    without such a note (e.g. the channel name "France 2") are kept."""
    for table in root.find_all("table"):
        notes, sibling = [], table
        for _ in range(3):
            sibling = sibling.find_next_sibling() if sibling is not None else None
            if sibling is None:
                break
            notes.append(_norm(sibling.get_text(" ")))
        for sup in table.find_all("sup"):
            mark = sup.get_text(strip=True)
            if re.fullmatch(r"\d{1,2}|[*†‡]", mark) and any(note.startswith(mark + " ") for note in notes):
                sup.decompose()


def table_rows(table: Tag) -> list[list[tuple[str, bool, int]]]:
    """Return the table as a grid of (text, is_header, cell_id); spans are expanded."""
    grid: list[list[tuple[str, bool, int] | None]] = []
    pending: dict[tuple[int, int], tuple[str, bool, int]] = {}
    cell_id = 0
    rows = [tr for tr in table.find_all("tr") if tr.find_parent("table") is table]
    for r, tr in enumerate(rows):
        row: list[tuple[str, bool, int] | None] = []
        col = 0
        cells = [c for c in tr.find_all(["th", "td"], recursive=False)]
        queue = list(cells)
        while queue or (r, col) in pending:
            if (r, col) in pending:
                row.append(pending.pop((r, col)))
                col += 1
                continue
            cell = queue.pop(0)
            # Map/image cells (location maps spanning many rows) carry no tabular value; keep
            # their spans so later columns stay aligned, but drop their text.
            layout = cell.select_one(".locmap, .mw-kartographer-map, .mw-kartographer-maplink, figure, .thumb")
            value = ("" if layout is not None else _text(cell, " "), cell.name == "th", cell_id)
            cell_id += 1
            rowspan = int(re.sub(r"\D", "", cell.get("rowspan", "1")) or 1)
            colspan = int(re.sub(r"\D", "", cell.get("colspan", "1")) or 1)
            for dc in range(colspan):
                row.append(value)
                for dr in range(1, rowspan):
                    pending[(r + dr, col + dc)] = value
            col += colspan
        grid.append(row)
    return [[cell for cell in row if cell is not None] for row in grid]


def linearize_table(table: Tag, outer_prefix: str = "") -> list[str]:
    """One line per data row: ``Caption — Column: value; ...``.

    Tables nested in a cell (layout tables that place several lists side by side)
    are linearized on their own, under the outer caption, and removed from the cell.
    """
    caption = table.find("caption")
    if caption is not None and caption.find_parent("table") is not table:
        caption = None
    prefix = outer_prefix + (_text(caption) + " — " if caption else "")
    if caption:
        caption.decompose()
    nested_lines = []
    for nested in [n for n in table.find_all("table") if n.find_parent("table") is table]:
        nested_lines.extend(linearize_table(nested, prefix))
        nested.decompose()
    grid = [row for row in table_rows(table) if any(text for text, _, _ in row)]
    width = max((len(row) for row in grid), default=0)

    def column_names(header_rows):
        names = []
        for col in range(width):
            parts = []
            for row in header_rows:
                if col < len(row) and row[col][0] and row[col][0] not in parts:
                    parts.append(row[col][0])
            names.append(" – ".join(parts))
        return names

    def is_header_row(row):
        filled = [is_header for text, is_header, _ in row if text]
        return bool(filled) and all(filled)

    def is_title_row(row):
        return len({ident for text, _, ident in row if text}) == 1 and len(row) == width and width > 1

    # Every run of header rows starts a new header, so tables that repeat headers
    # mid-table (award tables: Ball row, Boot row, Glove row; transposed venue tables:
    # city row, then stadium/capacity rows) label each data row by the header right
    # above it. A single full-width header cell followed by another header row is a
    # title, not a column name.
    lines, names, header_rows, previous_was_header, title = [], [], [], False, ""
    for index, row in enumerate(grid):
        if is_header_row(row):
            following = grid[index + 1] if index + 1 < len(grid) else None
            if is_title_row(row) and following is not None and is_header_row(following):
                title = row[0][0]
                previous_was_header = False
                header_rows = []
                continue
            header_rows = header_rows + [row] if previous_was_header else [row]
            names = column_names(header_rows)
            previous_was_header = True
            continue
        previous_was_header = False
        pairs, seen = [], set()
        for col, (text, _, ident) in enumerate(row):
            if not text or ident in seen:
                continue
            seen.add(ident)
            name = names[col] if col < len(names) else ""
            pairs.append(f"{name}: {text}" if name and name != text else text)
        if pairs:
            lead = prefix + (f"{title} — " if title and title not in prefix else "")
            lines.append(lead + "; ".join(pairs) + ".")
    return lines + nested_lines


def linearize_infobox(table: Tag, title: str = "") -> list[str]:
    """``<title> – Key: value.`` lines; the title makes each line name its tournament."""
    prefix = f"{title} – " if title else ""
    lines = []
    for tr in table.find_all("tr"):
        header, data = tr.find("th"), tr.find("td")
        if not header or not data:
            continue
        key, value = _text(header, " "), _text(data, " ")
        if key and value and "←" not in key + value:
            lines.append(f"{prefix}{key}: {value}.")
    return lines


def linearize_match(box: Tag, context: str = "") -> str:
    """One sentence per match; ``context`` (e.g. "1998 FIFA World Cup – Final") names the match."""
    def part(selector, separator=" "):
        element = box.select_one(selector)
        return _text(element, separator) if element else ""

    for report in box.find_all("a", string=re.compile(r"^\s*Report\s*$")):
        report.decompose()
    home, score, away = part(".fhome"), part(".fscore"), part(".faway")
    sentence = f"{context} match" if context else "Match"
    date = part(".fdate")
    if date:
        sentence += f" on {date}"
    sentence += f": {home} {score} {away}."
    # Rows after a "Penalties" header row describe the shoot-out (takers and its score),
    # not goals; keep them apart so takers are not read as goal scorers.
    goal_rows, shootout_rows, in_shootout = [], [], False
    event = box.select_one("table.fevent")
    for tr in (event.find_all("tr") if event else []):
        cells = tr.find_all(["th", "td"], recursive=False)
        if len(cells) == 1 and re.match(r"^\s*Penalties\s*$", cells[0].get_text()):
            in_shootout = True
        elif "fgoals" in (tr.get("class") or []):
            (shootout_rows if in_shootout else goal_rows).append(tr)

    def side(rows, selector):
        return "; ".join(_text(li, " ") for row in rows for li in row.select(f"{selector} li")) or \
            "; ".join(_text(cell, " ") for row in rows for cell in row.select(selector) if _text(cell, " "))

    goals_home, goals_away = side(goal_rows, ".fhgoal"), side(goal_rows, ".fagoal")
    if goals_home or goals_away:
        sentence += f" Goals – {home}: {goals_home or 'none'}; {away}: {goals_away or 'none'}."
    if shootout_rows:
        middle = [cell for row in shootout_rows for cell in row.find_all("th", recursive=False)]
        result = _text(middle[0], " ") if middle else ""
        sentence += f" Penalties: {home} {result} {away}" if result else " Penalties"
        takers_home, takers_away = side(shootout_rows, ".fhgoal"), side(shootout_rows, ".fagoal")
        if takers_home or takers_away:
            sentence += f" (takers – {home}: {takers_home or 'none'}; {away}: {takers_away or 'none'})"
        sentence += "."
    winner = _match_winner(home, score, away, result if shootout_rows else "")
    if winner:
        sentence += f" Winner: {winner}."
    right = box.select_one(".fright")
    if right:
        parts = [_text(div, " ") for div in right.find_all("div", recursive=False)] or [_text(right, " ")]
        parts = [part.rstrip(".") for part in parts if part]
        if parts:
            sentence += f" Venue: {parts[0]}." + "".join(f" {part}." for part in parts[1:])
    return _norm(sentence)


def _match_winner(home: str, score: str, away: str, shootout: str = "") -> str:
    """Name the winner, because the score lists the home team first ("Brazil 0–3 France")."""
    goals = re.match(r"\s*(\d+)\s*–\s*(\d+)", score)
    if not goals or not home or not away:
        return ""
    home_goals, away_goals = map(int, goals.groups())
    if home_goals != away_goals:
        return home if home_goals > away_goals else away
    pens = re.match(r"\s*(\d+)\s*–\s*(\d+)", shootout or "")
    if pens and pens.group(1) != pens.group(2):
        first, second = map(int, pens.groups())
        return f"{home if first > second else away} ({max(first, second)}–{min(first, second)} on penalties)"
    return ""


def html_to_text(html: str, title: str = "") -> str:
    """Return heading-marked plain text for ``DocumentChunker``.

    ``title`` (the page title) is repeated in infobox and match lines so that each
    line names its tournament even when retrieved on its own.
    """
    soup = BeautifulSoup(html, "html.parser")
    root = soup.select_one("div.mw-parser-output") or soup
    _strip_noise(root)
    out: list[str] = []
    infobox = root.select_one("table.infobox")
    if infobox is not None:
        lines = linearize_infobox(infobox, title)
        infobox.decompose()
        if lines:
            out += ["== Tournament summary =="] + lines + ["== Introduction =="]
    path: list[str] = []
    goal_heading = None

    def emit_list(element: Tag) -> None:
        for li in element.find_all("li"):
            if li.find(["ul", "ol"]):
                own = "".join(str(c) for c in li.children if not (isinstance(c, Tag) and c.name in ("ul", "ol")))
                text = _norm(BeautifulSoup(own, "html.parser").get_text(""))
            else:
                text = _text(li)
            if text:
                out.append(f"{goal_heading}: {text}" if goal_heading else text)

    def walk(container: Tag) -> bool:
        nonlocal goal_heading
        for node in container.children:
            if not isinstance(node, Tag):
                continue
            classes = _classes(node)
            if classes & SKIP_CLASSES or node.name in ("figure", "hr"):
                continue
            if "mw-heading" in classes or node.name in ("h2", "h3", "h4"):
                heading = node if node.name in ("h2", "h3", "h4") else node.find(["h2", "h3", "h4"])
                if heading is None:
                    continue
                level = int(heading.name[1])
                heading_text = _text(heading)
                if level == 2 and heading_text.lower() in STOP_SECTIONS:
                    return False
                path[:] = path[: level - 2] + [heading_text]
                out.append(f"== {' > '.join(path)} ==")
                goal_heading = None
            elif node.name == "p":
                text = _text(node)
                if not text:
                    continue
                if GOAL_HEADING.match(text):
                    goal_heading = text
                else:
                    goal_heading = None
                    out.append(text)
            elif node.name in ("ul", "ol"):
                emit_list(node)
            elif node.name == "dl":
                for item in node.find_all(["dt", "dd"]):
                    text = _text(item)
                    if text:
                        if item.name == "dt" and GOAL_HEADING.match(text):
                            goal_heading = text
                        else:
                            out.append(f"{goal_heading}: {text}" if goal_heading and item.name == "dd" else text)
            elif node.name == "table":
                if "wikitable" in classes:
                    out.extend(linearize_table(node))
                elif "infobox" in classes:
                    out.extend(linearize_infobox(node, title))
            elif node.name == "div":
                if "footballbox" in classes:
                    stage = path[-1] if path else ""
                    context = " – ".join(part for part in (title, stage) if part)
                    out.append(linearize_match(node, context))
                elif "div-col" in classes:
                    emit_list(node)
                elif not classes:
                    continue  # class-less divs hold footnotes and reference lists
                elif not walk(node):
                    return False
        return True

    walk(root)
    return "\n".join(line for line in out if line.strip())
