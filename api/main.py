"""
Super AI Assistant — FastAPI Backend
=====================================
REST API for the Marketing Campaign Engine.
Supports both synchronous and streamed responses.

Endpoints:
  POST /api/v1/campaigns          — Start a new campaign
  GET  /api/v1/campaigns          — List all campaigns
  GET  /api/v1/campaigns/{id}     — Get campaign status
  POST /api/v1/campaigns/{id}/review — Submit human review (approve/reject)
  GET  /api/v1/campaigns/{id}/cost   — Get cost report
  GET  /api/v1/health             — Health check
"""
from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from loguru import logger

from src.config import settings
from src.state import CampaignBrief

# ── App setup ─────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Super AI Assistant API",
    description="Phase 1: Marketing Campaign Engine — Powered by LangGraph + Tiered LLMs",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── In-memory campaign store (replace with Supabase in production) ────────────
_campaigns: dict[str, dict] = {}
_workflow_apps: dict[str, Any] = {}


# ── Request/Response Models ───────────────────────────────────────────────────
class CampaignRequest(BaseModel):
    product_name: str = Field(..., description="Name of product/service")
    product_description: str = Field(..., description="What is it?")
    target_audience: str = Field(..., description="Who is it for?")
    platforms: list[str] = Field(
        default=["facebook", "instagram", "linkedin"],
        description="Platforms to generate content for",
    )
    tone: str = Field(default="professional", description="Content tone")
    key_benefits: list[str] = Field(default=[], description="Key selling points")
    call_to_action: str = Field(default="Learn More", description="CTA text")
    special_offer: str = Field(default="", description="Any special offer")
    language: str = Field(default="en", description="en | bn | en+bn")
    generate_blog: bool = Field(default=True, description="Generate SEO blog post?")
    generate_ads: bool = Field(default=False, description="Generate Google Ads copy?")
    additional_instructions: str = Field(default="", description="Extra instructions")


class ReviewRequest(BaseModel):
    approved: bool
    feedback: str = ""


class CampaignResponse(BaseModel):
    campaign_id: str
    status: str
    message: str
    thread_id: Optional[str] = None
    created_at: Optional[str] = None


# ── Helper ────────────────────────────────────────────────────────────────────
def _get_campaign_or_404(campaign_id: str) -> dict:
    campaign = _campaigns.get(campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail=f"Campaign '{campaign_id}' not found")
    return campaign


# ── Endpoints ─────────────────────────────────────────────────────────────────
@app.get("/api/v1/health")
async def health_check():
    return {
        "status": "healthy",
        "version": "0.1.0",
        "phase": "Phase 1: Marketing Campaign Engine",
        "available_tiers": settings.get_available_tiers(),
        "timestamp": datetime.utcnow().isoformat(),
    }


@app.post("/api/v1/campaigns", response_model=CampaignResponse, status_code=202)
async def create_campaign(
    request: CampaignRequest,
    background_tasks: BackgroundTasks,
):
    """
    Start a new marketing campaign.
    Runs the 6-agent pipeline asynchronously.
    Returns campaign_id to poll for status.
    """
    campaign_id = f"camp_{uuid.uuid4().hex[:8]}"
    thread_id = f"thread_{uuid.uuid4().hex[:8]}"
    now = datetime.utcnow().isoformat()

    # Build brief
    brief = CampaignBrief(
        campaign_id=campaign_id,
        product_name=request.product_name,
        product_description=request.product_description,
        target_audience=request.target_audience,
        platforms=request.platforms,
        tone=request.tone,
        key_benefits=request.key_benefits,
        call_to_action=request.call_to_action,
        special_offer=request.special_offer,
        language=request.language,
        should_generate_blog=request.generate_blog,
        should_generate_ads=request.generate_ads,
        additional_instructions=request.additional_instructions,
    )

    # Store campaign record
    _campaigns[campaign_id] = {
        "campaign_id": campaign_id,
        "thread_id": thread_id,
        "status": "pending",
        "created_at": now,
        "brief": dict(brief),
        "result": None,
        "error": None,
    }

    # Run in background
    background_tasks.add_task(_run_campaign_bg, campaign_id, thread_id, brief)

    logger.info(f"📋 Campaign created: {campaign_id}")
    return CampaignResponse(
        campaign_id=campaign_id,
        status="pending",
        message="Campaign started. Poll /api/v1/campaigns/{id} for status.",
        thread_id=thread_id,
        created_at=now,
    )


async def _run_campaign_bg(campaign_id: str, thread_id: str, brief: CampaignBrief):
    """Background task to run campaign workflow."""
    try:
        from src.graph.workflow import create_campaign_workflow
        from src.state import initial_campaign_state
        from langgraph.types import Command

        _campaigns[campaign_id]["status"] = "generating"
        app_wf = create_campaign_workflow()
        _workflow_apps[campaign_id] = app_wf

        config = {"configurable": {"thread_id": thread_id}}
        initial_state = initial_campaign_state(brief)

        result = app_wf.invoke(initial_state, config)

        # Check if awaiting human review
        graph_state = app_wf.get_state(config)
        if graph_state.next:
            _campaigns[campaign_id]["status"] = "awaiting_review"
            _campaigns[campaign_id]["preview"] = _extract_preview(result)
        else:
            _campaigns[campaign_id]["status"] = result.get("status", "completed")
            _campaigns[campaign_id]["result"] = result

        logger.info(f"✅ Campaign {campaign_id} status: {_campaigns[campaign_id]['status']}")

    except Exception as e:
        logger.error(f"❌ Campaign {campaign_id} failed: {e}")
        _campaigns[campaign_id]["status"] = "failed"
        _campaigns[campaign_id]["error"] = str(e)


@app.get("/api/v1/campaigns")
async def list_campaigns():
    """List all campaigns with status."""
    return {
        "campaigns": [
            {
                "campaign_id": c["campaign_id"],
                "status": c["status"],
                "created_at": c["created_at"],
                "product": c["brief"].get("product_name", "Unknown"),
            }
            for c in _campaigns.values()
        ],
        "total": len(_campaigns),
    }


@app.get("/api/v1/campaigns/{campaign_id}")
async def get_campaign(campaign_id: str):
    """Get full campaign status and content."""
    campaign = _get_campaign_or_404(campaign_id)
    return campaign


@app.post("/api/v1/campaigns/{campaign_id}/review")
async def submit_review(
    campaign_id: str,
    review: ReviewRequest,
    background_tasks: BackgroundTasks,
):
    """
    Submit human review decision (approve or reject with feedback).
    Resumes the paused LangGraph workflow.
    """
    campaign = _get_campaign_or_404(campaign_id)

    if campaign["status"] != "awaiting_review":
        raise HTTPException(
            status_code=400,
            detail=f"Campaign is not awaiting review. Current status: {campaign['status']}",
        )

    # Resume the workflow
    background_tasks.add_task(
        _resume_campaign_bg,
        campaign_id,
        campaign["thread_id"],
        review.approved,
        review.feedback,
    )

    action = "approved" if review.approved else "rejected"
    return {
        "campaign_id": campaign_id,
        "action": action,
        "message": f"Campaign {action}. {'Saving...' if review.approved else 'Regenerating...'}",
    }


async def _resume_campaign_bg(
    campaign_id: str, thread_id: str, approved: bool, feedback: str
):
    """Background task to resume workflow after human review."""
    try:
        from langgraph.types import Command

        app_wf = _workflow_apps.get(campaign_id)
        if not app_wf:
            logger.error(f"No workflow found for campaign {campaign_id}")
            return

        config = {"configurable": {"thread_id": thread_id}}
        result = app_wf.invoke(
            Command(resume={"approved": approved, "feedback": feedback}),
            config,
        )

        if approved:
            _campaigns[campaign_id]["status"] = "published"
            _campaigns[campaign_id]["result"] = result
        else:
            # Check if now back in review loop
            graph_state = app_wf.get_state(config)
            if graph_state.next:
                _campaigns[campaign_id]["status"] = "awaiting_review"
                _campaigns[campaign_id]["preview"] = _extract_preview(result)
            else:
                _campaigns[campaign_id]["status"] = result.get("status", "generating")

    except Exception as e:
        logger.error(f"❌ Resume failed for campaign {campaign_id}: {e}")
        _campaigns[campaign_id]["status"] = "failed"
        _campaigns[campaign_id]["error"] = str(e)


@app.get("/api/v1/campaigns/{campaign_id}/cost")
async def get_campaign_cost(campaign_id: str):
    """Get cost breakdown for a campaign."""
    campaign = _get_campaign_or_404(campaign_id)
    result = campaign.get("result", {})
    if not result:
        return {"message": "Campaign not yet completed", "cost_report": {}}
    return {
        "campaign_id": campaign_id,
        "cost_report": result.get("cost_report", {}),
        "total_cost_usd": result.get("total_cost_usd", 0.0),
    }


def _extract_preview(result: dict) -> dict:
    """Extract preview content for display."""
    preview = {}
    for platform, content in result.get("platform_copy", {}).items():
        preview[platform] = {
            "headline": content.get("headline", ""),
            "body_preview": content.get("body_text", "")[:300],
            "hashtags": content.get("hashtags", [])[:5],
        }
    blog = result.get("blog_post", {})
    if blog:
        preview["blog"] = {
            "title": blog.get("title", ""),
            "word_count": blog.get("word_count", 0),
            "seo_score": blog.get("seo_score", 0),
        }
    return preview


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_reload,
    )
