#!/usr/bin/env python3
"""
index_data.py — CLI tool to index brand knowledge into ChromaDB.

Usage:
    python scripts/index_data.py                        # index default data/ directory
    python scripts/index_data.py --data-dir ./my_data   # custom data directory
    python scripts/index_data.py --reset                 # wipe and re-index
    python scripts/index_data.py --query "brand tone"   # test a retrieval query
"""

import argparse
import json
import sys
from pathlib import Path

# Ensure project root is on sys.path when run directly
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.config import get_settings
from src.rag.indexer import BrandKnowledgeIndexer


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Index brand knowledge documents into ChromaDB for RAG retrieval.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help="Path to the data directory (default: <project_root>/data)",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete existing ChromaDB collection and re-index from scratch",
    )
    parser.add_argument(
        "--query",
        type=str,
        default=None,
        help="Run a test similarity query after indexing and print top results",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=3,
        help="Number of results to return for --query (default: 3)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print detailed output during indexing",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = get_settings()

    data_dir = args.data_dir or (project_root / "data")

    print(f"\n{'='*60}")
    print("  Super AI Assistant — Brand Knowledge Indexer")
    print(f"{'='*60}")
    print(f"  Data directory : {data_dir}")
    print(f"  ChromaDB path  : {settings.chroma_persist_dir}")
    print(f"  Collection     : {settings.chroma_collection_name}")
    print(f"  Reset mode     : {'YES — wiping existing data' if args.reset else 'No'}")
    print(f"{'='*60}\n")

    if not data_dir.exists():
        print(f"[ERROR] Data directory not found: {data_dir}")
        sys.exit(1)

    # Initialise indexer
    indexer = BrandKnowledgeIndexer(
        persist_dir=settings.chroma_persist_dir,
        collection_name=settings.chroma_collection_name,
    )

    if args.reset:
        print("[INFO] Resetting ChromaDB collection...")
        indexer.reset_collection()
        print("[OK]   Collection cleared.\n")

    # Discover files to index
    files_indexed = 0
    docs_added = 0

    # Index Markdown files (brand guidelines, etc.)
    for md_file in sorted(data_dir.glob("*.md")):
        print(f"[INFO] Indexing markdown: {md_file.name}")
        text = md_file.read_text(encoding="utf-8")
        count = indexer.add_text_document(
            text=text,
            doc_id=md_file.stem,
            metadata={"source": str(md_file), "type": "markdown", "filename": md_file.name},
        )
        files_indexed += 1
        docs_added += count
        if args.verbose:
            print(f"         → {count} chunk(s) added")

    # Index JSON files (product data, etc.)
    for json_file in sorted(data_dir.glob("*.json")):
        if json_file.name.startswith("."):
            continue
        print(f"[INFO] Indexing JSON   : {json_file.name}")
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"[WARN] Could not parse {json_file.name}: {e}")
            continue

        # Flatten JSON to text for embedding
        text = json.dumps(data, indent=2)
        count = indexer.add_text_document(
            text=text,
            doc_id=json_file.stem,
            metadata={"source": str(json_file), "type": "json", "filename": json_file.name},
        )
        files_indexed += 1
        docs_added += count
        if args.verbose:
            print(f"         → {count} chunk(s) added")

    # Index plain text files
    for txt_file in sorted(data_dir.glob("*.txt")):
        print(f"[INFO] Indexing text   : {txt_file.name}")
        text = txt_file.read_text(encoding="utf-8")
        count = indexer.add_text_document(
            text=text,
            doc_id=txt_file.stem,
            metadata={"source": str(txt_file), "type": "text", "filename": txt_file.name},
        )
        files_indexed += 1
        docs_added += count

    print(f"\n[OK]  Indexed {files_indexed} file(s), {docs_added} total chunk(s).\n")

    # Optional: run a test query
    if args.query:
        print(f"[TEST] Running retrieval query: '{args.query}'")
        from src.rag.retriever import get_retriever
        retriever = get_retriever(
            persist_dir=settings.chroma_persist_dir,
            collection_name=settings.chroma_collection_name,
        )
        results = retriever.similarity_search(args.query, k=args.top_k)
        print(f"\n  Top {len(results)} result(s):\n")
        for i, doc in enumerate(results, 1):
            snippet = doc.page_content[:200].replace("\n", " ")
            source = doc.metadata.get("filename", "unknown")
            print(f"  [{i}] Source: {source}")
            print(f"       Snippet: {snippet}...")
            print()

    print("[DONE] Indexing complete.\n")


if __name__ == "__main__":
    main()
