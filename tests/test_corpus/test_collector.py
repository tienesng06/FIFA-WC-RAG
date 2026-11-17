import json
from pathlib import Path
from unittest.mock import Mock

from src.corpus.collector import TxtFileLoader, WikipediaLoader, canonical_doc_id
from src.utils.io_utils import corpus_paths


def test_canonical_doc_id_reproduces_all_v1_ids():
    raw = corpus_paths("v1")["raw"]
    expected = {path.stem.replace(" ", "_") for path in raw.glob("*.txt")}
    actual = {canonical_doc_id(path.name) for path in raw.glob("*.txt")}
    assert len(expected) == 23
    assert actual == expected
    assert canonical_doc_id("2022 FIFA World Cup.txt") == "2022_FIFA_World_Cup"
    assert canonical_doc_id("2022 FIFA World Cup") == "2022_FIFA_World_Cup"


def test_wikipedia_loader_fetches_and_writes_snapshot_with_mocked_http(tmp_path):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "query": {"pages": [{
            "title": "2022 FIFA World Cup",
            "extract": "Argentina won the tournament.",
            "fullurl": "https://en.wikipedia.org/wiki/2022_FIFA_World_Cup",
            "revisions": [{"revid": 123}],
        }]}
    }
    session = Mock()
    session.get.return_value = response
    loader = WikipediaLoader(
        pages=["2022 FIFA World Cup"],
        config={"user_agent": "DATH test contact@example.org", "delay_seconds": 0},
        raw_root=tmp_path / "raw",
        session=session,
    )
    documents = loader.load()
    assert documents[0]["doc_id"] == "2022_FIFA_World_Cup"
    assert documents[0]["source_type"] == "wikipedia"
    assert documents[0]["revision_id"] == 123
    assert session.get.call_args.kwargs["headers"]["User-Agent"] == "DATH test contact@example.org"
    snapshot = next((tmp_path / "raw").iterdir())
    record = json.loads((snapshot / "2022_FIFA_World_Cup.json").read_text(encoding="utf-8"))
    assert record["content_sha256"]
    assert (snapshot / "manifest.json").is_file()


def test_wikipedia_loader_reads_snapshot_without_http(tmp_path):
    snapshot = tmp_path / "snapshot"
    snapshot.mkdir()
    record = {
        "doc_id": "Test_Page",
        "page_title": "Test Page",
        "source_type": "wikipedia",
        "source_url": "https://en.wikipedia.org/wiki/Test_Page",
        "revision_id": 7,
        "fetched_at": "2026-10-26T00:00:00+00:00",
        "raw_content": "A saved page.",
    }
    import hashlib
    record["content_sha256"] = hashlib.sha256(record["raw_content"].encode()).hexdigest()
    (snapshot / "Test_Page.json").write_text(json.dumps(record), encoding="utf-8")
    session = Mock()
    docs = WikipediaLoader(snapshot_dir=snapshot, session=session).load()
    assert docs[0]["text"] == "A saved page."
    session.get.assert_not_called()


def test_wikipedia_loader_parse_mode_saves_html_converts_and_resumes(tmp_path):
    html = ('<div class="mw-parser-output"><table class="infobox"><tr><th>Champions</th><td>Argentina</td></tr>'
            '</table><p>Argentina won.</p></div>')
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {"parse": {"title": "2022 FIFA World Cup", "revid": 9, "text": html}}
    session = Mock()
    session.get.return_value = response
    config = {"user_agent": "DATH test", "delay_seconds": 0, "api": "parse"}
    docs = WikipediaLoader(pages=["2022 FIFA World Cup"], config=config, raw_root=tmp_path, session=session).load()
    assert session.get.call_args.kwargs["params"]["action"] == "parse"
    assert "2022 FIFA World Cup – Champions: Argentina." in docs[0]["text"]
    assert docs[0]["revision_id"] == 9
    snapshot = next(path for path in tmp_path.iterdir() if path.is_dir())
    record = json.loads((snapshot / "2022_FIFA_World_Cup.json").read_text(encoding="utf-8"))
    assert record["raw_format"] == "html" and record["raw_content"] == html
    session.get.reset_mock()
    again = WikipediaLoader(pages=["2022 FIFA World Cup"], config=config, raw_root=tmp_path, session=session).load()
    session.get.assert_not_called()  # same-day snapshot is reused
    assert again[0]["text"] == docs[0]["text"]
    offline = WikipediaLoader(snapshot_dir=snapshot, session=session).load()
    assert offline[0]["text"] == docs[0]["text"]


def test_wikipedia_loader_waits_for_retry_after_on_429(tmp_path):
    import requests
    limited = Mock(status_code=429, headers={"Retry-After": "7"})
    error = requests.HTTPError(response=limited)
    bad, good = Mock(), Mock()
    bad.raise_for_status.side_effect = error
    good.raise_for_status.return_value = None
    good.json.return_value = {"parse": {"revid": 1, "text": "<p>Text.</p>"}}
    session, waits = Mock(), []
    session.get.side_effect = [bad, good]
    loader = WikipediaLoader(pages=["X"], config={"user_agent": "t", "delay_seconds": 0, "api": "parse"},
                             raw_root=tmp_path, session=session, sleep=waits.append)
    assert loader.load()[0]["text"] == "Text."
    assert waits == [7]
