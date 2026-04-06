"""
Agent 3: Visual Agent (TIER 1 — Free Groq)
===========================================
- Generates refined image prompts for each platform
- Optionally calls Ideogram API for actual image generation
- Falls back to prompt-only mode if no image API key

Cost: ~$0.00 (Groq prompt refinement) + $0.02-0.05/image (Ideogram optional)
"""
from __future__ import annotations

import json
import os
from loguru import logger

from src.state import CampaignState
from src.llm_router import get_tracked_llm
from src.config import settings


VISUAL_PROMPT_TEMPLATE = """You are a professional visual art director for marketing campaigns.

Refine and improve these image prompts for {platform} social media marketing.

Original prompts:
{original_prompts}

Brand context: {brand_context}
Campaign tone: {tone}

For each platform, create a detailed, photorealistic image generation prompt that:
- Matches the brand aesthetic
- Works perfectly for {platform} dimensions and style
- Includes: subject, setting, lighting, style, mood, colours
- Is 50-100 words specific and vivid

Respond with JSON:
{{
  "facebook": "refined prompt...",
  "instagram": "refined prompt...",
  "linkedin": "refined prompt..."
}}

Only include platforms that had original prompts.
"""


def _generate_image_with_ideogram(prompt: str, platform: str) -> str:
    """
    Calls Ideogram API to generate an image. Returns URL or empty string.
    Requires IDEOGRAM_API_KEY in .env
    """
    if not settings.ideogram_api_key:
        return ""

    try:
        import httpx

        aspect_ratios = {
            "facebook": "ASPECT_16_9",
            "instagram": "ASPECT_1_1",
            "linkedin": "ASPECT_16_9",
            "whatsapp": "ASPECT_1_1",
            "email": "ASPECT_16_9",
        }

        response = httpx.post(
            "https://api.ideogram.ai/generate",
            headers={
                "Api-Key": settings.ideogram_api_key,
                "Content-Type": "application/json",
            },
            json={
                "image_request": {
                    "prompt": prompt,
                    "aspect_ratio": aspect_ratios.get(platform, "ASPECT_1_1"),
                    "model": "V_2",
                    "magic_prompt_option": "AUTO",
                }
            },
            timeout=60.0,
        )

        if response.status_code == 200:
            data = response.json()
            images = data.get("data", [])
            if images:
                url = images[0].get("url", "")
                logger.success(f"🖼️  Generated image for {platform}: {url[:50]}...")
                return url

    except Exception as e:
        logger.warning(f"⚠️  Ideogram API error for {platform}: {e}")

    return ""


def visual_agent(state: CampaignState) -> dict:
    """
    Visual agent node. Refines image prompts and optionally generates images.
    """
    logger.info("🎨 Visual Agent processing images...")

    brief = state.get("brief", {})
    platform_copy = state.get("platform_copy", {})

    if not platform_copy:
        logger.warning("⚠️  No platform copy found — skipping visual agent")
        return {"current_agent": "adapter_agent", "next_step": "adapter"}

    # Collect original image prompts
    original_prompts = {
        platform: data.get("image_prompt", "")
        for platform, data in platform_copy.items()
        if data.get("image_prompt")
    }

    if not original_prompts:
        return {"current_agent": "adapter_agent", "next_step": "adapter"}

    # Refine prompts with Tier 1 LLM (free)
    llm = get_tracked_llm("image_prompt")

    prompt = VISUAL_PROMPT_TEMPLATE.format(
        platform=", ".join(original_prompts.keys()),
        original_prompts=json.dumps(original_prompts, indent=2),
        brand_context=state.get("rag_context", "Professional, modern, clean aesthetic"),
        tone=brief.get("tone", "professional"),
    )

    refined_prompts: dict[str, str] = {}
    try:
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)

        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        refined_prompts = json.loads(content)
    except Exception as e:
        logger.warning(f"⚠️  Visual prompt refinement failed: {e}. Using originals.")
        refined_prompts = original_prompts

    # Update platform_copy with refined prompts + optionally generate images
    updated_platform_copy = dict(platform_copy)
    for platform, refined_prompt in refined_prompts.items():
        if platform in updated_platform_copy:
            updated_platform_copy[platform] = {
                **updated_platform_copy[platform],
                "image_prompt": refined_prompt,
            }
            # Generate actual image if Ideogram key is available
            if settings.ideogram_api_key:
                image_url = _generate_image_with_ideogram(refined_prompt, platform)
                if image_url:
                    updated_platform_copy[platform] = {
                        **updated_platform_copy[platform],
                        "image_url": image_url,
                    }

    logger.success(f"✅ Visual Agent: Processed prompts for {list(refined_prompts.keys())}")

    return {
        "current_agent": "adapter_agent",
        "platform_copy": updated_platform_copy,
        "next_step": "adapter",
    }
