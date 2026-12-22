from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, cast
from unittest.mock import AsyncMock

import pytest
from telethon import functions  # type: ignore[import-untyped]
from telethon.client import users  # type: ignore[import-untyped]
from telethon.errors import (  # type: ignore[import-untyped]
    FloodWaitError,
    PasswordHashInvalidError,
    PhoneCodeInvalidError,
    ServerError,
    SessionPasswordNeededError,
    TimedOutError,
)

from telegram_assist_bot.application.ports import (
    TelegramInvalidCodeError,
    TelegramInvalidPasswordError,
    TelegramLoginStep,
    TelegramOperationTimeoutError,
    TelegramRateLimitError,
    TelegramSessionInvalidError,
    TelegramSessionMutationConflictError,
    TelegramSessionStatus,
    TelegramTransientError,
)
from telegram_assist_bot.infrastructure.telegram.user import (
    session_adapter as session_adapter_module,
)
from telegram_assist_bot.infrastructure.telegram.user.session_adapter import (
    TelegramSessionCleanupError,
    TelethonSessionAdapter,
    create_telethon_client,
)
from telegram_assist_bot.shared.retry import RetryPolicy, execute_with_retry

if TYPE_CHECKING:
    from collections.abc import Awaitable, Coroutine
    from pathlib import Path


def run[T](coroutine: Coroutine[object, object, T]) -> T:
    return asyncio.run(coroutine)


@dataclass
class SessionState:
    authorized: bool = False
    require_password: bool = False
    connect_error: Exception | None = None
    send_error: Exception | None = None
    code_error: Exception | None = None
    password_error: Exception | None = None


@dataclass
class FakeClient:
    path: Path
    state: SessionState
    calls: list[str] = field(default_factory=list)
    disconnect_event: asyncio.Event | None = None

    @property
    def disconnected(self) -> Awaitable[object]:
        if self.disconnect_event is None:
            self.disconnect_event = asyncio.Event()
        return self.disconnect_event.wait()

    async def connect(self) -> None:
        self.calls.append("connect")
        if self.state.connect_error is not None:
            raise self.state.connect_error

    async def disconnect(self) -> None:
        self.calls.append("disconnect")
        if self.disconnect_event is not None:
            self.disconnect_event.set()
        if self.state.authorized:
            self.path.write_text("synthetic-authorized-session", encoding="utf-8")

    async def get_me(self) -> object | None:
        return object() if self.state.authorized else None

    async def is_user_authorized(self) -> bool:
        self.calls.append("authorized")
        return self.state.authorized

    async def send_code_request(self, phone: str) -> object:
        del phone
        self.calls.append("send_code")
        if self.state.send_error is not None:
            raise self.state.send_error
        return object()

    async def sign_in(
        self,
        *,
        phone: str | None = None,
        code: str | None = None,
        password: str | None = None,
    ) -> object:
        del phone, code
        selected_error = (
            self.state.password_error if password is not None else self.state.code_error
        )
        if selected_error is not None:
            raise selected_error
        if password is None and self.state.require_password:
            self.calls.append("code_requires_password")
            raise SessionPasswordNeededError(None)
        self.calls.append("password" if password is not None else "code")
        self.state.authorized = True
        return object()


@dataclass
class FakeFactory:
    state: SessionState
    clients: list[FakeClient] = field(default_factory=list)

    def __call__(
        self,
        path: Path,
        api_id: int,
        api_hash: str,
        timeout: float,
    ) -> FakeClient:
        del api_id, api_hash, timeout
        client = FakeClient(path, self.state)
        self.clients.append(client)
        return client


def adapter(
    tmp_path: Path,
    factory: FakeFactory,
    **overrides: object,
) -> TelethonSessionAdapter:
    values: dict[str, object] = {
        "session_path": tmp_path / "source.session",
        "runtime_root": tmp_path,
        "api_id": 123456,
        "api_hash": "synthetic-api-hash",
        "timeout_seconds": 1.0,
        "client_factory": factory,
    }
    values.update(overrides)
    return TelethonSessionAdapter(**values)  # type: ignore[arg-type]


def test_missing_session_does_not_create_client(tmp_path: Path) -> None:
    factory = FakeFactory(SessionState())

    result = run(adapter(tmp_path, factory).inspect_session())

    assert result is TelegramSessionStatus.MISSING
    assert factory.clients == []


def test_concrete_client_factory_uses_bounded_connection_resilience(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict[str, object] = {}

    class CapturingClient:
        def __init__(self, *_args: object, **kwargs: object) -> None:
            captured.update(kwargs)

        async def disconnect(self) -> None:
            return None

    monkeypatch.setattr(session_adapter_module, "TelegramClient", CapturingClient)

    async def scenario() -> None:
        client = create_telethon_client(
            tmp_path / "factory.session",
            123456,
            "synthetic-api-hash",
            1.0,
            connection_retries=7,
            retry_delay_seconds=4,
        )
        await client.disconnect()

    run(scenario())
    assert captured["timeout"] == 1.0
    assert captured["connection_retries"] == 7
    assert captured["request_retries"] == 1
    assert captured["raise_last_call_error"] is True
    assert captured["retry_delay"] == 4
    assert captured["auto_reconnect"] is True
    assert captured["receive_updates"] is True


@pytest.mark.parametrize("error_class", [ServerError, TimedOutError])
def test_exhausted_sdk_calls_preserve_transient_exception_identity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error_class: type[Exception]
) -> None:
    monkeypatch.setattr(users, "asyncio", SimpleNamespace(sleep=AsyncMock()))

    async def scenario() -> None:
        client = cast(
            "Any",
            create_telethon_client(
                tmp_path / "rpc-identity.session", 123456, "synthetic-api-hash", 1.0
            ),
        )
        request = functions.help.GetConfigRequest()
        error = error_class(request, "temporary")

        class Sender:
            attempts = 0

            def send(self, request: object, **kwargs: object) -> asyncio.Future[object]:
                del request, kwargs
                self.attempts += 1
                future: asyncio.Future[object] = (
                    asyncio.get_running_loop().create_future()
                )
                future.set_exception(error)
                return future

        sender = Sender()
        try:
            with pytest.raises(error_class) as failure:
                await client._call(sender, request)
            assert failure.value is error
            assert 1 <= sender.attempts <= 2
        finally:
            await client.disconnect()
            client.session.close()

    run(scenario())


def test_existing_unauthorized_session_reports_invalid_status(tmp_path: Path) -> None:
    (tmp_path / "source.session").write_text("synthetic", encoding="utf-8")

    result = run(adapter(tmp_path, FakeFactory(SessionState())).inspect_session())

    assert result is TelegramSessionStatus.INVALID


def test_unauthorized_partial_session_can_request_one_new_code(tmp_path: Path) -> None:
    session_path = tmp_path / "source.session"
    session_path.write_text("synthetic-partial", encoding="utf-8")
    factory = FakeFactory(SessionState())
    gateway = adapter(tmp_path, factory)

    assert run(gateway.inspect_session()) is TelegramSessionStatus.INVALID
    run(gateway.begin_login("synthetic-phone"))

    assert factory.clients[-1].calls == ["connect", "send_code"]
    assert not session_path.exists()
    run(gateway.abort_login())


def test_create_then_reuse_synthetic_session(tmp_path: Path) -> None:
    state = SessionState()
    factory = FakeFactory(state)
    gateway = adapter(tmp_path, factory)

    run(gateway.begin_login("synthetic-phone"))
    result = run(gateway.submit_login_code("synthetic-code"))

    assert result is TelegramLoginStep.AUTHORIZED
    assert gateway.session_path.read_text(encoding="utf-8") == (
        "synthetic-authorized-session"
    )
    assert run(gateway.inspect_session()) is TelegramSessionStatus.AUTHORIZED
    assert factory.clients[-1].calls == ["connect", "authorized", "disconnect"]


def test_two_factor_flow_retains_lock_until_password(tmp_path: Path) -> None:
    state = SessionState(require_password=True)
    gateway = adapter(tmp_path, FakeFactory(state))

    run(gateway.begin_login("synthetic-phone"))
    next_step = run(gateway.submit_login_code("synthetic-code"))
    run(gateway.submit_two_factor_password("synthetic-password"))

    assert next_step is TelegramLoginStep.TWO_FACTOR_PASSWORD_REQUIRED
    assert gateway.session_path.exists()


def test_network_failure_preserves_existing_session_bytes(tmp_path: Path) -> None:
    session_path = tmp_path / "source.session"
    session_path.write_text("existing-synthetic-session", encoding="utf-8")
    gateway = adapter(
        tmp_path,
        FakeFactory(SessionState(connect_error=ConnectionError("offline"))),
    )

    with pytest.raises(TelegramTransientError):
        run(gateway.inspect_session())

    assert session_path.read_text(encoding="utf-8") == "existing-synthetic-session"


def test_one_transient_connection_failure_can_be_retried_explicitly(
    tmp_path: Path,
) -> None:
    state = SessionState(connect_error=ConnectionError("offline"))
    factory = FakeFactory(state)
    gateway = adapter(tmp_path, factory)

    with pytest.raises(TelegramTransientError):
        run(gateway.begin_login("synthetic-phone"))

    state.connect_error = None
    run(gateway.begin_login("synthetic-phone"))

    assert factory.clients[-1].calls == ["connect", "send_code"]
    run(gateway.abort_login())


def test_open_authorized_client_holds_lock_until_idempotent_close(
    tmp_path: Path,
) -> None:
    session_path = tmp_path / "source.session"
    session_path.write_text("synthetic", encoding="utf-8")
    state = SessionState(authorized=True)
    gateway = adapter(tmp_path, FakeFactory(state))

    client = run(gateway.open_authorized_client())

    assert gateway.connected_client is client
    run(gateway.close())
    run(gateway.close())
    with pytest.raises(TelegramSessionInvalidError):
        _ = gateway.connected_client


def test_wait_disconnected_uses_the_already_open_owned_client(tmp_path: Path) -> None:
    async def scenario() -> None:
        session_path = tmp_path / "source.session"
        session_path.write_text("synthetic", encoding="utf-8")
        factory = FakeFactory(SessionState(authorized=True))
        gateway = adapter(tmp_path, factory)
        await gateway.open_authorized_client()
        client = factory.clients[0]

        waiter = asyncio.create_task(gateway.wait_disconnected())
        await asyncio.sleep(0)
        assert waiter.done() is False
        assert len(factory.clients) == 1

        assert client.disconnect_event is not None
        client.disconnect_event.set()
        await asyncio.wait_for(waiter, timeout=1)
        await gateway.close()
        assert len(factory.clients) == 1

    run(scenario())


def test_open_unauthorized_client_releases_lock_and_reports_invalid(
    tmp_path: Path,
) -> None:
    (tmp_path / "source.session").write_text("synthetic", encoding="utf-8")
    gateway = adapter(tmp_path, FakeFactory(SessionState()))

    with pytest.raises(TelegramSessionInvalidError):
        run(gateway.open_authorized_client())

    run(gateway.begin_login("synthetic-phone"))
    run(gateway.abort_login())


@pytest.mark.parametrize(
    ("failure", "expected"),
    [
        (TimeoutError(), TelegramOperationTimeoutError),
        (FloodWaitError(None, capture=5), TelegramRateLimitError),
    ],
)
def test_begin_login_maps_bounded_external_failures_and_releases_lock(
    tmp_path: Path,
    failure: Exception,
    expected: type[Exception],
) -> None:
    state = SessionState(
        connect_error=failure if isinstance(failure, TimeoutError) else None,
        send_error=failure if not isinstance(failure, TimeoutError) else None,
    )
    gateway = adapter(tmp_path, FakeFactory(state))

    with pytest.raises(expected):
        run(gateway.begin_login("synthetic-phone"))

    run(gateway.abort_login())


def test_invalid_code_and_password_are_mapped_without_secret_values(
    tmp_path: Path,
) -> None:
    code_gateway = adapter(
        tmp_path,
        FakeFactory(SessionState(code_error=PhoneCodeInvalidError(None))),
    )
    run(code_gateway.begin_login("synthetic-phone"))
    with pytest.raises(TelegramInvalidCodeError):
        run(code_gateway.submit_login_code("synthetic-code"))
    run(code_gateway.abort_login())

    password_gateway = adapter(
        tmp_path,
        FakeFactory(
            SessionState(
                require_password=True,
                password_error=PasswordHashInvalidError(None),
            )
        ),
    )
    run(password_gateway.begin_login("synthetic-phone"))
    assert run(password_gateway.submit_login_code("synthetic-code")) is (
        TelegramLoginStep.TWO_FACTOR_PASSWORD_REQUIRED
    )
    with pytest.raises(TelegramInvalidPasswordError):
        run(password_gateway.submit_two_factor_password("synthetic-two-factor"))
    run(password_gateway.abort_login())


def test_concurrent_session_mutation_returns_bounded_conflict(tmp_path: Path) -> None:
    first = adapter(tmp_path, FakeFactory(SessionState()))
    ticks = iter((0.0, 0.0, 1.0))

    async def no_sleep(_seconds: float) -> None:
        return None

    second = adapter(
        tmp_path,
        FakeFactory(SessionState()),
        lock_timeout_seconds=0.1,
        monotonic_clock=lambda: next(ticks),
        sleeper=no_sleep,
    )

    run(first.begin_login("synthetic-phone"))
    try:
        with pytest.raises(TelegramSessionMutationConflictError):
            run(second.begin_login("synthetic-phone"))
    finally:
        run(first.abort_login())


def test_rejects_session_path_outside_approved_runtime_root(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="approved runtime root"):
        TelethonSessionAdapter(
            session_path=tmp_path.parent / "outside.session",
            runtime_root=tmp_path,
            api_id=123456,
            api_hash="synthetic-api-hash",
            timeout_seconds=1.0,
            client_factory=FakeFactory(SessionState()),
        )


@pytest.mark.parametrize(
    ("field_name", "value"),
    [
        ("connection_retries", 0),
        ("connection_retries", 11),
        ("retry_delay_seconds", -1),
        ("retry_delay_seconds", 301),
    ],
)
def test_rejects_invalid_connection_retry_policy(
    tmp_path: Path, field_name: str, value: int
) -> None:
    with pytest.raises(ValueError, match="connection retry settings"):
        adapter(
            tmp_path,
            FakeFactory(SessionState()),
            **{field_name: value},
        )


@pytest.mark.parametrize(
    ("field_name", "value", "message"),
    [
        ("api_id", 0, "api_id"),
        ("api_hash", "", "api_hash"),
        ("timeout_seconds", 0, "timeouts"),
        ("lock_timeout_seconds", 0, "timeouts"),
        ("session_path", "wrong.txt", ".session"),
    ],
)
def test_rejects_invalid_session_adapter_configuration(
    tmp_path: Path,
    field_name: str,
    value: object,
    message: str,
) -> None:
    overrides: dict[str, object] = {field_name: value}
    if field_name == "session_path":
        overrides[field_name] = tmp_path / cast("str", value)
    with pytest.raises(ValueError, match=message):
        adapter(tmp_path, FakeFactory(SessionState()), **overrides)


def test_login_mutation_methods_require_one_owned_pending_flow(
    tmp_path: Path,
) -> None:
    gateway = adapter(tmp_path, FakeFactory(SessionState()))
    with pytest.raises(ValueError, match="phone_number"):
        run(gateway.begin_login(" "))
    with pytest.raises(TelegramSessionMutationConflictError):
        run(gateway.submit_login_code("code"))
    with pytest.raises(TelegramSessionMutationConflictError):
        run(gateway.submit_two_factor_password("password"))

    run(gateway.begin_login("synthetic-phone"))
    with pytest.raises(TelegramSessionMutationConflictError):
        run(gateway.begin_login("synthetic-phone"))
    run(gateway.abort_login())


def test_context_manager_lock_release_is_idempotent(tmp_path: Path) -> None:
    lock = session_adapter_module._SessionFileLock(
        tmp_path / "source.session.lock",
    )
    assert lock.try_acquire()
    assert lock.try_acquire()
    with lock as acquired:
        assert acquired is lock
    lock.release()


def test_expired_asyncio_deadline_exhausts_startup_retries(tmp_path: Path) -> None:
    async def scenario() -> None:
        class SlowClient(FakeClient):
            async def connect(self) -> None:
                self.calls.append("connect")
                await asyncio.Event().wait()

        (tmp_path / "source.session").write_text("synthetic", encoding="utf-8")
        client = SlowClient(tmp_path / "source.session", SessionState())
        gateway = adapter(
            tmp_path,
            FakeFactory(client.state),
            client_factory=lambda *_args: client,
            timeout_seconds=0.01,
        )

        class Logger:
            def emit(self, **_event: object) -> None:
                pass

        with pytest.raises(TelegramOperationTimeoutError) as error:
            await execute_with_retry(
                gateway.validate_account,
                operation_name="telegram_startup_validation",
                operation_is_safe_to_retry=True,
                policy=RetryPolicy(3, 0, 0),
                logger=Logger(),
                sleeper=asyncio.sleep,
                jitter_source=lambda: 0.5,
            )
        assert isinstance(error.value.__cause__, TimeoutError)
        assert client.calls == ["connect", "disconnect"] * 3

    run(scenario())


def test_failed_disconnect_keeps_lock_until_client_closes(tmp_path: Path) -> None:
    async def scenario() -> None:
        class DisconnectingClient(FakeClient):
            blocked = True

            async def disconnect(self) -> None:
                if self.blocked:
                    raise ConnectionError("synthetic disconnect failure")
                await super().disconnect()

        session = tmp_path / "source.session"
        session.write_text("synthetic", encoding="utf-8")
        state = SessionState(authorized=True)
        client = DisconnectingClient(session, state)
        first = adapter(tmp_path, FakeFactory(state), client_factory=lambda *_: client)
        second = adapter(tmp_path, FakeFactory(state), lock_timeout_seconds=0.01)
        await first.open_authorized_client()
        with pytest.raises(TelegramSessionCleanupError):
            await first.close()
        with pytest.raises(TelegramSessionMutationConflictError):
            await second.open_authorized_client()
        client.blocked = False
        await first.close()
        await second.open_authorized_client()
        await second.close()

    run(scenario())
