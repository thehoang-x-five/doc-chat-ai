"""Background health monitoring for server-managed AI infrastructure.

User API keys are encrypted and scoped to the authenticated user. They are
validated when configured and used, so a global monitor must never read or
probe those credentials. Only CloudCode, whose accounts are managed by the
server, is checked here.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from app.utils.time import utc_now
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class HealthCheckResult:
    """Result of one provider health check."""

    provider: str
    healthy: bool
    latency_ms: float = 0
    error: Optional[str] = None
    timestamp: datetime = field(default_factory=utc_now)


class HealthMonitor:
    """Periodically checks server-managed AI provider infrastructure."""

    def __init__(self) -> None:
        self._running = False
        self._task: Optional[asyncio.Task[None]] = None
        self._check_interval = 60
        self._history: Dict[str, List[HealthCheckResult]] = {}
        self._max_history = 100

    async def start(self, interval: int = 60) -> None:
        if self._running:
            return
        self._running = True
        self._check_interval = interval
        self._task = asyncio.create_task(self._monitor_loop())
        logger.info("AI infrastructure health monitor started (interval=%ss)", interval)

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        logger.info("AI infrastructure health monitor stopped")

    async def _monitor_loop(self) -> None:
        while self._running:
            try:
                await self._run_all_checks()
            except Exception:
                logger.exception("AI infrastructure health check failed")
            await asyncio.sleep(self._check_interval)

    async def _run_all_checks(self) -> None:
        self._record_result(await self._check_cloudcode())

    def _record_result(self, result: HealthCheckResult) -> None:
        history = self._history.setdefault(result.provider, [])
        previous = history[-1] if history else None
        history.append(result)
        del history[:-self._max_history]

        if previous and previous.healthy != result.healthy:
            if result.healthy:
                logger.info("Provider %s recovered", result.provider)
            else:
                logger.warning("Provider %s became unhealthy: %s", result.provider, result.error)

    async def _check_cloudcode(self) -> HealthCheckResult:
        start = time.perf_counter()
        try:
            from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
                get_cloudcode_manager,
            )

            accounts = get_cloudcode_manager().list_accounts()
            if not accounts:
                return HealthCheckResult(
                    provider="cloudcode",
                    healthy=False,
                    error="No CloudCode account configured",
                )

            return HealthCheckResult(
                provider="cloudcode",
                healthy=True,
                latency_ms=(time.perf_counter() - start) * 1000,
            )
        except Exception as exc:
            return HealthCheckResult(
                provider="cloudcode",
                healthy=False,
                error=str(exc)[:100],
            )

    def get_status(self) -> Dict[str, Any]:
        status: Dict[str, Any] = {}
        for provider, history in self._history.items():
            if not history:
                continue
            latest = history[-1]
            recent = history[-10:]
            healthy_count = sum(1 for result in recent if result.healthy)
            latencies = [
                result.latency_ms
                for result in recent
                if result.healthy and result.latency_ms > 0
            ]
            status[provider] = {
                "healthy": latest.healthy,
                "last_check": latest.timestamp.isoformat(),
                "last_error": latest.error if not latest.healthy else None,
                "uptime_percentage": round((healthy_count / len(recent)) * 100, 1),
                "avg_latency_ms": round(sum(latencies) / len(latencies), 1) if latencies else 0,
                "checks_count": len(history),
            }
        return status

    def get_history(self, provider: str, limit: int = 20) -> List[Dict[str, Any]]:
        return [
            {
                "healthy": result.healthy,
                "latency_ms": round(result.latency_ms, 1),
                "error": result.error,
                "timestamp": result.timestamp.isoformat(),
            }
            for result in self._history.get(provider, [])[-limit:]
        ]


_health_monitor: Optional[HealthMonitor] = None


def get_health_monitor() -> HealthMonitor:
    global _health_monitor
    if _health_monitor is None:
        _health_monitor = HealthMonitor()
    return _health_monitor


async def start_health_monitor(interval: int = 60) -> None:
    await get_health_monitor().start(interval)


async def stop_health_monitor() -> None:
    await get_health_monitor().stop()
