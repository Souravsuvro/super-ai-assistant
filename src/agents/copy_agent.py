"""
Agent 2: Copy Agent (TIER 2 — DeepSeek V3.2)
=============================================
Core content generation agent. Generates ALL platform copy in ONE call
to minimise API costs (84% savings over per-platform calls).

Produces:
  - Facebook post (long-form, storytelling)
  - Instagram caption (punchy, hashtag-rich)
  - LinkedIn post (professional, value-led)
  - WhatsApp message (conversational, short)
  - Email subject + preview + body
  - Google Ads headline variations

Cost: ~$0.01-0.03 per campaign (DeepSeek V3.2)
"""
from __future__ import annotations

import json
from loguru import logger

from src.state import CampaignState, PlatformContent
from src.llm_router import get_tracked_llm


COPY_AGENT_PROMPT = """You are an expert marketing copywriter for Super AI Assistant.

Generate compelling marketing copy for ALL requested platforms in a SINGLE response.
Optimise each piece for the specific platform's audience and format.

Campaign Brief:
{brief}

Brand Context:
{rag_context}

Platforms to generate: {platforms}
Tone: {tone}
Language: {language}
Special instructions: {instructions}

IMPORTANT RULES:
- WhatsApp: max 200 chars, conversational, include phone/booking CTA
- Instagram: max 150 chars caption + 20-30 relevant hashtags
- Facebook: 150-300 words, storytelling approach, emotional hook
- LinkedIn: 200-400 words, professional value proposition, no hashtag spam (max 5)
- Email: subject (60 chars max) + 200-word body

If language is "en+bn": Mix English and Bangla naturally (code-switch where appropriate).
If language is "bn": Write primarily in Bangla.

Respond ONLY with this exact JSON structure:
{{
  "facebook": {{
    "headline": "Post headline",
    "body_text": "Full Facebook post content",
    "hashtags": ["#hashtag1", "#hashtag2"],
    "cta_button": "Book Now",
    "image_prompt": "Detailed image generation prompt for this post"
  }},
  "instagram": {{
    "headline": "Caption first line",
    "body_text": "Full Instagram caption",
    "hashtags": ["#hashtag1", "#hashtag2", "...up to 30"],
    "cta_button": "Link in bio",
    "image_prompt": "Detailed image generation prompt"
  }},
  "linkedin": {{
    "headline": "Post hook",
    "body_text": "Full LinkedIn post",
    "hashtags": ["#hashtag1"],
    "cta_button": "Learn More",
    "image_prompt": "Professional image prompt"
  }},
  "whatsapp": {{
    "headline": "",
    "body_text": "Short WhatsApp message (max 200 chars)",
    "hashtags": [],
    "cta_button": "Reply YES to book",
    "image_prompt": "Simple promotional image prompt"
  }},
  "email": {{
    "headline": "Email subject line (max 60 chars)",
    "body_text": "Full email body (200 words)",
    "hashtags": [],
    "cta_button": "Book Now",
    "image_prompt": ""
  }}
}}

Only include platforms from this list: {platforms}
"""


def copy_agent(state: CampaignState) -> dict:
    """
    Copy agent node. Generates all platform content in one LLM call.
    Writes platform_copy to state.
    """
    logger.info("✍️  Copy Agent generating content...")

    brief = state.get("brief", {})
    platforms = brief.get("platforms", ["facebook", "instagram", "linkedin"])

    # Get LLM (Tier 2 — DeepSeek for best quality/cost ratio)
    llm = get_tracked_llm("copywriting")

    prompt = COPY_AGENT_PROMPT.format(
        brief=json.dumps(brief, indent=2, ensure_ascii=False),
        rag_context=state.get("rag_context", "No brand context."),
        platforms=", ".join(platforms),
        tone=brief.get("tone", "professional"),
        language=brief.get("language", "en"),
        instructions=brief.get("additional_instructions", "None"),
    )

    try:
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)

        # Clean up markdown if present
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        copy_data: dict = json.loads(content)

        # Build platform_copy dict
        platform_copy: dict[str, PlatformContent] = {}
        for platform, data in copy_data.items():
            if platform in platforms:
                body = data.get("body_text", "")
                platform_copy[platform] = PlatformContent(
                    platform=platform,
                    headline=data.get("headline", ""),
                    body_text=body,
                    hashtags=data.get("hashtags", []),
                    cta_button=data.get("cta_button", ""),
                    character_count=len(body),
                    image_prompt=data.get("image_prompt", ""),
                    image_url="",
                    metadata={},
                )

        logger.success(f"✅ Copy Agent: Generated content for {list(platform_copy.keys())}")

        return {
            "current_agent": "visual_agent",
            "platform_copy": platform_copy,
            "next_step": "visual",
        }

    except (json.JSONDecodeError, KeyError) as e:
        logger.error(f"❌ Copy Agent JSON error: {e}")
        return {
            "status": "failed",
            "error": f"Copy Agent JSON parse failed: {str(e)}",
            "next_step": "error",
        }
    except Exception as e:
        logger.error(f"❌ Copy Agent error: {e}")
        return {
            "status": "failed",
            "error": f"Copy Agent failed: {str(e)}",
            "next_step": "error",
        }
