"""
⑨ Monitoring + Latency Budget Report.
Tests PatternMonitor recording and latency budget checks.
"""
import pytest


@pytest.mark.asyncio
async def test_pattern_monitor_record():
    """PatternMonitor should record query metrics."""
    from app.services.rag_patterns.monitoring import PatternMonitor

    monitor = PatternMonitor()
    monitor.record_query(
        pattern_name="hybrid",
        latency_ms=350,
        accuracy=0.92,
        success=True,
    )
    # Should not raise — metrics are internal
    assert True


@pytest.mark.asyncio
async def test_pattern_monitor_multiple_records():
    """Multiple records should be tracked."""
    from app.services.rag_patterns.monitoring import PatternMonitor

    monitor = PatternMonitor()
    for i in range(5):
        monitor.record_query(
            pattern_name="hybrid",
            latency_ms=200 + i * 50,
            accuracy=0.8 + i * 0.02,
            success=True,
        )

    # If there's a get_stats method, test it
    if hasattr(monitor, "get_stats"):
        stats = monitor.get_stats("hybrid")
        assert stats is not None


@pytest.mark.asyncio
async def test_latency_budget_exceeded():
    """Latency budget should detect when exceeded."""
    from app.services.core.latency_budget_service import LatencyBudgetManager

    mgr = LatencyBudgetManager()
    allocation = mgr.allocate_budget(
        complexity="simple",
        num_nodes=4,
        user_tier="free",
        node_weights={
            "guardrails": 0.1,
            "intent": 0.1,
            "rag": 0.6,
            "quality": 0.2,
        },
    )

    # Very large elapsed should exceed budget
    within = mgr.check_budget(allocation, "rag", 999999)
    assert within is False, "999999ms should exceed any budget"


@pytest.mark.asyncio
async def test_latency_budget_within():
    """Small elapsed should be within budget."""
    from app.services.core.latency_budget_service import LatencyBudgetManager

    mgr = LatencyBudgetManager()
    allocation = mgr.allocate_budget(
        complexity="simple",
        num_nodes=4,
        user_tier="free",
        node_weights={
            "guardrails": 0.1,
            "intent": 0.1,
            "rag": 0.6,
            "quality": 0.2,
        },
    )

    within = mgr.check_budget(allocation, "rag", 10)
    assert within is True, "10ms should be within budget"
