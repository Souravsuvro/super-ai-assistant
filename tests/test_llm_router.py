"""
Unit tests for the LLM Router (Tier 1-3 routing logic and cost tracking).
These tests mock all external LLM calls — no API keys required.
"""

import pytest
from unittest.mock import MagicMock, patch

from src.llm_router import CostTracker, LLMRouter, TaskType


class TestCostTracker:
    def test_initial_state(self):
        tracker = CostTracker()
        assert tracker.total_cost_usd == 0.0
        assert tracker.total_input_tokens == 0
        assert tracker.total_output_tokens == 0

    def test_record_usage(self):
        tracker = CostTracker()
        tracker.record_usage(
            model="groq/llama-3.3-70b",
            input_tokens=1000,
            output_tokens=500,
            cost_usd=0.001,
        )
        assert tracker.total_input_tokens == 1000
        assert tracker.total_output_tokens == 500
        assert pytest.approx(tracker.total_cost_usd, rel=1e-4) == 0.001

    def test_record_multiple_usages(self):
        tracker = CostTracker()
        tracker.record_usage("groq/llama-3.3-70b", 1000, 200, 0.0)
        tracker.record_usage("deepseek-chat", 2000, 800, 0.00042)
        assert tracker.total_input_tokens == 3000
        assert tracker.total_output_tokens == 1000
        assert pytest.approx(tracker.total_cost_usd, rel=1e-4) == 0.00042

    def test_summary(self):
        tracker = CostTracker()
        tracker.record_usage("groq/llama-3.3-70b", 500, 200, 0.0)
        summary = tracker.get_summary()
        assert "total_cost_usd" in summary
        assert "calls" in summary
        assert len(summary["calls"]) == 1

    def test_reset(self):
        tracker = CostTracker()
        tracker.record_usage("groq/llama-3.3-70b", 500, 200, 0.0)
        tracker.reset()
        assert tracker.total_cost_usd == 0.0
        assert tracker.total_input_tokens == 0


class TestLLMRouterTierMapping:
    """Test that task types route to the correct tier."""

    def test_tier1_tasks(self):
        """Orchestration and formatting tasks should route to Tier 1 (Groq)."""
        tier1_tasks = [
            TaskType.ROUTING,
            TaskType.FORMATTING,
            TaskType.CLASSIFICATION,
            TaskType.ORCHESTRATION,
        ]
        for task in tier1_tasks:
            tier = LLMRouter.get_tier_for_task(task)
            assert tier == 1, f"Expected Tier 1 for {task}, got Tier {tier}"

    def test_tier2_tasks(self):
        """Content generation tasks should route to Tier 2 (DeepSeek)."""
        tier2_tasks = [
            TaskType.CONTENT_GENERATION,
            TaskType.BLOG_WRITING,
            TaskType.COPY_WRITING,
        ]
        for task in tier2_tasks:
            tier = LLMRouter.get_tier_for_task(task)
            assert tier == 2, f"Expected Tier 2 for {task}, got Tier {tier}"

    def test_tier3_tasks(self):
        """Final polish tasks should route to Tier 3 (Claude)."""
        tier3_tasks = [
            TaskType.FINAL_POLISH,
            TaskType.CLIENT_COMMUNICATION,
        ]
        for task in tier3_tasks:
            tier = LLMRouter.get_tier_for_task(task)
            assert tier == 3, f"Expected Tier 3 for {task}, got Tier {tier}"


class TestLLMRouterModelSelection:
    """Test that the correct model names are returned per tier."""

    def test_tier1_model_name(self):
        model_name = LLMRouter.get_model_name(tier=1)
        assert "llama" in model_name.lower() or "groq" in model_name.lower()

    def test_tier2_model_name(self):
        model_name = LLMRouter.get_model_name(tier=2)
        assert "deepseek" in model_name.lower()

    def test_tier3_model_name(self):
        model_name = LLMRouter.get_model_name(tier=3)
        assert "claude" in model_name.lower() or "sonnet" in model_name.lower()

    def test_invalid_tier_raises(self):
        with pytest.raises(ValueError):
            LLMRouter.get_model_name(tier=99)
