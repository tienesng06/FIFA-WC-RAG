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

from src.corpus.collector import TxtFileLoader, WikipediaLoader
from src.corpus.cleaner import TextCleaner
from src.corpus.chunker import DocumentChunker
from src.utils.io_utils import corpus_paths, save_jsonl, write_corpus_manifest

def main():
    parser = argparse.ArgumentParser(description="Build the World Cup corpus.")
    parser.add_argument("--config", default="configs/corpus.yaml")
    parser.add_argument("--corpus-version")
    args = parser.parse_args()

    config_path = Path(args.config)

    with config_path.open(encoding="utf-8") as file:
        config = yaml.safe_load(file)

    version = args.corpus_version or config.get("corpus_version", "v1")
    paths = corpus_paths(version)

    if config["data_source"] == "local":
        loader = TxtFileLoader(paths["raw"])
    elif config["data_source"] == "wikipedia":
        loader = WikipediaLoader(
            config=config.get("wikipedia", config),
            raw_root=paths["raw"],
            snapshot_dir=config.get("snapshot_dir"),
        )
    else:
        raise ValueError("data_source must be 'local' or 'wikipedia'.")
    cleaner = TextCleaner()
    chunking = config["chunking"]
    chunker_config = {
        "max_tokens": chunking["max_tokens"],
        "overlap": chunking["overlap"],
        "tokenizer": chunking.get("tokenizer", "cl100k_base"),
    }
    # Only recorded when set, so the v1 manifest keeps its original form.
    for key in ("strategy", "context_header"):
        if key in chunking:
            chunker_config[key] = chunking[key]
    chunker = DocumentChunker(
        max_tokens=chunker_config["max_tokens"],
        overlap=chunker_config["overlap"],
        encoding_name=chunker_config["tokenizer"],
        strategy=chunker_config.get("strategy", "tokens"),
        context_header=chunker_config.get("context_header", False),
    )

    source_documents = loader.load()
    documents = []
    for document in source_documents:
        documents.append({**document, "text": cleaner.clean(document["text"])})
    save_jsonl(documents, paths["documents"])
    records = []
    seen_chunk_ids = set()

    for document in documents:
        chunks = chunker.chunk(document)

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

    output_path = paths["chunks"]
    output_path.parent.mkdir(parents=True, exist_ok=True)

    temp_path = output_path.with_suffix(output_path.suffix + ".tmp")

    with temp_path.open("w", encoding="utf-8", newline="\n") as file:
        for record in records:
            line = json.dumps(record, ensure_ascii=False)
            file.write(line + "\n")

    temp_path.replace(output_path)

    write_corpus_manifest(
        version,
        output_path,
        num_docs=len(documents),
        num_chunks=len(records),
        chunker_config=chunker_config,
        source=config.get("source", "kaggle" if config["data_source"] == "local" else "wikipedia"),
    )

    print()
    print("Documents processed:", len(documents))
    print("Chunks written:", len(records))
    print("Output file:", output_path)

if __name__ == "__main__":
    main()
