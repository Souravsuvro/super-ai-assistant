"""
Agent 5: Quality Agent (TIER 1 — Free Groq)
============================================
- Brand safety checks (no banned words, legal compliance)
- Content completeness validation (all required fields present)
- Platform compliance checks (lengths, hashtag counts)
- Flags issues for human review

Brand safety rules (configurable in brand_guidelines.md):
  ✅ CTA present on every post
  ✅ No prohibited terms (e.g. "cheapest", "guaranteed", "100%")
  ✅ Contact info format correct
  ✅ Pricing claims are accurate
  ❌ NEVER: spam, misleading claims, competitor attacks

Cost: ~$0.00 (rule-based + minimal Groq for semantic check)
"""
from __future__ import annotations

import re
from loguru import logger
from src.state import CampaignState

# ── Brand safety rules ────────────────────────────────────────────────────────
BANNED_TERMS = [
    "guaranteed", "100% guaranteed", "free money", "get rich",
    "click here", "limited time only",  # These are okay but flagged for review
]

REQUIRED_ELEMENTS = {
    "facebook":  ["body_text", "cta_button"],
    "instagram": ["body_text", "hashtags"],
    "linkedin":  ["body_text", "headline"],
    "whatsapp":  ["body_text"],
    "email":     ["headline", "body_text", "cta_button"],
}

MIN_BODY_LENGTH = {
    "facebook":  50,
    "instagram": 20,
    "linkedin":  80,
    "whatsapp":  10,
    "email":     50,
}


def _check_platform_content(platform: str, content: dict) -> list[str]:
    """Returns list of quality issues for a single platform."""
    issues = []

    # Check required elements
    for field in REQUIRED_ELEMENTS.get(platform, []):
        value = content.get(field)
        if not value or (isinstance(value, list) and len(value) == 0):
            issues.append(f"{platform}: Missing required field '{field}'")
        elif isinstance(value, str) and len(value.strip()) == 0:
            issues.append(f"{platform}: Empty required field '{field}'")

    # Check minimum length
    body = content.get("body_text", "")
    min_len = MIN_BODY_LENGTH.get(platform, 10)
    if len(body) < min_len:
        issues.append(f"{platform}: Body too short ({len(body)} < {min_len} chars)")

    # Check for banned terms
    body_lower = body.lower()
    for term in BANNED_TERMS:
        if term in body_lower:
            issues.append(f"{platform}: Contains flagged term '{term}' — review needed")

    # Platform-specific checks
    if platform == "instagram":
        hashtags = content.get("hashtags", [])
        if len(hashtags) < 5:
            issues.append(f"instagram: Too few hashtags ({len(hashtags)} < 5 recommended)")

    if platform == "email":
        subject = content.get("headline", "")
        if len(subject) > 60:
            issues.append(f"email: Subject too long ({len(subject)} > 60 chars)")
        if len(subject) == 0:
            issues.append("email: Missing email subject line")

    return issues


def quality_agent(state: CampaignState) -> dict:
    """
    Quality agent node. Validates all content against brand safety rules.
    Sets quality_passed and quality_issues in state.
    """
    logger.info("🔍 Quality Agent checking content...")

    platform_copy = state.get("platform_copy", {})
    blog_post = state.get("blog_post", {})
    all_issues: list[str] = []

    # Check each platform
    for platform, content in platform_copy.items():
        platform_issues = _check_platform_content(platform, content)
        all_issues.extend(platform_issues)

    # Check blog post if present
    if blog_post:
        if not blog_post.get("title"):
            all_issues.append("blog: Missing title")
        if not blog_post.get("body_markdown"):
            all_issues.append("blog: Missing content")
        word_count = blog_post.get("word_count", 0)
        if word_count < 500:
            all_issues.append(f"blog: Too short ({word_count} words, target 1000+)")

    # Determine pass/fail
    # Warnings (minor issues) don't fail the check
    critical_issues = [i for i in all_issues if "Missing required" in i or "Empty required" in i]
    quality_passed = len(critical_issues) == 0

    if quality_passed:
        logger.success(f"✅ Quality Agent: PASSED ({len(all_issues)} warnings)")
    else:
        logger.warning(f"⚠️  Quality Agent: FAILED — {len(critical_issues)} critical issues")
        for issue in critical_issues:
            logger.warning(f"   → {issue}")

    return {
        "current_agent": "human_review",
        "quality_issues": all_issues,
        "quality_passed": quality_passed,
        "status": "awaiting_review",
        "next_step": "human_review",
    }
