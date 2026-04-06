"""
Super AI Assistant — LangGraph Campaign Workflow
=================================================
The main Phase 1 workflow: Marketing Campaign Engine

Graph flow:
  [START]
     ↓
  orchestrator_agent   (Tier 1: parse brief, retrieve RAG)
     ↓
  copy_agent           (Tier 2: generate all platform copy)
     ↓
  visual_agent         (Tier 1: refine image prompts, optionally generate)
     ↓
  adapter_agent        (Tier 1/pure Python: validate, format)
     ↓
  blog_agent (optional)(Tier 2: SEO blog post)
     ↓
  quality_agent        (Tier 1/rules: brand safety check)
     ↓
  ⏸️  human_review     (INTERRUPT: user approves/rejects/retries)
     ↓
  save_campaign        (Save to file + DB)
     ↓
  [END]

If rejected: loop back to copy_agent with feedback.
If error: route to error_handler.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command
from loguru import logger

from src.state import CampaignState, CampaignBrief, initial_campaign_state
from src.agents import (
    orchestrator_agent,
    copy_agent,
    visual_agent,
    adapter_agent,
    quality_agent,
    blog_agent,
)
from src.graph.routing import (
    route_after_orchestrator,
    route_after_copy,
    route_after_adapter,
    route_after_quality,
    route_after_human_review,
)
from src.llm_router import CostTracker, get_router
from src.memory.rag_retriever import retrieve_brand_context


# ── Human Review Node ─────────────────────────────────────────────────────────
def human_review_node(state: CampaignState) -> dict:
    """
    Human-in-the-loop interrupt node.
    Pauses execution and presents content for review.
    User must resume with: Command(resume={"approved": True/False, "feedback": "..."})
    """
    # Build review payload shown to user
    review_payload = {
        "campaign_id": state.get("campaign_id"),
        "status": "AWAITING YOUR REVIEW",
        "quality_issues": state.get("quality_issues", []),
        "quality_passed": state.get("quality_passed", False),
        "platforms": list(state.get("platform_copy", {}).keys()),
        "preview": _build_preview(state),
        "instructions": (
            "Review the generated content above. "
            "Resume with approved=True to save, or approved=False with feedback to regenerate."
        ),
    }

    # This PAUSES the graph — execution stops here until resumed
    human_response = interrupt(review_payload)

    approved = human_response.get("approved", False) if isinstance(human_response, dict) else False
    feedback = human_response.get("feedback", "") if isinstance(human_response, dict) else ""
    review_version = state.get("review_version", 0) + 1

    # Log review history
    review_entry = {
        "version": review_version,
        "approved": approved,
        "feedback": feedback,
        "timestamp": datetime.utcnow().isoformat(),
    }

    if approved:
        logger.success(f"✅ Human approved campaign v{review_version}")
    else:
        logger.info(f"🔄 Human rejected v{review_version}: '{feedback}'")

    # Update brief with feedback for regeneration
    updated_brief = dict(state.get("brief", {}))
    if feedback:
        existing_instructions = updated_brief.get("additional_instructions", "")
        updated_brief["additional_instructions"] = (
            f"{existing_instructions}\n\nREVISION FEEDBACK v{review_version}: {feedback}".strip()
        )

    return {
        "human_approved": approved,
        "human_feedback": feedback,
        "review_version": review_version,
        "review_history": [review_entry],
        "status": "approved" if approved else "generating",
        "brief": updated_brief,
        "current_agent": "save_campaign" if approved else "copy_agent",
    }


# ── Save Campaign Node ────────────────────────────────────────────────────────
def save_campaign_node(state: CampaignState) -> dict:
    """
    Saves approved campaign to file and updates state.
    """
    logger.info("💾 Saving campaign...")

    campaign_id = state.get("campaign_id", f"campaign_{uuid.uuid4().hex[:6]}")
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    output_dir = Path("outputs/campaigns")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{campaign_id}_{timestamp}.json"

    # Get cost report
    router = get_router()
    cost_report = router.cost_tracker.summary()

    campaign_data = {
        "campaign_id": campaign_id,
        "created_at": state.get("created_at"),
        "approved_at": datetime.utcnow().isoformat(),
        "brief": state.get("brief", {}),
        "platform_copy": state.get("platform_copy", {}),
        "blog_post": state.get("blog_post", {}),
        "quality_issues": state.get("quality_issues", []),
        "review_history": state.get("review_history", []),
        "cost_report": cost_report,
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(campaign_data, f, indent=2, ensure_ascii=False, default=str)

    logger.success(f"✅ Campaign saved: {output_file}")
    logger.info(f"💰 Total cost: ${cost_report.get('total_cost_usd', 0):.6f}")

    return {
        "status": "published",
        "output_file": str(output_file),
        "cost_report": cost_report,
        "total_cost_usd": cost_report.get("total_cost_usd", 0.0),
        "current_agent": "complete",
    }


# ── Error Handler Node ────────────────────────────────────────────────────────
def error_handler_node(state: CampaignState) -> dict:
    """Handles pipeline errors gracefully."""
    error = state.get("error", "Unknown error")
    logger.error(f"❌ Pipeline error: {error}")
    return {
        "status": "failed",
        "current_agent": "error",
    }


# ── RAG Context Loader ────────────────────────────────────────────────────────
def load_rag_context_node(state: CampaignState) -> dict:
    """Loads brand context from ChromaDB before orchestrator."""
    brief = state.get("brief", {})
    query = f"{brief.get('product_name', '')} {brief.get('product_description', '')}"

    try:
        context = retrieve_brand_context(query)
        logger.info(f"📚 RAG: Retrieved {len(context)} chars of brand context")
    except Exception as e:
        logger.warning(f"⚠️  RAG retrieval failed: {e}. Proceeding without context.")
        context = "No brand context available — proceed with general marketing best practices."

    return {"rag_context": context}


# ── Preview Builder ───────────────────────────────────────────────────────────
def _build_preview(state: CampaignState) -> dict:
    """Builds a human-readable preview of generated content."""
    preview = {}
    for platform, content in state.get("platform_copy", {}).items():
        preview[platform] = {
            "headline": content.get("headline", ""),
            "body_preview": content.get("body_text", "")[:200] + "...",
            "hashtags": content.get("hashtags", [])[:5],
        }

    blog = state.get("blog_post", {})
    if blog:
        preview["blog"] = {
            "title": blog.get("title", ""),
            "meta_description": blog.get("meta_description", ""),
            "word_count": blog.get("word_count", 0),
            "seo_score": blog.get("seo_score", 0),
        }
    return preview


# ── Build the LangGraph Application ──────────────────────────────────────────
def create_campaign_workflow(use_memory: bool = True) -> Any:
    """
    Builds and compiles the LangGraph campaign workflow.

    Args:
        use_memory: If True, uses MemorySaver for human-in-the-loop persistence.

    Returns:
        Compiled LangGraph application
    """
    builder = StateGraph(CampaignState)

    # ── Register nodes ─────────────────────────────────────────
    builder.add_node("load_rag_context",  load_rag_context_node)
    builder.add_node("orchestrator",      orchestrator_agent)
    builder.add_node("copy_agent",        copy_agent)
    builder.add_node("visual_agent",      visual_agent)
    builder.add_node("adapter_agent",     adapter_agent)
    builder.add_node("blog_agent",        blog_agent)
    builder.add_node("quality_agent",     quality_agent)
    builder.add_node("human_review",      human_review_node)
    builder.add_node("save_campaign",     save_campaign_node)
    builder.add_node("error_handler",     error_handler_node)

    # ── Define edges ───────────────────────────────────────────
    builder.add_edge(START,               "load_rag_context")
    builder.add_edge("load_rag_context",  "orchestrator")

    builder.add_conditional_edges(
        "orchestrator",
        route_after_orchestrator,
        {"copy_agent": "copy_agent", "error_handler": "error_handler"},
    )

    builder.add_conditional_edges(
        "copy_agent",
        route_after_copy,
        {"visual_agent": "visual_agent", "error_handler": "error_handler"},
    )

    builder.add_edge("visual_agent", "adapter_agent")

    builder.add_conditional_edges(
        "adapter_agent",
        route_after_adapter,
        {"blog_agent": "blog_agent", "quality_agent": "quality_agent"},
    )

    builder.add_edge("blog_agent", "quality_agent")

    builder.add_conditional_edges(
        "quality_agent",
        route_after_quality,
        {"human_review": "human_review", "error_handler": "error_handler"},
    )

    builder.add_conditional_edges(
        "human_review",
        route_after_human_review,
        {"save_campaign": "save_campaign", "copy_agent": "copy_agent"},
    )

    builder.add_edge("save_campaign", END)
    builder.add_edge("error_handler", END)

    # ── Compile with checkpointer for human-in-the-loop ────────
    checkpointer = MemorySaver() if use_memory else None
    app = builder.compile(checkpointer=checkpointer)

    logger.info("✅ Campaign workflow compiled successfully")
    return app


# ── Convenience Runner ────────────────────────────────────────────────────────
def run_campaign(
    brief: CampaignBrief,
    thread_id: Optional[str] = None,
    auto_approve: bool = False,
) -> dict:
    """
    Run the campaign workflow in CLI mode.

    Args:
        brief: Campaign brief dict
        thread_id: Optional thread ID for resuming interrupted runs
        auto_approve: If True, skip human review (testing mode)

    Returns:
        Final campaign state
    """
    app = create_campaign_workflow()
    thread_id = thread_id or f"thread_{uuid.uuid4().hex[:8]}"
    config = {"configurable": {"thread_id": thread_id}}

    # Create initial state
    initial_state = initial_campaign_state(brief)

    logger.info(f"🚀 Starting campaign: {brief.get('product_name', 'Unknown')}")
    logger.info(f"   Thread ID: {thread_id}")
    logger.info(f"   Platforms: {brief.get('platforms', [])}")

    # Run until interrupt
    result = app.invoke(initial_state, config)

    # Check if interrupted for human review
    graph_state = app.get_state(config)
    if graph_state.next and "human_review" in str(graph_state.next):
        if auto_approve:
            # Auto-approve mode (for testing)
            logger.info("🤖 Auto-approving (test mode)")
            result = app.invoke(
                Command(resume={"approved": True, "feedback": ""}),
                config,
            )
        else:
            # Return state for human review via dashboard/API
            logger.info("⏸️  Workflow paused — awaiting human review")
            return {
                "status": "awaiting_review",
                "thread_id": thread_id,
                "state": result,
                "interrupts": [str(i) for i in graph_state.interrupts],
            }

    return result
