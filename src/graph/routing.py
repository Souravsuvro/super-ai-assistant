"""
Super AI Assistant — LangGraph Routing Logic
=============================================
Conditional edge functions that control agent execution flow.
"""
from __future__ import annotations
from typing import Literal
from src.state import CampaignState


def route_after_orchestrator(state: CampaignState) -> Literal["copy_agent", "error_handler"]:
    """Route after orchestrator: copy generation or error."""
    if state.get("status") == "failed" or state.get("next_step") == "error":
        return "error_handler"
    return "copy_agent"


def route_after_copy(state: CampaignState) -> Literal["visual_agent", "error_handler"]:
    """Route after copy generation."""
    if state.get("status") == "failed":
        return "error_handler"
    return "visual_agent"


def route_after_adapter(state: CampaignState) -> Literal["blog_agent", "quality_agent"]:
    """After adapter: go to blog agent if requested, else quality."""
    if state.get("should_generate_blog", False):
        return "blog_agent"
    return "quality_agent"


def route_after_quality(
    state: CampaignState,
) -> Literal["human_review", "error_handler"]:
    """After quality check: always go to human review (even with warnings)."""
    if state.get("status") == "failed":
        return "error_handler"
    return "human_review"


def route_after_human_review(
    state: CampaignState,
) -> Literal["save_campaign", "copy_agent"]:
    """
    After human review:
    - Approved → save campaign
    - Rejected → regenerate from copy agent
    """
    if state.get("human_approved", False):
        return "save_campaign"
    return "copy_agent"  # Retry with feedback
