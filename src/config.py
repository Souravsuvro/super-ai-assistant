"""
Super AI Assistant — Central Configuration
Loads from .env and provides typed settings for all modules.
"""
from __future__ import annotations
import os
from pathlib import Path
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── LLM API Keys ─────────────────────────────────────────
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    deepseek_api_key: str = Field(default="", alias="DEEPSEEK_API_KEY")
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    ideogram_api_key: str = Field(default="", alias="IDEOGRAM_API_KEY")

    # ── Routing ───────────────────────────────────────────────
    default_llm_tier: Literal["tier1", "tier2", "tier3"] = Field(
        default="tier1", alias="DEFAULT_LLM_TIER"
    )
    max_campaign_cost_usd: float = Field(default=0.50, alias="MAX_CAMPAIGN_COST_USD")

    # ── Database ──────────────────────────────────────────────
    chroma_persist_dir: str = Field(
        default="./data/chroma_db", alias="CHROMA_PERSIST_DIR"
    )

    # ── API Server ────────────────────────────────────────────
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    api_reload: bool = Field(default=True, alias="API_RELOAD")

    # ── Dashboard ─────────────────────────────────────────────
    dashboard_port: int = Field(default=8501, alias="DASHBOARD_PORT")

    # ── Logging ───────────────────────────────────────────────
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    langchain_tracing_v2: bool = Field(default=False, alias="LANGCHAIN_TRACING_V2")
    langchain_api_key: str = Field(default="", alias="LANGCHAIN_API_KEY")

    @property
    def has_tier2(self) -> bool:
        return bool(self.deepseek_api_key or self.openai_api_key)

    @property
    def has_tier3(self) -> bool:
        return bool(self.anthropic_api_key)

    @property
    def has_groq(self) -> bool:
        return bool(self.groq_api_key)

    def get_available_tiers(self) -> list[str]:
        tiers = []
        if self.has_groq:
            tiers.append("tier1")
        if self.has_tier2:
            tiers.append("tier2")
        if self.has_tier3:
            tiers.append("tier3")
        return tiers or ["tier1"]  # Always return at least tier1

    def ensure_chroma_dir(self) -> Path:
        path = Path(self.chroma_persist_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path


# Singleton settings instance
settings = Settings()

# Apply LangSmith tracing if configured
if settings.langchain_tracing_v2 and settings.langchain_api_key:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = settings.langchain_api_key
