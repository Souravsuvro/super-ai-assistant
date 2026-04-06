"""
Super AI Assistant — RAG Retriever
====================================
Retrieves relevant brand context for campaigns.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Optional
from loguru import logger

from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings

from src.config import settings

COLLECTION_NAME = "super_ai_brand_knowledge"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def get_vectorstore() -> Chroma:
    """Returns the ChromaDB vectorstore (cached singleton)."""
    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
    persist_dir = settings.ensure_chroma_dir()
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(persist_dir),
    )


def retrieve_brand_context(query: str, k: int = 4) -> str:
    """
    Retrieves relevant brand context for a query.
    Returns formatted string of top-k relevant chunks.
    """
    try:
        store = get_vectorstore()
        count = store._collection.count()

        if count == 0:
            logger.warning("⚠️  ChromaDB is empty. Run: python scripts/index_data.py")
            return "No brand context available. Run scripts/index_data.py to index brand data."

        docs = store.similarity_search(query, k=k)
        if not docs:
            return "No relevant brand context found for this query."

        context_parts = []
        for i, doc in enumerate(docs, 1):
            source = doc.metadata.get("source", "unknown")
            context_parts.append(f"[{source.upper()} {i}]\n{doc.page_content}")

        return "\n\n---\n\n".join(context_parts)

    except Exception as e:
        logger.warning(f"⚠️  RAG retrieval error: {e}")
        return f"Brand context unavailable: {str(e)}"
