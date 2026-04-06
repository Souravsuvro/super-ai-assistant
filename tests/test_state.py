"""
Unit tests for CampaignState and CampaignBrief TypedDicts.
"""

import operator
import pytest

from src.state import CampaignBrief, CampaignState


class TestCampaignBrief:
    def test_minimal_brief(self):
        brief: CampaignBrief = {
            "product_name": "Friends Cars",
            "target_audience": "Business travellers",
            "platforms": ["facebook", "instagram"],
            "tone": "professional",
            "key_message": "Reliable airport transfers",
        }
        assert brief["product_name"] == "Friends Cars"
        assert "facebook" in brief["platforms"]

    def test_all_platforms_supported(self):
        supported = ["facebook", "instagram", "linkedin", "whatsapp", "email"]
        brief: CampaignBrief = {
            "product_name": "Test",
            "target_audience": "Everyone",
            "platforms": supported,
            "tone": "casual",
            "key_message": "Test message",
        }
        assert len(brief["platforms"]) == 5


class TestCampaignStateAggregation:
    """
    CampaignState uses Annotated[list, operator.add] for errors and messages.
    Test that list aggregation works correctly via operator.add.
    """

    def test_errors_aggregate(self):
        errors_a = ["Error from agent A"]
        errors_b = ["Error from agent B"]
        combined = operator.add(errors_a, errors_b)
        assert len(combined) == 2
        assert "Error from agent A" in combined
        assert "Error from agent B" in combined

    def test_messages_aggregate(self):
        msgs_a = [{"role": "system", "content": "start"}]
        msgs_b = [{"role": "user", "content": "brief"}]
        combined = operator.add(msgs_a, msgs_b)
        assert len(combined) == 2

    def test_empty_aggregation(self):
        assert operator.add([], []) == []
        assert operator.add(["x"], []) == ["x"]
        assert operator.add([], ["y"]) == ["y"]
