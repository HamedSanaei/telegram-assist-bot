"""Recover only known Telegram failures across complete operational lifecycles."""

from __future__ import annotations

import asyncio
import signal
from contextlib import contextmanager
from random import random
from time import monotonic
from typing import TYPE_CHECKING

from telegram_assist_bot.bootstrap.runtime import FoundationExitCode
from telegram_assist_bot.bootstrap.text_ingestion import (
    TELETHON_DISCONNECT_TASK,
    OperationalRuntimeError,
    TextIngestionCleanupError,
    TextIngestionStartupError,
    ingestion_exit_code,
    run_ingestion_lifecycle,
)
from telegram_assist_bot.infrastructure.telegram.user.session_adapter import (
    classify_telegram_session_failure,
)
from telegram_assist_bot.shared.config import LogLevel
from telegram_assist_bot.shared.errors import ErrorCategory, ErrorClassification
from telegram_assist_bot.shared.retry import RetryPolicy

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping
    from pathlib import Path

    from telegram_assist_bot.bootstrap.text_ingestion import TextIngestionApplication
    from telegram_assist_bot.shared.observability import StructuredLogger
    from telegram_assist_bot.shared.retry import AsyncSleeper, JitterSource

_BACKOFF = RetryPolicy(
    max_attempts=7, initial_delay_seconds=15, max_delay_seconds=300, jitter_ratio=0.2
)
_STABLE_SECONDS = 300


def _telegram_failure(
    error: Exception,
) -> tuple[str, ErrorClassification | None, float]:
    stage = "runtime"
    if isinstance(error, TextIngestionStartupError):
        if error.telegram_stage is not None and error.__cause__ is not None:
            classification, retry_after = classify_telegram_session_failure(
                error.__cause__
            )
            return error.telegram_stage, classification, retry_after
        stage = "startup"
        if isinstance(error.__cause__, OperationalRuntimeError):
            error = error.__cause__
    if isinstance(error, OperationalRuntimeError) and (
        error.task_name == TELETHON_DISCONNECT_TASK
    ):
        if error.clean_disconnect:
            return "disconnect", ErrorClassification(ErrorCategory.TRANSIENT, True), 0
        if error.__cause__ is not None:
            classification, retry_after = classify_telegram_session_failure(
                error.__cause__
            )
            return "disconnect", classification, retry_after
    return stage, None, 0


async def run_operational_runtime(
    factory: Callable[[], TextIngestionApplication],
    configuration_path: Path,
    *,
    environ: Mapping[str, str],
    logger: StructuredLogger,
    sleeper: AsyncSleeper = asyncio.sleep,
    jitter_source: JitterSource = random,
    monotonic_clock: Callable[[], float] = monotonic,
) -> FoundationExitCode:
    """Recycle a fully released runtime with capped delays for temporary outages."""
    failures = 0
    outage_started: float | None = None
    prolonged_reported = False

    def report_ready() -> None:
        if outage_started is not None:
            logger.emit(
                level=LogLevel.INFO,
                event_name="runtime_recovered",
                fields={
                    "attempt": failures,
                    "outage_seconds": monotonic_clock() - outage_started,
                },
            )

    while True:
        try:
            error, uptime = await run_ingestion_lifecycle(
                factory(),
                configuration_path,
                environ=environ,
                on_ready=report_ready,
                monotonic_clock=monotonic_clock,
            )
        except TextIngestionCleanupError:
            logger.emit(level=LogLevel.ERROR, event_name="runtime_cleanup_failed")
            return FoundationExitCode.INFRASTRUCTURE_ERROR

        if error is None:
            return FoundationExitCode.SUCCESS
        stage, classification, retry_after = _telegram_failure(error)
        exit_code = ingestion_exit_code(error)
        if classification is not None and not classification.retryable:
            exit_code = FoundationExitCode.PERMANENT_STARTUP_FAILURE
            if stage == "disconnect":
                logger.emit(
                    level=LogLevel.CRITICAL,
                    event_name="startup_failed_permanently",
                    fields={
                        "exit_code": int(exit_code),
                        "failure_category": classification.category.value,
                        "failure_class": "permanent",
                        "stage": stage,
                    },
                )
        if exit_code != FoundationExitCode.INFRASTRUCTURE_ERROR:
            logger.emit(
                level=LogLevel.ERROR,
                event_name="runtime_terminal_stop",
                fields={"exit_code": int(exit_code), "stage": stage},
            )
            return exit_code
        if classification is None:
            return exit_code

        if uptime >= _STABLE_SECONDS:
            failures = 0
            outage_started = None
            prolonged_reported = False
        now = monotonic_clock()
        if outage_started is None:
            outage_started = now
        failures += 1
        # Clamp the policy step, not the number of recovery attempts. A server
        # FloodWait is a minimum wait and may exceed our own backoff cap.
        delay = max(
            _BACKOFF.delay_for_retry(
                min(failures, _BACKOFF.max_attempts - 1),
                random_value=jitter_source(),
            ),
            retry_after,
        )
        fields = {
            "failure_category": classification.category.value,
            "stage": stage,
            "attempt": failures,
            "delay_seconds": delay,
            "outage_seconds": now - outage_started,
        }
        event = "runtime_recovery_scheduled"
        if not prolonged_reported and now - outage_started >= _STABLE_SECONDS:
            event = "runtime_recovery_prolonged"
            prolonged_reported = True
        logger.emit(level=LogLevel.WARNING, event_name=event, fields=fields)
        await sleeper(delay)


@contextmanager
def cancel_runtime_on_signal() -> Iterator[Callable[[], bool]]:
    """Cancel the owning asyncio task on the first SIGINT or SIGTERM."""
    task = asyncio.current_task()
    if task is None:
        raise RuntimeError("Runtime signal handling requires an asyncio task.")
    loop = asyncio.get_running_loop()
    installed: dict[signal.Signals, signal._HANDLER] = {}
    stopping = False

    def stop(_signum: int, _frame: object) -> None:
        nonlocal stopping
        if not stopping:
            stopping = True
            loop.call_soon_threadsafe(task.cancel)

    try:
        for signum in (signal.SIGINT, signal.SIGTERM):
            try:
                installed[signum] = signal.signal(signum, stop)
            except ValueError:  # An embedded CLI can run outside the main thread.
                continue
        yield lambda: stopping
    finally:
        for signum, previous in installed.items():
            signal.signal(signum, previous)
