"""
Agent 1: Orchestrator Agent (TIER 1 — Free)
============================================
- Parses and validates the campaign brief
- Retrieves brand context from ChromaDB (RAG)
- Classifies what content to generate (blog? ads?)
- Sets routing signals in state
Cost: ~$0.00 (Groq free tier)
"""
from __future__ import annotations

import json
from loguru import logger

from src.state import CampaignState
from src.llm_router import get_tracked_llm


ORCHESTRATOR_PROMPT = """You are the Orchestrator Agent for Super AI Assistant's Marketing Engine.

Your job is to:
1. Analyse the campaign brief
2. Decide which platforms need content (confirm the list)
3. Determine if a blog post should be generated
4. Determine if Google Ads copy should be generated
5. Return a JSON routing decision

Campaign Brief:
{brief}

Brand Context (from knowledge base):
{rag_context}

Respond ONLY with valid JSON in this exact format:
{{
  "brief_summary": "One sentence summary of the campaign",
  "platforms_confirmed": ["facebook", "instagram", "linkedin"],
  "should_generate_blog": true,
  "should_generate_ads": false,
  "campaign_tone": "professional",
  "key_focus": "Main message to emphasise in all content",
  "routing_notes": "Any special instructions for copy agent"
}}
"""


def orchestrator_agent(state: CampaignState) -> dict:
    """
    Orchestrator agent node. Validates brief and retrieves RAG context.
    Routes to copy agent with enriched state.
    """
    logger.info("🎯 Orchestrator Agent starting...")

    brief = state.get("brief", {})
    campaign_id = state.get("campaign_id", "unknown")

    # Get LLM (Tier 1 — free)
    llm = get_tracked_llm("orchestration")

    # Format prompt
    prompt = ORCHESTRATOR_PROMPT.format(
        brief=json.dumps(brief, indent=2, ensure_ascii=False),
        rag_context=state.get("rag_context", "No brand context available."),
    )

    try:
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)

        # Parse JSON response
        # Handle markdown code blocks if present
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        routing = json.loads(content)
        logger.success(f"✅ Orchestrator: {routing.get('brief_summary', 'Campaign ready')}")

        # Update brief with confirmed platforms
        updated_brief = {**brief}
        if "platforms_confirmed" in routing:
            updated_brief["platforms"] = routing["platforms_confirmed"]

        return {
            "current_agent": "copy_agent",
            "status": "generating",
            "brief": updated_brief,
            "should_generate_blog": routing.get("should_generate_blog", True),
            "should_generate_ads": routing.get("should_generate_ads", False),
            "next_step": "copy",
        }

    except (json.JSONDecodeError, KeyError) as e:
        logger.warning(f"⚠️  Orchestrator JSON parse error: {e}. Proceeding with original brief.")
        return {
            "current_agent": "copy_agent",
            "status": "generating",
            "should_generate_blog": brief.get("platforms") is not None,
            "should_generate_ads": False,
            "next_step": "copy",
        }
    except Exception as e:
        logger.error(f"❌ Orchestrator error: {e}")
        return {
            "status": "failed",
            "error": f"Orchestrator failed: {str(e)}",
            "next_step": "error",
        }
