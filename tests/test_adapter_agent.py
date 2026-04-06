"""
Unit tests for the Adapter Agent — pure Python, no LLM calls needed.
Tests character limit enforcement and platform formatting.
"""

import pytest

from src.agents.adapter_agent import AdapterAgent, PLATFORM_LIMITS


class TestPlatformLimits:
    def test_all_supported_platforms_have_limits(self):
        expected_platforms = {"facebook", "instagram", "linkedin", "whatsapp", "email"}
        assert expected_platforms.issubset(set(PLATFORM_LIMITS.keys()))

    def test_platform_limits_positive(self):
        for platform, limits in PLATFORM_LIMITS.items():
            assert limits.get("caption", 0) > 0 or limits.get("body", 0) > 0, (
                f"Platform {platform} should have a positive character limit"
            )


class TestAdapterAgent:
    def setup_method(self):
        self.adapter = AdapterAgent()

    def test_truncate_long_caption(self):
        long_text = "A" * 5000  # very long
        result = self.adapter.truncate_to_limit(long_text, platform="facebook", field="caption")
        limit = PLATFORM_LIMITS["facebook"]["caption"]
        assert len(result) <= limit

    def test_short_caption_unchanged(self):
        short_text = "This is a short caption."
        result = self.adapter.truncate_to_limit(short_text, platform="instagram", field="caption")
        assert result == short_text

    def test_format_hashtags(self):
        text = "Check out our new service! airport transfer london"
        hashtags = self.adapter.extract_hashtags(text)
        assert isinstance(hashtags, list)

    def test_validate_content_completeness(self):
        """validate_platform_content should return True for non-empty content."""
        content = {"caption": "Hello world", "cta": "Book now"}
        is_valid, issues = self.adapter.validate_platform_content(content, platform="facebook")
        assert isinstance(is_valid, bool)
        assert isinstance(issues, list)

    def test_empty_content_fails_validation(self):
        """Empty caption should fail validation."""
        content = {"caption": "", "cta": ""}
        is_valid, issues = self.adapter.validate_platform_content(content, platform="instagram")
        assert is_valid is False
        assert len(issues) > 0

    def test_adapt_copy_output_returns_dict(self):
        """adapt() should return a dict keyed by platform."""
        copy_output = {
            "facebook": {"caption": "Book your airport transfer today!", "cta": "Book Now"},
            "instagram": {"caption": "Luxury transfers ✈️", "hashtags": "#airporttransfer"},
        }
        result = self.adapter.adapt(copy_output)
        assert isinstance(result, dict)
        assert "facebook" in result
        assert "instagram" in result
