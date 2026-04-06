"""
Agent 6: Blog Agent (TIER 2 — DeepSeek V3.2)
=============================================
- Generates SEO-optimised long-form blog post
- Produces meta description, focus keyword, schema markup
- Writes 1000-1500 word article in Markdown
- Estimates Yoast-style SEO score

Cost: ~$0.01-0.02 per blog post (DeepSeek V3.2)
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from loguru import logger

from src.state import CampaignState, BlogPost
from src.llm_router import get_tracked_llm


BLOG_AGENT_PROMPT = """You are an expert SEO content writer for Super AI Assistant.

Write a comprehensive, SEO-optimised blog post based on this campaign:

Product/Service: {product_name}
Description: {product_description}
Target Audience: {audience}
Key Benefits: {benefits}
Language: {language}
Brand Context: {brand_context}

Requirements:
- Title: Compelling, includes main keyword, max 60 chars
- Length: 1000-1500 words
- Structure: Introduction, 3-4 H2 sections with H3 subsections, Conclusion + CTA
- SEO: Natural keyword placement (not stuffed), internal linking opportunities
- Tone: {tone}
- Include FAQ section at the end (3 questions)
- End with clear Call-to-Action

Respond with this JSON:
{{
  "title": "SEO-optimised post title",
  "meta_description": "155 char meta description with keyword",
  "focus_keyword": "primary SEO keyword",
  "body_markdown": "Full blog post in Markdown format...",
  "word_count": 1200,
  "seo_score": 85,
  "internal_links": ["suggested internal link anchor texts"],
  "schema_markup": "{{\"@type\": \"Article\", \"headline\": \"...\"}}"
}}
"""


def _estimate_seo_score(post: dict) -> int:
    """Simple SEO score estimation based on key factors."""
    score = 0
    body = post.get("body_markdown", "")
    title = post.get("title", "")
    keyword = post.get("focus_keyword", "").lower()
    meta = post.get("meta_description", "")

    # Title checks (20 points)
    if keyword in title.lower(): score += 10
    if 30 <= len(title) <= 60: score += 10

    # Meta description checks (15 points)
    if keyword in meta.lower(): score += 8
    if 120 <= len(meta) <= 160: score += 7

    # Content checks (65 points)
    word_count = len(body.split())
    if word_count >= 1000: score += 20
    if word_count >= 1500: score += 10

    # Keyword in first paragraph
    paragraphs = body.split("\n\n")
    if paragraphs and keyword in paragraphs[0].lower(): score += 10

    # Heading structure
    h2_count = len(re.findall(r'^## ', body, re.MULTILINE))
    if h2_count >= 3: score += 15

    # Images mentioned
    if "![" in body or "image" in body.lower(): score += 5

    # Internal links
    if post.get("internal_links"): score += 5

    return min(score, 100)


def blog_agent(state: CampaignState) -> dict:
    """
    Blog agent node. Generates SEO blog post if requested.
    Skipped if should_generate_blog is False.
    """
    if not state.get("should_generate_blog", True):
        logger.info("📝 Blog Agent: Skipped (not requested)")
        return {"current_agent": "quality_agent", "next_step": "quality"}

    logger.info("📝 Blog Agent generating SEO content...")

    brief = state.get("brief", {})
    llm = get_tracked_llm("blog_writing")

    prompt = BLOG_AGENT_PROMPT.format(
        product_name=brief.get("product_name", "Our Service"),
        product_description=brief.get("product_description", ""),
        audience=brief.get("target_audience", "General audience"),
        benefits=", ".join(brief.get("key_benefits", [])),
        language=brief.get("language", "en"),
        brand_context=state.get("rag_context", "Professional and trustworthy brand."),
        tone=brief.get("tone", "professional"),
    )

    try:
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)

        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        post_data = json.loads(content)

        # Calculate word count
        word_count = len(post_data.get("body_markdown", "").split())
        post_data["word_count"] = word_count

        # Estimate SEO score
        post_data["seo_score"] = _estimate_seo_score(post_data)

        blog_post = BlogPost(
            title=post_data.get("title", ""),
            meta_description=post_data.get("meta_description", ""),
            focus_keyword=post_data.get("focus_keyword", ""),
            body_markdown=post_data.get("body_markdown", ""),
            word_count=word_count,
            seo_score=post_data.get("seo_score", 0),
            internal_links=post_data.get("internal_links", []),
            schema_markup=post_data.get("schema_markup", ""),
        )

        logger.success(
            f"✅ Blog Agent: '{blog_post.get('title', 'No title')}' "
            f"({word_count} words, SEO score: {blog_post.get('seo_score')})"
        )

        return {
            "current_agent": "quality_agent",
            "blog_post": blog_post,
            "next_step": "quality",
        }

    except (json.JSONDecodeError, KeyError) as e:
        logger.error(f"❌ Blog Agent JSON error: {e}")
        return {
            "current_agent": "quality_agent",
            "blog_post": {},
            "next_step": "quality",
        }
    except Exception as e:
        logger.error(f"❌ Blog Agent error: {e}")
        return {
            "current_agent": "quality_agent",
            "blog_post": {},
            "next_step": "quality",
        }
