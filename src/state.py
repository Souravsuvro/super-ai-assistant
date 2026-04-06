"""
Super AI Assistant — Shared State Definitions
==============================================
Every agent reads from and writes to these typed state objects.
Pattern from marketing-agent-mini/content-cue-agent.

Phase 1: CampaignState — the shared memory for the Marketing Engine.
"""
from __future__ import annotations

from typing import Annotated, Any, Literal, Optional
from typing_extensions import TypedDict
import operator
import uuid
from datetime import datetime


# ── Platform types ────────────────────────────────────────────────────────────
Platform = Literal["facebook", "instagram", "linkedin", "whatsapp", "blog", "email", "google_ads"]
CampaignStatus = Literal[
    "pending",
    "generating",
    "awaiting_review",
    "approved",
    "rejected",
    "published",
    "failed",
]


# ── Campaign Brief ────────────────────────────────────────────────────────────
class CampaignBrief(TypedDict, total=False):
    """Input brief provided by the user."""
    campaign_id: str
    product_name: str          # e.g. "Friends Cars Airport Transfer"
    product_description: str   # What is it? Key features?
    target_audience: str       # e.g. "Business travellers in South London"
    platforms: list[Platform]  # Which platforms to generate for
    tone: str                  # e.g. "professional", "exciting", "friendly"
    key_benefits: list[str]    # 3-5 key selling points
    call_to_action: str        # e.g. "Book Now", "Get a Quote"
    special_offer: str         # e.g. "10% off first booking"
    language: Literal["en", "bn", "en+bn"]  # English, Bangla, or mixed
    brand_guidelines: str      # Retrieved from RAG
    additional_instructions: str


# ── Generated Content per Platform ──────────────────────────────────────────
class PlatformContent(TypedDict, total=False):
    platform: Platform
    headline: str
    body_text: str
    hashtags: list[str]
    cta_button: str
    character_count: int
    image_prompt: str
    image_url: str
    metadata: dict[str, Any]


# ── Blog Post ─────────────────────────────────────────────────────────────────
class BlogPost(TypedDict, total=False):
    title: str
    meta_description: str
    focus_keyword: str
    body_markdown: str
    word_count: int
    seo_score: int
    internal_links: list[str]
    schema_markup: str


# ── Campaign State (the LangGraph shared memory) ──────────────────────────────
class CampaignState(TypedDict, total=False):
    """
    The central state object passed between all 6 marketing agents.
    Every field is optional — agents only write the fields they produce.
    Uses Annotated[list, operator.add] for aggregated lists.
    """

    # ── Identity ──────────────────────────────────────────────
    campaign_id: str
    created_at: str
    updated_at: str
    status: CampaignStatus
    current_agent: str

    # ── Input ─────────────────────────────────────────────────
    brief: CampaignBrief
    rag_context: str           # Brand guidelines + product data from ChromaDB

    # ── Generated content ─────────────────────────────────────
    platform_copy: dict[Platform, PlatformContent]   # One entry per platform
    blog_post: BlogPost
    ads_copy: dict[str, Any]   # Google Ads headlines + descriptions

    # ── Human-in-Loop ─────────────────────────────────────────
    human_approved: bool
    human_feedback: str        # Rejection reason / edit requests
    review_version: int        # How many review rounds we've done
    review_history: Annotated[list[dict], operator.add]  # Full review log

    # ── Quality ───────────────────────────────────────────────
    quality_issues: Annotated[list[str], operator.add]
    quality_passed: bool

    # ── Cost Tracking ─────────────────────────────────────────
    cost_report: dict[str, Any]   # From CostTracker.summary()
    total_cost_usd: float

    # ── Output ────────────────────────────────────────────────
    output_file: str           # Path to saved campaign file
    error: str                 # Error message if pipeline fails

    # ── Routing signals (set by agents to control graph flow) ─
    next_step: str             # Used by conditional edges
    should_generate_blog: bool
    should_generate_ads: bool


def initial_campaign_state(brief: CampaignBrief) -> CampaignState:
    """Creates a fresh CampaignState from a user brief."""
    campaign_id = brief.get("campaign_id") or f"campaign_{uuid.uuid4().hex[:8]}"
    now = datetime.utcnow().isoformat()
    return CampaignState(
        campaign_id=campaign_id,
        created_at=now,
        updated_at=now,
        status="pending",
        current_agent="orchestrator",
        brief={**brief, "campaign_id": campaign_id},
        rag_context="",
        platform_copy={},
        human_approved=False,
        human_feedback="",
        review_version=0,
        review_history=[],
        quality_issues=[],
        quality_passed=False,
        cost_report={},
        total_cost_usd=0.0,
        output_file="",
        error="",
        next_step="",
        should_generate_blog=True,
        should_generate_ads=False,
    )


# ── Master Orchestrator State (Phase 5+) ─────────────────────────────────────
class SuperAIState(TypedDict, total=False):
    """
    Future: Master state for the full Super AI system.
    Currently used as a placeholder for the top-level orchestrator.
    """
    session_id: str
    user_input: str
    module_selected: str       # Which of the 9 modules to route to
    active_campaigns: Annotated[list[str], operator.add]
    memory_context: str
    messages: Annotated[list[dict], operator.add]
