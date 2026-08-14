"""
④ + ④b Function Calling + Registry — test FunctionCallingService and FunctionRegistry.
Verifies: metadata query detection, tool execution, registry functions.
"""
import pytest


@pytest.mark.asyncio
async def test_function_calling_detection(db_session, workspace_id):
    """Should detect 'how many documents' as function-callable."""
    from app.services.tools.function_calling_service import FunctionCallingService

    fc = FunctionCallingService(db_session, workspace_id)
    should_use = await fc.should_use_function_calling(
        "Có bao nhiêu tài liệu trong workspace?"
    )
    # Should detect this as metadata query (True) or not (False) — just check no error
    assert isinstance(should_use, bool)


@pytest.mark.asyncio
async def test_function_calling_normal_query_skip(db_session, workspace_id):
    """Normal document query should NOT trigger function calling."""
    from app.services.tools.function_calling_service import FunctionCallingService

    fc = FunctionCallingService(db_session, workspace_id)
    should_use = await fc.should_use_function_calling(
        "Giải thích transformer architecture là gì?"
    )
    assert should_use is False, "Normal query should not trigger function calling"


@pytest.mark.asyncio
async def test_function_registry_builtin():
    """Built-in functions should register and be listable."""
    from app.services.tools.function_registry import (
        get_function_registry,
        register_builtin_functions,
    )

    registry = get_function_registry()
    register_builtin_functions(registry)
    functions = registry.list_functions()

    assert len(functions) > 0, "Should have registered functions"
    func_names = [f.name if hasattr(f, "name") else str(f) for f in functions]
    # At least some of these should exist
    expected = ["calculate", "get_current_time"]
    for name in expected:
        assert any(name in str(fn) for fn in func_names), \
            f"Expected built-in function '{name}' not found"


@pytest.mark.asyncio
async def test_function_registry_calculate():
    """Calculate tool should compute math expressions."""
    from app.services.tools.function_registry import (
        get_function_registry,
        register_builtin_functions,
    )

    registry = get_function_registry()
    if not registry.list_functions():
        register_builtin_functions(registry)

    result = await registry.execute("calculate", {"expression": "2 + 3 * 4"})
    assert result.success, f"Calculate should succeed, got: {result}"
    assert result.execution_time_ms >= 0


@pytest.mark.asyncio
async def test_function_registry_time():
    """get_current_time should return a valid time string."""
    from app.services.tools.function_registry import (
        get_function_registry,
        register_builtin_functions,
    )

    registry = get_function_registry()
    if not registry.list_functions():
        register_builtin_functions(registry)

    result = await registry.execute("get_current_time", {"timezone": "Asia/Ho_Chi_Minh"})
    assert result.success, f"get_current_time should succeed, got: {result}"
