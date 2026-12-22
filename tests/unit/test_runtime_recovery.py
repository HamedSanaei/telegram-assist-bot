"""Operational retry and stop contracts with deterministic lifecycles."""

from __future__ import annotations

import asyncio
import errno
import signal
from dataclasses import dataclass, field
from dataclasses import replace as dataclass_replace
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, cast

import pytest
from telethon.errors import (  # type: ignore[import-untyped]
    AuthKeyDuplicatedError,
    AuthKeyError,
    AuthKeyNotFound,
    AuthKeyUnregisteredError,
    FloodWaitError,
    UnauthorizedError,
)

from telegram_assist_bot.application.ports import (
    TelegramAccount,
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
from telegram_assist_bot.infrastructure.telegram.user.session_adapter import (
    TelethonSessionAdapter,
    classify_telegram_session_failure,
)
from telegram_assist_bot.shared.errors import ErrorCategory, PermissionDeniedError
from tests.unit.infrastructure.telegram.user.test_session_adapter import (
    FakeClient,
    SessionState,
)
from tests.unit.test_text_ingestion_bootstrap import (
    CriticalRuntimeWorker,
    RunApplication,
    RuntimeGateway,
    runtime_application,
    setup,
)

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Mapping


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
            3,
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


@dataclass
class SessionGateway(RuntimeGateway):
    session: TelethonSessionAdapter = field(kw_only=True)
    stage: str = field(init=False, default="validation")

    async def validate_account(self) -> TelegramAccount:
        self.stage = "validation"
        return await self.session.validate_account()

    async def open(self) -> None:
        self.stage = "session_open"
        await self.session.open_authorized_client()

    async def wait_disconnected(self) -> None:
        await self.session.wait_disconnected()

    async def close(self) -> None:
        await self.session.close()
        await super().close()


def session_gateway(
    path: Path,
    order: list[str],
    get_me: Callable[[str], object | None],
    disconnected: asyncio.Future[object],
) -> SessionGateway:
    """Run session calls through the real adapter and leave other I/O synthetic."""

    class Client(FakeClient):
        async def get_me(self) -> object | None:
            return get_me(gateway.stage)

        async def disconnect(self) -> None:
            self.calls.append("disconnect")

        @property
        def disconnected(self) -> Awaitable[object]:
            return asyncio.shield(disconnected)

    session = TelethonSessionAdapter(
        session_path=path,
        runtime_root=path.parent,
        api_id=123456,
        api_hash="synthetic-api-hash",
        timeout_seconds=1,
        client_factory=lambda *_: Client(path, SessionState()),
    )
    gateway = SessionGateway(
        (),
        [],
        order,
        live_entered=asyncio.Event(),
        history_entered=asyncio.Event(),
        history_release=asyncio.Event(),
        session=session,
    )
    return gateway


@pytest.mark.parametrize("phase", ["validation", "session_open", "disconnect"])
@pytest.mark.parametrize(
    ("sdk_error", "expected"),
    [
        (AuthKeyNotFound(), FoundationExitCode.INFRASTRUCTURE_ERROR),
        (AuthKeyError(None, "UNKNOWN"), FoundationExitCode.INFRASTRUCTURE_ERROR),
        (
            UnauthorizedError(None, "UNAUTHORIZED"),
            FoundationExitCode.PERMANENT_STARTUP_FAILURE,
        ),
        (AuthKeyUnregisteredError(None), FoundationExitCode.PERMANENT_STARTUP_FAILURE),
        (AuthKeyDuplicatedError(None), FoundationExitCode.PERMANENT_STARTUP_FAILURE),
        (None, FoundationExitCode.PERMANENT_STARTUP_FAILURE),
    ],
)
def test_adapter_session_failures_preserve_session_and_exit_contract(
    tmp_path: Path,
    phase: str,
    sdk_error: Exception | None,
    expected: FoundationExitCode,
) -> None:
    async def scenario() -> None:
        foundation, _, order = setup()
        path = tmp_path / "existing.session"
        path.write_text("synthetic-session", encoding="utf-8")
        disconnected: asyncio.Future[object] = (
            asyncio.get_running_loop().create_future()
        )
        account = SimpleNamespace(id=42, premium=True)
        calls: list[str] = []

        def get_me(stage: str) -> object | None:
            calls.append(stage)
            if stage == phase:
                if sdk_error is not None:
                    raise sdk_error
                return None
            return account

        gateway = session_gateway(path, order, get_me, disconnected)

        class Worker(CriticalRuntimeWorker):
            def mark_operational(self) -> None:
                if phase == "disconnect":
                    cause = sdk_error or PermissionDeniedError()
                    disconnected.set_exception(TelegramTransientError(cause=cause))

        app = runtime_application(gateway, foundation, Worker(order))

        def factory() -> TextIngestionApplication:
            assert gateway.close_calls == 0
            return app

        result = await runtime_recovery.run_operational_runtime(
            factory, path, environ={}, logger=foundation.logger
        )
        assert result is expected
        assert gateway.close_calls == foundation.shutdown_calls == 1
        assert path.read_text(encoding="utf-8") == "synthetic-session"
        assert calls == (
            ["validation"]
            if phase == "validation"
            else [
                "validation",
                "session_open",
            ]
        )

    asyncio.run(asyncio.wait_for(scenario(), timeout=3))


@pytest.mark.parametrize("phase", ["validation", "session_open"])
@pytest.mark.parametrize("cancel", [False, True])
def test_startup_flood_wait_observes_provider_minimum_and_cancellation(
    tmp_path: Path,
    phase: str,
    cancel: bool,
) -> None:
    async def scenario() -> None:
        foundation, sink, order = setup()
        path = tmp_path / "existing.session"
        path.write_text("synthetic-session", encoding="utf-8")
        requests: list[float] = []
        now = 0.0
        sleeping = asyncio.Event()
        ready = asyncio.Event()
        apps: list[TextIngestionApplication] = []
        account = SimpleNamespace(id=42, premium=True)
        attempts = (
            foundation.configuration.settings.telegram.ingestion.max_reconnect_attempts
        )

        async def sleep(delay: float) -> None:
            nonlocal now
            sleeping.set()
            if cancel:
                await asyncio.Event().wait()
            now += delay
            await asyncio.sleep(0)

        def get_me(stage: str) -> object:
            if stage == phase:
                requests.append(now)
                if len(apps) == 1:
                    wait = FloodWaitError(
                        None, capture=630 if len(requests) == 1 else 420
                    )
                    if phase == "session_open":
                        raise TelegramTransientError(cause=wait)
                    raise wait
            return account

        class Worker(CriticalRuntimeWorker):
            def mark_operational(self) -> None:
                ready.set()

        def factory() -> TextIngestionApplication:
            assert len(apps) < 2
            disconnected: asyncio.Future[object] = (
                asyncio.get_running_loop().create_future()
            )
            gateway = session_gateway(path, order, get_me, disconnected)
            resources = dataclass_replace(foundation)
            app = runtime_application(gateway, resources, Worker(order), sleeper=sleep)
            apps.append(app)
            return app

        task = asyncio.create_task(
            runtime_recovery.run_operational_runtime(
                factory,
                path,
                environ={},
                logger=foundation.logger,
                sleeper=sleep,
                monotonic_clock=lambda: now,
                jitter_source=lambda: 0.5,
            )
        )
        if cancel:
            await sleeping.wait()
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert requests == [0]
            assert len(apps) == 1
            assert order.count("foundation_shutdown") == 1
            return

        await ready.wait()
        apps[-1].request_stop()
        assert await task is FoundationExitCode.SUCCESS
        assert requests == [0, *(630 + 420 * i for i in range(attempts))]
        inner = [
            event["delay_seconds"]
            for event in sink.events
            if event["event_name"] == "retry_scheduled"
        ]
        assert inner == [630, *([420] * (attempts - 2))]
        recovery = [
            event
            for event in sink.events
            if event["event_name"] == "runtime_recovery_scheduled"
        ]
        assert [event["delay_seconds"] for event in recovery] == [420]
        assert recovery[0]["failure_category"] == "rate_limit"
        assert order.count("foundation_shutdown") == 2

    asyncio.run(asyncio.wait_for(scenario(), timeout=4))


@pytest.mark.parametrize(
    ("cause", "expected"),
    [
        (None, None),
        (RuntimeError(), None),
        (
            OSError(errno.ENETUNREACH, "synthetic network error"),
            ErrorCategory.TRANSIENT,
        ),
        (ConnectionError(), ErrorCategory.TRANSIENT),
        (asyncio.CancelledError(), None),
        (TelegramRateLimitError(420), ErrorCategory.RATE_LIMIT),
    ],
)
def test_transient_wrapper_requires_concrete_evidence(
    cause: BaseException | None,
    expected: ErrorCategory | None,
) -> None:
    result, _ = classify_telegram_session_failure(TelegramTransientError(cause=cause))
    assert (result.category if result is not None else None) is expected


def test_cycle_cannot_prove_a_temporary_failure() -> None:
    transport = ConnectionError()
    transport.__cause__ = TelegramTransientError(cause=transport)
    assert classify_telegram_session_failure(transport) == (None, 0)
