"""
Super AI Assistant — Tiered LLM Router
=======================================
Core cost-optimization engine. Routes each task to the cheapest model
that can handle it competently.

Tier Architecture (April 2026 pricing):
  TIER 1 — Groq Llama 3.3 70B  — $0.00 (free)       → routing, formatting, classification
  TIER 2 — DeepSeek V3.2        — $0.14/MTok input   → content generation, drafts, code
  TIER 3 — Claude Sonnet 4.6    — $3.00/MTok input   → final polish, client-facing output

Design pattern inspired by AnisurRahmann/content-cue-agent (84% cost reduction).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Literal, Optional
from collections import defaultdict

from langchain_core.language_models import BaseChatModel
from loguru import logger

from src.config import settings

# ── Task type → LLM tier mapping ─────────────────────────────────────────────
TASK_TIER_MAP: dict[str, str] = {
    # Tier 1 tasks (free)
    "routing":            "tier1",
    "classification":     "tier1",
    "formatting":         "tier1",
    "json_parsing":       "tier1",
    "validation":         "tier1",
    "summarization":      "tier1",
    "image_prompt":       "tier1",
    "adapter":            "tier1",
    "quality_check":      "tier1",
    "orchestration":      "tier1",

    # Tier 2 tasks (cheap, high quality)
    "copywriting":        "tier2",
    "content_generation": "tier2",
    "blog_writing":       "tier2",
    "social_media":       "tier2",
    "email_writing":      "tier2",
    "seo_content":        "tier2",
    "campaign_planning":  "tier2",
    "ads_copy":           "tier2",
    "code_generation":    "tier2",
    "code_review":        "tier2",
    "research":           "tier2",

    # Tier 3 tasks (premium quality only when needed)
    "client_communication": "tier3",
    "final_polish":         "tier3",
    "complex_reasoning":    "tier3",
    "strategy":             "tier3",
}


@dataclass
class LLMCallRecord:
    """Records a single LLM API call for cost tracking."""
    tier: str
    model: str
    task_type: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    timestamp: float = field(default_factory=time.time)


class CostTracker:
    """Tracks LLM usage and cost across a campaign or session."""

    # Approximate pricing per million tokens (April 2026)
    COST_PER_MILLION = {
        "tier1": {"input": 0.00,  "output": 0.00},   # Groq free tier
        "tier2": {"input": 0.14,  "output": 0.28},   # DeepSeek V3.2
        "tier3": {"input": 3.00,  "output": 15.00},  # Claude Sonnet 4.6
    }

    def __init__(self):
        self.records: list[LLMCallRecord] = []
        self._tier_totals: dict[str, dict] = defaultdict(
            lambda: {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cost": 0.0}
        )

    def record(
        self,
        tier: str,
        model: str,
        task_type: str,
        input_tokens: int,
        output_tokens: int,
        latency_ms: float = 0.0,
    ) -> LLMCallRecord:
        pricing = self.COST_PER_MILLION.get(tier, {"input": 0.0, "output": 0.0})
        cost = (
            (input_tokens / 1_000_000) * pricing["input"]
            + (output_tokens / 1_000_000) * pricing["output"]
        )
        record = LLMCallRecord(
            tier=tier,
            model=model,
            task_type=task_type,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=cost,
            latency_ms=latency_ms,
        )
        self.records.append(record)
        t = self._tier_totals[tier]
        t["calls"] += 1
        t["input_tokens"] += input_tokens
        t["output_tokens"] += output_tokens
        t["cost"] += cost
        return record

    @property
    def total_cost_usd(self) -> float:
        return sum(r.cost_usd for r in self.records)

    @property
    def total_calls(self) -> int:
        return len(self.records)

    def summary(self) -> dict:
        return {
            "total_calls": self.total_calls,
            "total_cost_usd": round(self.total_cost_usd, 6),
            "tiers": {
                tier: {
                    "calls": data["calls"],
                    "input_tokens": data["input_tokens"],
                    "output_tokens": data["output_tokens"],
                    "cost_usd": round(data["cost"], 6),
                }
                for tier, data in self._tier_totals.items()
            },
        }

    def print_report(self):
        from rich.table import Table
        from rich.console import Console

        console = Console()
        table = Table(title="LLM Cost Report", show_header=True)
        table.add_column("Tier", style="cyan")
        table.add_column("Calls", justify="right")
        table.add_column("Input Tokens", justify="right")
        table.add_column("Output Tokens", justify="right")
        table.add_column("Cost (USD)", justify="right", style="green")

        for tier, data in self._tier_totals.items():
            table.add_row(
                tier.upper(),
                str(data["calls"]),
                f"{data['input_tokens']:,}",
                f"{data['output_tokens']:,}",
                f"${data['cost']:.6f}",
            )

        table.add_row(
            "[bold]TOTAL[/bold]",
            str(self.total_calls),
            "",
            "",
            f"[bold]${self.total_cost_usd:.6f}[/bold]",
        )
        console.print(table)


class LLMRouter:
    """
    Central LLM router. Returns the best available model for a given task.

    Usage:
        router = LLMRouter()
        llm = router.get_llm("copywriting")   # → DeepSeek V3.2 (Tier 2)
        llm = router.get_llm("routing")        # → Groq Llama (Tier 1, free)
    """

    def __init__(self, cost_tracker: Optional[CostTracker] = None):
        self.cost_tracker = cost_tracker or CostTracker()
        self._llm_cache: dict[str, BaseChatModel] = {}

    def _build_tier1(self) -> Optional[BaseChatModel]:
        """Groq Llama 3.3 70B — free, 276 tokens/sec."""
        if not settings.has_groq:
            logger.warning("GROQ_API_KEY not set — Tier 1 unavailable")
            return None
        try:
            from langchain_groq import ChatGroq
            return ChatGroq(
                model="llama-3.3-70b-versatile",
                api_key=settings.groq_api_key,
                temperature=0.1,
                max_tokens=4096,
            )
        except ImportError:
            logger.error("langchain-groq not installed: pip install langchain-groq")
            return None

    def _build_tier2(self) -> Optional[BaseChatModel]:
        """DeepSeek V3.2 via OpenAI-compatible API — $0.14/MTok input."""
        if settings.deepseek_api_key:
            try:
                from langchain_openai import ChatOpenAI
                return ChatOpenAI(
                    model="deepseek-chat",
                    api_key=settings.deepseek_api_key,
                    base_url="https://api.deepseek.com/v1",
                    temperature=0.3,
                    max_tokens=8192,
                )
            except ImportError:
                logger.error("langchain-openai not installed")
                return None
        elif settings.openai_api_key:
            # Fallback to GPT-4o-mini if no DeepSeek key
            try:
                from langchain_openai import ChatOpenAI
                return ChatOpenAI(
                    model="gpt-4o-mini",
                    api_key=settings.openai_api_key,
                    temperature=0.3,
                    max_tokens=8192,
                )
            except ImportError:
                return None
        logger.warning("No Tier 2 key (DEEPSEEK_API_KEY / OPENAI_API_KEY) — falling back to Tier 1")
        return None

    def _build_tier3(self) -> Optional[BaseChatModel]:
        """Claude Sonnet 4.6 — highest quality, $3/MTok input."""
        if not settings.has_tier3:
            logger.warning("ANTHROPIC_API_KEY not set — Tier 3 unavailable")
            return None
        try:
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                model="claude-sonnet-4-6",
                api_key=settings.anthropic_api_key,
                temperature=0.3,
                max_tokens=8192,
            )
        except ImportError:
            logger.error("langchain-anthropic not installed")
            return None

    def get_llm(
        self,
        task_type: str,
        force_tier: Optional[Literal["tier1", "tier2", "tier3"]] = None,
    ) -> BaseChatModel:
        """
        Returns the best LLM for the given task type.
        Automatically falls back to lower tiers if higher ones aren't configured.
        """
        desired_tier = force_tier or TASK_TIER_MAP.get(task_type, "tier2")

        # Try desired tier, then cascade down to tier1
        tier_order = {
            "tier3": ["tier3", "tier2", "tier1"],
            "tier2": ["tier2", "tier1"],
            "tier1": ["tier1"],
        }.get(desired_tier, ["tier1"])

        for tier in tier_order:
            cache_key = tier
            if cache_key in self._llm_cache:
                return self._llm_cache[cache_key]

            builder = {
                "tier1": self._build_tier1,
                "tier2": self._build_tier2,
                "tier3": self._build_tier3,
            }.get(tier)

            if builder:
                llm = builder()
                if llm is not None:
                    self._llm_cache[cache_key] = llm
                    logger.debug(f"Task '{task_type}' → {tier.upper()} ({llm.__class__.__name__})")
                    return llm

        raise RuntimeError(
            "No LLM available. Please set at least GROQ_API_KEY in your .env file. "
            "Get a free key at https://console.groq.com"
        )

    def get_tracked_llm(self, task_type: str) -> "TrackedLLM":
        """Returns a tracked wrapper that records token usage automatically."""
        llm = self.get_llm(task_type)
        tier = TASK_TIER_MAP.get(task_type, "tier2")
        # Adjust tier if we fell back
        if hasattr(llm, 'model_name'):
            model_name = llm.model_name
        elif hasattr(llm, 'model'):
            model_name = llm.model
        else:
            model_name = "unknown"
        return TrackedLLM(llm, tier, model_name, task_type, self.cost_tracker)


class TrackedLLM:
    """Wraps a LangChain LLM and records cost on each call."""

    def __init__(
        self,
        llm: BaseChatModel,
        tier: str,
        model_name: str,
        task_type: str,
        tracker: CostTracker,
    ):
        self._llm = llm
        self._tier = tier
        self._model_name = model_name
        self._task_type = task_type
        self._tracker = tracker

    def invoke(self, messages, **kwargs):
        start = time.time()
        response = self._llm.invoke(messages, **kwargs)
        elapsed_ms = (time.time() - start) * 1000

        # Extract token usage from response metadata if available
        usage = getattr(response, "usage_metadata", None) or getattr(response, "response_metadata", {})
        input_tokens = 0
        output_tokens = 0
        if usage:
            input_tokens = getattr(usage, "input_tokens", 0) or usage.get("input_tokens", 0)
            output_tokens = getattr(usage, "output_tokens", 0) or usage.get("output_tokens", 0)

        self._tracker.record(
            tier=self._tier,
            model=self._model_name,
            task_type=self._task_type,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=elapsed_ms,
        )
        return response

    # Passthrough attributes
    def __getattr__(self, name):
        return getattr(self._llm, name)


# ── Module-level singleton ────────────────────────────────────────────────────
_router: Optional[LLMRouter] = None


def get_router() -> LLMRouter:
    global _router
    if _router is None:
        _router = LLMRouter()
    return _router


def get_tracked_llm(task_type: str) -> TrackedLLM:
    """Convenience function. Use this in agents."""
    return get_router().get_tracked_llm(task_type)
