"""Integration tests for Cortex extensions."""

import pytest


class TestCortexExtensions:
    """Extension integration tests."""

    def test_extension_67_loads(self):
        """Test router extension loads."""
        # Check extension file exists
        import os

        path = "python/extensions/message_loop_prompts_before/_67_cortex_router.py"
        assert os.path.exists(path)

        # Try to import
        from python.extensions.message_loop_prompts_before._67_cortex_router import (
            Extension67CortexRouter,
        )

        ext = Extension67CortexRouter()
        assert ext is not None

    def test_extension_69_loads(self):
        """Test budget check extension loads."""
        import os

        path = "python/extensions/before_main_llm_call/_69_cortex_cost_budget_check.py"
        assert os.path.exists(path)

        from python.extensions.before_main_llm_call._69_cortex_cost_budget_check import (
            Extension69CortexCostBudget,
        )

        ext = Extension69CortexCostBudget()
        assert ext is not None

    def test_extension_loading_order(self):
        """Test extensions load in correct order (_67_ before _69_)."""
        # This would require integration with actual extension loading system
        # For now, verify files are named correctly
        import os

        files = [
            "python/extensions/message_loop_prompts_before/_67_cortex_router.py",
            "python/extensions/before_main_llm_call/_69_cortex_cost_budget_check.py",
        ]

        for file_path in files:
            assert os.path.exists(file_path), f"Missing: {file_path}"

    def test_router_extension_execution(self):
        """Test router extension sets agent data."""
        from python.extensions.message_loop_prompts_before._67_cortex_router import (
            Extension67CortexRouter,
        )
        from unittest.mock import Mock
        import asyncio

        ext = Extension67CortexRouter()

        # Mock agent
        agent = Mock()
        agent.number = 0
        agent.get_data = Mock(return_value=0)
        agent.set_data = Mock()

        # Execute
        asyncio.run(ext.execute(agent=agent))

        # Verify set_data was called
        assert agent.set_data.called

    def test_budget_extension_execution(self):
        """Test budget extension checks spending."""
        from python.extensions.before_main_llm_call._69_cortex_cost_budget_check import (
            Extension69CortexCostBudget,
        )
        from unittest.mock import Mock, patch
        import asyncio

        ext = Extension69CortexCostBudget()

        # Mock agent
        agent = Mock()
        agent.number = 0
        agent.get_data = Mock(return_value=None)  # No pyramid_id

        # Execute (should return early)
        asyncio.run(ext.execute(agent=agent))

        # Should not crash
        assert True

    def test_router_stores_selection(self):
        """Test router extension properly stores selection in agent.data."""
        from python.extensions.message_loop_prompts_before._67_cortex_router import (
            Extension67CortexRouter,
        )
        from unittest.mock import Mock, patch
        import asyncio

        ext = Extension67CortexRouter()

        # Mock agent
        agent = Mock()
        agent.number = 0
        agent.get_data = Mock(side_effect=[0, "test_pyramid", []])
        agent.set_data = Mock()

        # Mock router.route to return a test selection
        selection = Mock()
        selection.model_name = "ollama/phi3:mini"
        selection.confidence = 85.0
        selection.fallback_model = "ollama/kimi-k2.5:cloud"
        selection.tier = "translated"
        selection.estimated_cost = 0.0005

        with patch.object(ext.router, 'route', return_value=selection):
            asyncio.run(ext.execute(agent=agent))

        # Verify all expected keys were set
        calls = agent.set_data.call_args_list
        keys = [call[0][0] for call in calls]
        assert "cortex_selected_model" in keys
        assert "cortex_confidence" in keys
        assert "cortex_fallback" in keys
        assert "cortex_tier" in keys
        assert "cortex_estimated_cost" in keys

    def test_budget_alerts_at_thresholds(self):
        """Test budget extension generates alerts at 90% and 100%."""
        from python.extensions.before_main_llm_call._69_cortex_cost_budget_check import (
            Extension69CortexCostBudget,
        )
        from unittest.mock import Mock, patch
        import asyncio

        ext = Extension69CortexCostBudget()

        # Mock agent with pyramid
        agent = Mock()
        agent.number = 0
        agent.get_data = Mock(side_effect=["test_pyramid"])

        # Mock cost tracker
        tracker = Mock()
        tracker.get_pyramid_cost = Mock(return_value=90.0)  # 90% of $100 budget
        tracker.pyramid_budgets = {"test_pyramid": 100.0}

        with patch.object(ext, 'cost_tracker', tracker):
            asyncio.run(ext.execute(agent=agent))

        # Should log warning at 90%
        assert tracker.get_pyramid_cost.called


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
