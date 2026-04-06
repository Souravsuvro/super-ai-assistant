"""
Super AI Assistant — RAG Indexer
==================================
Indexes brand data (products, guidelines) into ChromaDB for RAG retrieval.
Uses free local embeddings (sentence-transformers) — no API cost.

Run once: python scripts/index_data.py
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional
from loguru import logger

from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_chroma import Chroma

from src.config import settings

# ── Constants ─────────────────────────────────────────────────────────────────
COLLECTION_NAME = "super_ai_brand_knowledge"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"  # Free, local, fast


def _get_embeddings() -> HuggingFaceEmbeddings:
    """Load free local embedding model."""
    logger.info(f"📦 Loading embedding model: {EMBEDDING_MODEL}")
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def _load_products(products_file: Path) -> list[Document]:
    """Load products.json into LangChain Documents."""
    if not products_file.exists():
        logger.warning(f"⚠️  Products file not found: {products_file}")
        return []

    with open(products_file, "r", encoding="utf-8") as f:
        products = json.load(f)

    documents = []
    for product in products:
        # Build rich text representation
        text = f"""
Product: {product.get('name', '')}
Category: {product.get('category', '')}
Description: {product.get('description', '')}
Key Features: {', '.join(product.get('features', []))}
Target Audience: {product.get('target_audience', '')}
Price: {product.get('price', '')}
Call-to-Action: {product.get('cta', '')}
Tags: {', '.join(product.get('tags', []))}
        """.strip()

        doc = Document(
            page_content=text,
            metadata={
                "source": "products",
                "product_id": product.get("id", ""),
                "product_name": product.get("name", ""),
                "category": product.get("category", ""),
            },
        )
        documents.append(doc)

    logger.info(f"📦 Loaded {len(documents)} products")
    return documents


def _load_brand_guidelines(guidelines_file: Path) -> list[Document]:
    """Load brand_guidelines.md into LangChain Documents."""
    if not guidelines_file.exists():
        logger.warning(f"⚠️  Brand guidelines not found: {guidelines_file}")
        return []

    with open(guidelines_file, "r", encoding="utf-8") as f:
        content = f.read()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n## ", "\n### ", "\n\n", "\n", " "],
    )
    chunks = splitter.split_text(content)

    documents = []
    for i, chunk in enumerate(chunks):
        doc = Document(
            page_content=chunk,
            metadata={
                "source": "brand_guidelines",
                "chunk_index": i,
            },
        )
        documents.append(doc)

    logger.info(f"📖 Loaded {len(documents)} brand guideline chunks")
    return documents


def index_brand_data(
    data_dir: Optional[Path] = None,
    force_reindex: bool = False,
) -> Chroma:
    """
    Index all brand data into ChromaDB.

    Args:
        data_dir: Directory containing products.json and brand_guidelines.md
        force_reindex: If True, clear existing data and reindex

    Returns:
        Configured Chroma vectorstore
    """
    data_dir = data_dir or Path("data")
    persist_dir = settings.ensure_chroma_dir()

    embeddings = _get_embeddings()
    vectorstore = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(persist_dir),
    )

    # Check if already indexed
    existing_count = vectorstore._collection.count()
    if existing_count > 0 and not force_reindex:
        logger.info(f"📚 ChromaDB already has {existing_count} documents. Use force_reindex=True to reindex.")
        return vectorstore

    # Load documents
    all_documents = []
    all_documents.extend(_load_products(data_dir / "products.json"))
    all_documents.extend(_load_brand_guidelines(data_dir / "brand_guidelines.md"))

    if not all_documents:
        logger.warning("⚠️  No documents to index. Create data/products.json and data/brand_guidelines.md")
        return vectorstore

    # Clear if force reindex
    if force_reindex and existing_count > 0:
        logger.info("🗑️  Clearing existing ChromaDB collection...")
        vectorstore._collection.delete(
            where={"source": {"$in": ["products", "brand_guidelines"]}}
        )

    # Index documents
    logger.info(f"🔍 Indexing {len(all_documents)} documents into ChromaDB...")
    vectorstore.add_documents(all_documents)

    final_count = vectorstore._collection.count()
    logger.success(f"✅ Indexed {final_count} document chunks into ChromaDB")

    return vectorstore
