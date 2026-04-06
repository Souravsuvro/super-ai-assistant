"""Proxy to src.rag.retriever for clean imports from memory module."""
from src.rag.retriever import retrieve_brand_context, get_vectorstore

__all__ = ["retrieve_brand_context", "get_vectorstore"]
