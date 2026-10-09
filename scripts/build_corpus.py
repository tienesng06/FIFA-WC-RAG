import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

import yaml

# Allow `python scripts/build_corpus.py` to import the repository's `src`
# package when the command is run from the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.corpus.collector import TxtFileLoader
from src.corpus.cleaner import TextCleaner
from src.corpus.chunker import DocumentChunker

def main():
    parser = argparse.ArgumentParser(description="Build the World Cup corpus.")
    parser.add_argument("--config", default="configs/corpus.yaml")
    args = parser.parse_args()

    config_path = Path(args.config)

    with config_path.open(encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if config["data_source"] != "local":
        raise ValueError("Only 'local' data source is supported in this script.")

    loader = TxtFileLoader(config["raw_dir"])
    cleaner = TextCleaner()
    chunker = DocumentChunker(
        max_tokens=config["chunking"]["max_tokens"],
        overlap=config["chunking"]["overlap"],
    )

    documents = loader.load()
    records = []
    seen_chunk_ids = set()

    for document in documents:
        cleaned_text = cleaner.clean(document["text"])

        clean_document = {
            **document,
            "text": cleaned_text,
        }

        chunks = chunker.chunk(clean_document)

        if not chunks:
            raise ValueError(f"No chunks produced for document:{document['doc_id']}")
        
        for chunk in chunks:
            record = asdict(chunk)
            record["year"] = document["year"]
            record["source_file"] = document["source_file"]

            if record["chunk_id"] in seen_chunk_ids:
                raise ValueError(f"Duplicate chunk ID: {record['chunk_id']}")

            seen_chunk_ids.add(record["chunk_id"])
            records.append(record)

        print(f"{document['doc_id']}: {len(chunks)} chunks")

    output_path = Path(config["processed_path"])
    output_path.parent.mkdir(parents=True, exist_ok=True)

    temp_path = output_path.with_suffix(output_path.suffix + ".tmp")

    with temp_path.open("w", encoding="utf-8", newline="\n") as file:
        for record in records:
            line = json.dumps(record, ensure_ascii=False)
            file.write(line + "\n")

    temp_path.replace(output_path)

    print()
    print("Documents processed:", len(documents))
    print("Chunks written:", len(records))
    print("Output file:", output_path)

if __name__ == "__main__":
    main()
