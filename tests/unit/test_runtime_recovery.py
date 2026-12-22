"""Operational retry and stop contracts with deterministic lifecycles."""

from __future__ import annotations

import asyncio
import signal
from pathlib import Path
from typing import TYPE_CHECKING, cast

import pytest
from telethon.errors import AuthKeyNotFound  # type: ignore[import-untyped]

from telegram_assist_bot.application.ports import (
    TelegramRateLimitError,
    TelegramTransientError,
)
from telegram_assist_bot.application.validate_telegram_session import (
    TelegramPremiumRequiredError,
)
from telegram_assist_bot.bootstrap import runtime_recovery
from telegram_assist_bot.bootstrap.runtime import (
    FoundationConfigurationError,
    FoundationExitCode,
)
from telegram_assist_bot.bootstrap.text_ingestion import (
    TELETHON_DISCONNECT_TASK,
    OperationalRuntimeError,
    TextIngestionApplication,
    TextIngestionStartupError,
)
from telegram_assist_bot.shared.errors import PermissionDeniedError
from tests.unit.test_text_ingestion_bootstrap import RunApplication, setup

if TYPE_CHECKING:
    from collections.abc import Mapping


@pytest.mark.parametrize(
    ("failure", "during_wait", "expected"),
    [
        (TextIngestionStartupError(cause=FoundationConfigurationError()), False, 2),
        (
            TextIngestionStartupError(
                cause=TelegramTransientError(cause=TelegramPremiumRequiredError()),
                telegram_stage="validation",
            ),
            False,
            4,
        ),
        (
            OperationalRuntimeError(
                cause=TelegramTransientError(cause=AuthKeyNotFound()),
                task_name=TELETHON_DISCONNECT_TASK,
            ),
            True,
            4,
        ),
        (
            OperationalRuntimeError(
                cause=TelegramTransientError(cause=PermissionDeniedError()),
                task_name=TELETHON_DISCONNECT_TASK,
            ),
            True,
            4,
        ),
        (
            TextIngestionStartupError(
                cause=TelegramTransientError(cause=RuntimeError("unknown")),
                telegram_stage="session_open",
            ),
            False,
            3,
        ),
        (
            OperationalRuntimeError(
                cause=ConnectionError(), task_name="runtime-publication"
            ),
            True,
            3,
        ),
        (
            OperationalRuntimeError(
                cause=RuntimeError("unknown"), task_name=TELETHON_DISCONNECT_TASK
            ),
            True,
            3,
        ),
    ],
)
def test_terminal_and_unknown_runtime_failures_do_not_retry(
    failure: Exception, during_wait: bool, expected: int
) -> None:
    foundation, sink, _ = setup()
    app = RunApplication(
        failure=None if during_wait else failure,
        wait_failure=failure if during_wait else None,
    )

    def factory() -> TextIngestionApplication:
        assert app.starts == 0
        return cast("TextIngestionApplication", app)

    result = asyncio.run(
        runtime_recovery.run_operational_runtime(
            factory, Path("dummy.json"), environ={}, logger=foundation.logger
        )
    )
    assert result == expected
    assert app.shutdowns == 1
    assert not any("recovery" in str(event["event_name"]) for event in sink.events)


def test_retry_after_and_permanent_failure_on_next_start() -> None:
    foundation, _, _ = setup()
    apps = iter(
        (
            RunApplication(
                failure=TextIngestionStartupError(
                    cause=TelegramRateLimitError(420), telegram_stage="validation"
                )
            ),
            RunApplication(
                failure=TextIngestionStartupError(
                    cause=TelegramPremiumRequiredError(), telegram_stage="validation"
                )
            ),
        )
    )
    delays: list[float] = []

    async def sleep(delay: float) -> None:
        delays.append(delay)

    result = asyncio.run(
        runtime_recovery.run_operational_runtime(
            lambda: cast("TextIngestionApplication", next(apps)),
            Path("dummy.json"),
            environ={},
            logger=foundation.logger,
            sleeper=sleep,
        )
    )
    assert result is FoundationExitCode.PERMANENT_STARTUP_FAILURE
    assert delays == [420]


def test_cleanup_failure_prevents_replacement_runtime() -> None:
    foundation, sink, _ = setup()

    class UnreleasedApplication(RunApplication):
        async def shutdown(self) -> None:
            await super().shutdown()
            raise ConnectionError("private cleanup details")

    app = UnreleasedApplication(
        wait_failure=OperationalRuntimeError(
            task_name=TELETHON_DISCONNECT_TASK, clean_disconnect=True
        )
    )

    def factory() -> TextIngestionApplication:
        assert app.starts == 0
        return cast("TextIngestionApplication", app)

    result = asyncio.run(
        runtime_recovery.run_operational_runtime(
            factory, Path("dummy.json"), environ={}, logger=foundation.logger
        )
    )
    assert result is FoundationExitCode.INFRASTRUCTURE_ERROR
    assert app.shutdowns == 1
    assert [event["event_name"] for event in sink.events] == ["runtime_cleanup_failed"]
    assert "private cleanup details" not in str(sink.events)


@pytest.mark.parametrize("phase", ["connecting", "waiting", "cleanup", "sleep"])
def test_signal_cancels_runtime_without_starting_another_lifecycle(phase: str) -> None:
    async def scenario() -> None:
        foundation, _, _ = setup()
        reached = asyncio.Event()
        release = asyncio.Event()

        class Application(RunApplication):
            async def start(self, path: Path, *, environ: Mapping[str, str]) -> None:
                await super().start(path, environ=environ)
                if phase == "connecting":
                    reached.set()
                    await asyncio.Event().wait()

            async def wait(self) -> None:
                if phase == "waiting":
                    reached.set()
                    await asyncio.Event().wait()
                raise OperationalRuntimeError(
                    task_name=TELETHON_DISCONNECT_TASK, clean_disconnect=True
                )

            async def shutdown(self) -> None:
                await super().shutdown()
                if phase == "cleanup":
                    reached.set()
                    await release.wait()

        app = Application()

        def factory() -> TextIngestionApplication:
            assert app.starts == 0
            return cast("TextIngestionApplication", app)

        async def sleep(_delay: float) -> None:
            assert phase == "sleep"
            reached.set()
            await asyncio.Event().wait()

        async def run() -> None:
            with runtime_recovery.cancel_runtime_on_signal() as signal_received:
                with pytest.raises(asyncio.CancelledError):
                    await runtime_recovery.run_operational_runtime(
                        factory,
                        Path("dummy.json"),
                        environ={},
                        logger=foundation.logger,
                        sleeper=sleep,
                    )
                assert signal_received()

        previous = signal.getsignal(signal.SIGTERM)
        task = asyncio.create_task(run())
        await asyncio.wait_for(reached.wait(), timeout=1)
        signal.raise_signal(signal.SIGTERM)
        release.set()
        await asyncio.wait_for(task, timeout=1)
        assert app.shutdowns == 1
        assert signal.getsignal(signal.SIGTERM) == previous

    asyncio.run(scenario())
