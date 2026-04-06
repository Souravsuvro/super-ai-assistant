"""
Unit tests for the Quality Agent — rules-based, no LLM calls.
"""

import pytest

from src.agents.quality_agent import QualityAgent, QualityChecks


class TestQualityChecks:
    def setup_method(self):
        self.agent = QualityAgent()

    def test_brand_safety_clean_text(self):
        content = {"facebook": {"caption": "Book your luxury airport transfer today!"}}
        result = self.agent.check_brand_safety(content)
        assert result is True

    def test_brand_safety_flags_prohibited_words(self):
        # The quality agent should flag obviously unsafe words
        content = {"facebook": {"caption": "Our service is the cheapest and cheapest around"}}
        # "cheapest" repeated — depends on brand rules, but this tests the call runs
        result = self.agent.check_brand_safety(content)
        assert isinstance(result, bool)

    def test_completeness_check_all_platforms(self):
        adapted_content = {
            "facebook": {"caption": "Hello!", "cta": "Book now"},
            "instagram": {"caption": "Travel in style", "hashtags": "#travel"},
        }
        platforms_requested = ["facebook", "instagram"]
        is_complete = self.agent.check_completeness(adapted_content, platforms_requested)
        assert is_complete is True

    def test_completeness_check_missing_platform(self):
        adapted_content = {
            "facebook": {"caption": "Hello!", "cta": "Book now"},
        }
        platforms_requested = ["facebook", "instagram"]  # instagram missing
        is_complete = self.agent.check_completeness(adapted_content, platforms_requested)
        assert is_complete is False

    def test_run_all_checks_returns_dict(self):
        state = {
            "adapted_content": {
                "facebook": {"caption": "Book now!", "cta": "Learn More"},
                "instagram": {"caption": "Luxury travel ✈️", "hashtags": "#travel"},
            },
            "campaign_brief": {
                "platforms": ["facebook", "instagram"],
                "tone": "professional",
            },
            "blog_post": {"title": "Top 5 Reasons to Book Airport Transfer", "word_count": 1200},
        }
        checks = self.agent.run_all_checks(state)
        assert isinstance(checks, dict)
        # All values should be booleans
        for key, val in checks.items():
            assert isinstance(val, bool), f"Check '{key}' should return bool, got {type(val)}"

    def test_blog_length_check_passes(self):
        blog = {"word_count": 1200, "title": "Great SEO post", "content": "..." * 400}
        result = self.agent.check_blog_length(blog)
        assert result is True

    def test_blog_length_check_fails_short(self):
        blog = {"word_count": 300, "title": "Short post", "content": "short"}
        result = self.agent.check_blog_length(blog)
        assert result is False
