"""Integration checks for the local text-to-JSONL corpus command."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[2]


class BuildCorpusTests(unittest.TestCase):
    def test_cli_loads_cleans_chunks_and_preserves_source_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            raw_dir = root / "raw"
            raw_dir.mkdir()
            (raw_dir / "1930_FIFA_World_Cup.txt").write_text(
                "== Tournament summary ==\nUruguay won the tournament.\n",
                encoding="utf-8",
            )
            (raw_dir / "2022_FIFA_World_Cup.txt").write_text(
                "2022 FIFA World Cup\n"
                "== Tournament summary ==\nQatar hosted the tournament.\n"
                "== Final ==\nArgentina beat France on penalties. [1]\n"
                "== References ==\nThis is a reference, not an answer.\n",
                encoding="utf-8",
            )
            output = root / "processed" / "chunks.jsonl"
            config_path = root / "corpus.yaml"
            config_path.write_text(
                yaml.safe_dump(
                    {
                        "data_source": "local",
                        "raw_dir": str(raw_dir),
                        "processed_path": str(output),
                        "chunking": {"max_tokens": 12, "overlap": 2},
                    }
                ),
                encoding="utf-8",
            )

            result = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts/build_corpus.py"),
                 "--config", str(config_path)],
                cwd=root,
                text=True,
                capture_output=True,
                check=True,
            )
            self.assertIn("from 2 documents", result.stdout)

            records = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
            self.assertTrue(records)
            self.assertEqual({record["year"] for record in records}, {1930, 2022})
            final_chunks = [record for record in records if record["section"] == "Final"]
            self.assertEqual(len(final_chunks), 1)
            final = final_chunks[0]
            self.assertEqual(final["doc_id"], "2022_FIFA_World_Cup")
            self.assertEqual(final["chunk_id"], "2022_FIFA_World_Cup_chunk_003")
            self.assertEqual(final["source_url"], "https://en.wikipedia.org/wiki/2022_FIFA_World_Cup")
            self.assertEqual(final["source_file"], "2022_FIFA_World_Cup.txt")
            self.assertEqual(len(final["source_sha256"]), 64)
            self.assertIn("Argentina beat France", final["text"])
            self.assertNotIn("[1]", final["text"])
            self.assertTrue(all("This is a reference" not in record["text"] for record in records))


if __name__ == "__main__":
    unittest.main()
