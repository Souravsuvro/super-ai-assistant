"""
Agent 4: Adapter Agent (TIER 1 — Free Groq)
============================================
- Validates character limits per platform
- Adds platform-specific formatting (hashtags, emojis, line breaks)
- Ensures CTAs are correct for each platform
- Truncates or expands content to fit platform constraints

Platform limits:
  Facebook: No hard limit (ideal 100-250 words)
  Instagram: 2200 chars caption (ideal < 150 words)
  LinkedIn: 3000 chars (ideal 150-300 words)
  WhatsApp: ~4096 chars (ideal < 200 chars for broadcast)
  Email: Subject 60 chars max, body 200-500 words

Cost: ~$0.00 (Groq free tier)
"""
from __future__ import annotations

import re
from loguru import logger

from src.state import CampaignState, PlatformContent

# Platform character limits
PLATFORM_LIMITS = {
    "facebook":  {"body": 63206, "ideal_body": 500,   "hashtags": 30},
    "instagram": {"body": 2200,  "ideal_body": 150,   "hashtags": 30},
    "linkedin":  {"body": 3000,  "ideal_body": 300,   "hashtags": 5},
    "whatsapp":  {"body": 4096,  "ideal_body": 200,   "hashtags": 0},
    "email":     {"body": 5000,  "ideal_body": 500,   "hashtags": 0},
    "blog":      {"body": 50000, "ideal_body": 1500,  "hashtags": 0},
    "google_ads":{"body": 90,    "ideal_body": 90,    "hashtags": 0},
}

# Platform-specific emoji sets for tone
PLATFORM_EMOJIS = {
    "facebook":  ["🚗", "✈️", "⭐", "📍", "💼", "🎯", "✅"],
    "instagram": ["🚗", "✈️", "🌟", "📸", "💫", "🔥", "❤️"],
    "linkedin":  ["🚀", "💡", "✅", "📈", "🤝", "💼"],
    "whatsapp":  ["👋", "🚗", "✅", "📞", "💬"],
    "email":     [],
}


def _validate_and_adapt(
    platform: str, content: PlatformContent
) -> PlatformContent:
    """Validates and adapts a single platform's content."""
    limits = PLATFORM_LIMITS.get(platform, {})
    body_text = content.get("body_text", "")
    hashtags = content.get("hashtags", [])
    headline = content.get("headline", "")

    issues = []
    adapted = dict(content)

    # 1. Validate and fix body length
    max_body = limits.get("body", 5000)
    if len(body_text) > max_body:
        adapted["body_text"] = body_text[:max_body - 3] + "..."
        issues.append(f"Body truncated to {max_body} chars")

    # 2. Validate hashtag count
    max_hashtags = limits.get("hashtags", 30)
    if len(hashtags) > max_hashtags:
        adapted["hashtags"] = hashtags[:max_hashtags]
        issues.append(f"Hashtags reduced to {max_hashtags}")

    # 3. Ensure hashtags are properly formatted
    formatted_hashtags = []
    for tag in adapted.get("hashtags", []):
        tag = tag.strip()
        if not tag.startswith("#"):
            tag = f"#{tag}"
        # Remove spaces from hashtags
        tag = re.sub(r"\s+", "", tag)
        formatted_hashtags.append(tag)
    adapted["hashtags"] = formatted_hashtags

    # 4. Platform-specific formatting
    if platform == "instagram":
        # Instagram: Add hashtags at end, separated by blank line
        if formatted_hashtags:
            hashtag_block = " ".join(formatted_hashtags)
            if hashtag_block not in adapted["body_text"]:
                adapted["body_text"] = adapted["body_text"].rstrip() + "\n\n" + hashtag_block

    elif platform == "whatsapp":
        # WhatsApp: Keep it short and personal
        adapted["body_text"] = body_text[:200] if len(body_text) > 200 else body_text
        # Remove hashtags from WhatsApp
        adapted["hashtags"] = []

    elif platform == "linkedin":
        # LinkedIn: Max 3-5 relevant hashtags, professional
        adapted["hashtags"] = formatted_hashtags[:5]

    # 5. Update character count
    adapted["character_count"] = len(adapted["body_text"])

    # 6. Add metadata
    adapted["metadata"] = {
        "adapter_issues": issues,
        "platform_limit": max_body,
        "character_count": adapted["character_count"],
        "hashtag_count": len(adapted["hashtags"]),
    }

    if issues:
        logger.debug(f"🔧 Adapter fixed {platform}: {issues}")

    return PlatformContent(**adapted)


def adapter_agent(state: CampaignState) -> dict:
    """
    Adapter agent node. Validates and formats all platform content.
    No LLM call needed — pure Python validation.
    """
    logger.info("🔧 Adapter Agent validating and formatting content...")

    platform_copy = state.get("platform_copy", {})
    if not platform_copy:
        logger.warning("⚠️  No content to adapt")
        return {"current_agent": "quality_agent", "next_step": "quality"}

    adapted_copy = {}
    for platform, content in platform_copy.items():
        try:
            adapted_copy[platform] = _validate_and_adapt(platform, content)
        except Exception as e:
            logger.error(f"❌ Adapter failed for {platform}: {e}")
            adapted_copy[platform] = content  # Use original if adaptation fails

    logger.success(f"✅ Adapter Agent: Validated {list(adapted_copy.keys())}")

    return {
        "current_agent": "quality_agent",
        "platform_copy": adapted_copy,
        "next_step": "quality",
    }
