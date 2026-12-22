"""Verify unified runtime wiring without opening Telegram or MongoDB."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, ClassVar, cast

import pytest
from pymongo.errors import NetworkTimeout

import telegram_assist_bot.bootstrap.text_ingestion as module
from telegram_assist_bot.application.ports import (
    NativeScheduleCommand,
    NativeScheduleStatus,
    PublicationPayload,
)
from telegram_assist_bot.application.publication import (
    PublishResult,
    PublishStatus,
    RetractionStatus,
)
from telegram_assist_bot.application.scheduling import RunDueStatus
from telegram_assist_bot.bootstrap.native_scheduling import run_native_scheduling_cycle
from telegram_assist_bot.bootstrap.runtime import FoundationExitCode
from telegram_assist_bot.bootstrap.runtime_recovery import run_operational_runtime
from telegram_assist_bot.domain import ScheduledPublication
from tests.unit.test_text_ingestion_bootstrap import RunApplication, setup

if TYPE_CHECKING:
    from telegram_assist_bot.application.native_scheduling import RunNativeScheduling
    from telegram_assist_bot.shared.retry import RetryEventLogger, RetryPolicy


class Database(dict[str, object]):
    def __missing__(self, key: str) -> object:
        value = object()
        self[key] = value
        return value


class Loader:
    def __init__(self, *args: object, **kwargs: object) -> None:
        del args, kwargs

    async def load(self, post_id: str, destination_id: int) -> PublicationPayload:
        del post_id
        return PublicationPayload(destination_id, "سلام", ())


class PublisherUseCase:
    def __init__(self, *args: object, **kwargs: object) -> None:
        del args, kwargs

    async def execute(self, request: object) -> PublishResult:
        del request
        return PublishResult(PublishStatus.SUCCEEDED)


class RetractionUseCase:
    """Keep the retraction worker idle while testing runtime composition."""

    def __init__(self, *args: object, **kwargs: object) -> None:
        del args, kwargs

    async def execute_once(self) -> RetractionStatus:
        return RetractionStatus.IDLE


class Runner:
    instances: ClassVar[list[Runner]] = []

    def __init__(self, repository: object, **kwargs: object) -> None:
        del repository
        self.action = cast("str", kwargs["action"])
        self.build = cast("Any", kwargs["build_request"])
        self.publish = cast("Any", kwargs["publish"])
        self.after = cast("Any", kwargs["after_result"])
        self.instances.append(self)

    async def execute_once(self) -> RunDueStatus:
        request = await self.build("post-1", -1001)
        await self.publish(request)
        job = ScheduledPublication(
            f"job-{self.action}",
            "post-1",
            -1001,
            datetime(2026, 7, 13, tzinfo=UTC),
            action=self.action,
        )
        status = (
            RunDueStatus.COMPLETED
            if self.action == "immediate"
            else RunDueStatus.FAILED
        )
        await self.after(job, status)
        return status


class NativeRunner:
    instances: ClassVar[list[NativeRunner]] = []
    blocker: ClassVar[asyncio.Event | None] = None
    failures: ClassVar[list[Exception]] = []

    def __init__(self, *args: object, **kwargs: object) -> None:
        del args
        self.after = cast("Any", kwargs["after_scheduled"])
        self.instances.append(self)

    async def execute_once(self) -> bool:
        if self.failures:
            raise self.failures.pop(0)
        if self.blocker is not None:
            await self.blocker.wait()
        await self.after(
            NativeScheduleCommand(
                "native-1",
                "post-1",
                -1001,
                2,
                NativeScheduleStatus.SCHEDULED,
                due_at=datetime(2026, 7, 13, tzinfo=UTC),
                telegram_message_ids=(9,),
            )
        )
        return True

    async def reconcile_once(self) -> bool:
        return False


class Worker:
    instances: ClassVar[list[Worker]] = []
    fail_index: ClassVar[int | None] = None

    def __init__(self, run_once: object, *, poll_seconds: float) -> None:
        self.run_once = cast("Any", run_once)
        self.poll_seconds = poll_seconds
        self.index = len(self.instances)
        self.instances.append(self)

    async def run(self) -> None:
        if self.fail_index == self.index:
            raise RuntimeError("synthetic publication loop failure")
        await self.run_once()
        await asyncio.Event().wait()


class Operational:
    statuses: ClassVar[list[str]] = []
    completed: ClassVar[asyncio.Event | None] = None

    def __init__(self, *args: object) -> None:
        del args

    async def record_destination_status(self, *args: object, **kwargs: object) -> None:
        del args
        self.statuses.append(cast("str", kwargs["status"]))
        if len(self.statuses) >= 2 and self.completed is not None:
            self.completed.set()


class Heartbeat:
    beats: ClassVar[list[str]] = []
    fail: ClassVar[bool] = False
    fail_stopped: ClassVar[bool] = False

    def __init__(self, collection: object) -> None:
        del collection

    async def beat(self, *args: object, **kwargs: object) -> None:
        del args
        if self.fail:
            raise RuntimeError("synthetic heartbeat failure")
        status = cast("str", kwargs["status"])
        self.beats.append(status)
        if self.fail_stopped and status == "stopped":
            raise RuntimeError("synthetic heartbeat stop failure")


def test_unified_worker_builds_immediate_and_scheduled_over_shared_gateway(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def scenario() -> None:
        Runner.instances.clear()
        NativeRunner.instances.clear()
        NativeRunner.blocker = None
        NativeRunner.failures.clear()
        Operational.statuses.clear()
        Operational.completed = asyncio.Event()
        Heartbeat.beats.clear()
        Heartbeat.fail = False
        Worker.instances.clear()
        Worker.fail_index = None
        emitted: list[dict[str, object]] = []

        async def initialize(*args: object) -> None:
            del args

        monkeypatch.setattr(module, "initialize_publication_indexes", initialize)
        monkeypatch.setattr(
            module, "initialize_operational_approval_indexes", initialize
        )
        monkeypatch.setattr(module, "initialize_native_schedule_indexes", initialize)
        monkeypatch.setattr(
            module, "MongoContentPreparationRepository", lambda *args: object()
        )
        monkeypatch.setattr(module, "MongoPublicationPayloadLoader", Loader)
        monkeypatch.setattr(
            module, "MongoPublicationRepository", lambda *args: object()
        )
        monkeypatch.setattr(module, "MongoScheduleRepository", lambda *args: object())
        monkeypatch.setattr(
            module, "MongoNativeScheduleRepository", lambda *args: object()
        )
        monkeypatch.setattr(module, "MongoOperationalApprovalRepository", Operational)
        monkeypatch.setattr(module, "MongoRuntimeHeartbeatRepository", Heartbeat)
        monkeypatch.setattr(module, "PublishImmediately", PublisherUseCase)
        monkeypatch.setattr(module, "RetractImmediatePublication", RetractionUseCase)
        monkeypatch.setattr(module, "RunDuePublication", Runner)
        monkeypatch.setattr(module, "RunNativeScheduling", NativeRunner)
        monkeypatch.setattr(module, "ScheduledPublicationWorker", Worker)
        publishing = SimpleNamespace(
            operation_timeout_seconds=30,
            publication_lease_seconds=60,
            publication_max_attempts=3,
            retry_initial_delay_seconds=1,
            retry_maximum_delay_seconds=30,
            worker_poll_seconds=5,
            native_schedule_timeout_seconds=30,
            native_schedule_lease_seconds=60,
            native_schedule_poll_seconds=1,
        )
        destination = SimpleNamespace(
            telegram_channel_id=-1001, name="dest", enabled=True
        )
        settings = SimpleNamespace(
            mongodb=SimpleNamespace(database_name="test"),
            destination_channels=(destination,),
            media=SimpleNamespace(root=cast("Any", "var/media")),
            publishing=publishing,
        )
        loaded = SimpleNamespace(settings=settings)
        database = Database()
        foundation = SimpleNamespace(
            mongodb_client={"test": database},
            logger=SimpleNamespace(emit=lambda **values: emitted.append(dict(values))),
        )
        shared_publisher = object()
        gateway = SimpleNamespace(
            publisher=lambda **kwargs: shared_publisher,
            native_scheduler=lambda **kwargs: object(),
        )
        report = SimpleNamespace(
            channels=(
                SimpleNamespace(
                    role=SimpleNamespace(value="Destination"),
                    channel=SimpleNamespace(channel_id=-1001),
                ),
            )
        )
        worker = await module._create_publication_worker(
            cast("Any", loaded),
            cast("Any", report),
            cast("Any", gateway),
            cast("Any", foundation),
        )
        task = asyncio.create_task(worker.run())
        await worker.wait_ready()
        assert Heartbeat.beats == ["starting"]
        worker.mark_operational()
        await asyncio.wait_for(Operational.completed.wait(), timeout=1)
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        assert [item.action for item in Runner.instances] == ["immediate"]
        assert Operational.statuses == ["published", "native_scheduled"]
        assert Heartbeat.beats == ["starting", "running", "stopped"]
        assert [item.poll_seconds for item in Worker.instances] == [1.0, 1.0, 1.0]
        names = [cast("str", item["event_name"]) for item in emitted]
        assert "runtime_heartbeat_active" in names
        assert "publication_worker_started" in names

        NativeRunner.blocker = asyncio.Event()
        Operational.statuses.clear()
        Worker.instances.clear()
        isolated = await module._create_publication_worker(
            cast("Any", loaded),
            cast("Any", report),
            cast("Any", gateway),
            cast("Any", foundation),
        )
        isolated_task = asyncio.create_task(isolated.run())
        await isolated.wait_ready()
        isolated.mark_operational()
        for _attempt in range(100):
            if "published" in Operational.statuses:
                break
            await asyncio.sleep(0.01)
        assert Operational.statuses == ["published"]
        isolated_task.cancel()
        await asyncio.gather(isolated_task, return_exceptions=True)
        NativeRunner.blocker = None

        retry_sleeping = asyncio.Event()

        async def wait_during_outage(_delay: float) -> None:
            retry_sleeping.set()
            await asyncio.Event().wait()

        async def native_cycle_with_blocked_delay(
            native: RunNativeScheduling,
            *,
            policy: RetryPolicy,
            logger: RetryEventLogger,
        ) -> None:
            await run_native_scheduling_cycle(
                native, policy=policy, logger=logger, sleeper=wait_during_outage
            )

        monkeypatch.setattr(
            module, "run_native_scheduling_cycle", native_cycle_with_blocked_delay
        )
        NativeRunner.failures = [NetworkTimeout("private connection details")]
        Operational.statuses.clear()
        Heartbeat.beats.clear()
        recovering = await module._create_publication_worker(
            cast("Any", loaded),
            cast("Any", report),
            cast("Any", gateway),
            cast("Any", foundation),
        )
        recovering_task = asyncio.create_task(recovering.run())
        await recovering.wait_ready()
        recovering.mark_operational()
        await asyncio.wait_for(retry_sleeping.wait(), timeout=1)
        assert not recovering_task.done()
        assert Operational.statuses == ["published"]
        recovering_task.cancel()
        await asyncio.gather(recovering_task, return_exceptions=True)
        assert recovering_task.cancelled()
        assert Heartbeat.beats == ["starting", "running", "stopped"]
        assert any(
            item["event_name"] == "native_schedule_cycle_retry" for item in emitted
        )
        monkeypatch.setattr(
            module, "run_native_scheduling_cycle", run_native_scheduling_cycle
        )

        Heartbeat.fail = True
        failing = await module._create_publication_worker(
            cast("Any", loaded),
            cast("Any", report),
            cast("Any", gateway),
            cast("Any", foundation),
        )
        with pytest.raises(module.OperationalRuntimeError) as heartbeat_failure:
            await failing.run()
        assert isinstance(heartbeat_failure.value.__cause__, RuntimeError)
        heartbeat_event = next(
            item
            for item in reversed(emitted)
            if item["event_name"] == "runtime_task_completed_unexpectedly"
        )
        assert heartbeat_event["fields"] == {
            "task_name": "runtime-heartbeat",
            "completion_kind": "failed",
            "failure_type": "RuntimeError",
        }

        Heartbeat.fail = False
        Worker.fail_index = len(Worker.instances)
        publication_failing = await module._create_publication_worker(
            cast("Any", loaded),
            cast("Any", report),
            cast("Any", gateway),
            cast("Any", foundation),
        )
        with pytest.raises(module.OperationalRuntimeError) as publication_failure:
            await publication_failing.run()
        assert isinstance(publication_failure.value.__cause__, RuntimeError)
        publication_event = next(
            item
            for item in reversed(emitted)
            if item["event_name"] == "runtime_task_completed_unexpectedly"
            and cast("dict[str, object]", item["fields"])["task_name"]
            == "runtime-publication"
        )
        assert publication_event["fields"] == {
            "task_name": "runtime-publication",
            "completion_kind": "failed",
            "failure_type": "RuntimeError",
        }

        class FailingCleanupWorker(Worker):
            async def run(self) -> None:
                try:
                    await asyncio.Event().wait()
                except asyncio.CancelledError as cancellation:
                    raise RuntimeError(
                        "synthetic worker cleanup failure"
                    ) from cancellation

        monkeypatch.setattr(module, "ScheduledPublicationWorker", FailingCleanupWorker)
        for fail_stopped in (False, True):
            Heartbeat.beats.clear()
            emitted.clear()
            monkeypatch.setattr(Heartbeat, "fail_stopped", fail_stopped)
            cleanup_worker = await module._create_publication_worker(
                cast("Any", loaded),
                cast("Any", report),
                cast("Any", gateway),
                cast("Any", foundation),
            )
            cleanup_task = asyncio.create_task(cleanup_worker.run())
            await cleanup_worker.wait_ready()
            cleanup_worker.mark_operational()
            await asyncio.sleep(0)
            assert Heartbeat.beats == ["starting", "running"]
            cleanup_task.cancel()
            with pytest.raises(module.TextIngestionCleanupError) as cleanup_failure:
                await cleanup_task
            assert (
                str(cleanup_failure.value.__cause__)
                == "synthetic worker cleanup failure"
            )
            assert Heartbeat.beats == ["starting", "running", "stopped"]
            assert (
                any(
                    row["event_name"] == "runtime_heartbeat_stop_failed"
                    for row in emitted
                )
                is fail_stopped
            )

        monkeypatch.setattr(
            module, "create_foundation_application", lambda **kwargs: object()
        )
        application = module.create_operational_runtime_application(
            sink=cast("Any", object())
        )
        assert isinstance(application, module.TextIngestionApplication)

    asyncio.run(scenario())


def test_runtime_startup_with_ai_enabled_and_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from telegram_assist_bot.application.ai.contracts import AITaskType

    async def scenario() -> None:
        Heartbeat.beats.clear()
        Worker.instances.clear()
        Worker.fail_index = None

        class AIClient:
            async def close(self) -> None:
                raise RuntimeError("synthetic AI close failure")

        monkeypatch.setattr("aiohttp.ClientSession", lambda **kwargs: AIClient())

        async def initialize(*args: object) -> None:
            del args

        # Patch publication/native related repositories
        monkeypatch.setattr(module, "initialize_publication_indexes", initialize)
        monkeypatch.setattr(
            module, "initialize_operational_approval_indexes", initialize
        )
        monkeypatch.setattr(module, "initialize_native_schedule_indexes", initialize)
        monkeypatch.setattr(
            module, "MongoContentPreparationRepository", lambda *args: object()
        )
        monkeypatch.setattr(module, "MongoPublicationPayloadLoader", Loader)
        monkeypatch.setattr(
            module, "MongoPublicationRepository", lambda *args: object()
        )
        monkeypatch.setattr(module, "MongoScheduleRepository", lambda *args: object())
        monkeypatch.setattr(
            module, "MongoNativeScheduleRepository", lambda *args: object()
        )
        monkeypatch.setattr(module, "MongoOperationalApprovalRepository", Operational)
        monkeypatch.setattr(module, "MongoRuntimeHeartbeatRepository", Heartbeat)
        monkeypatch.setattr(module, "PublishImmediately", PublisherUseCase)
        monkeypatch.setattr(module, "RetractImmediatePublication", RetractionUseCase)
        monkeypatch.setattr(module, "RunDuePublication", Runner)
        monkeypatch.setattr(module, "RunNativeScheduling", NativeRunner)
        monkeypatch.setattr(module, "ScheduledPublicationWorker", Worker)

        # AI mock repositories and indexes
        monkeypatch.setattr(
            "telegram_assist_bot.infrastructure.mongodb.ai_job_repository.initialize_ai_job_indexes",
            initialize,
        )
        monkeypatch.setattr(
            "telegram_assist_bot.infrastructure.mongodb.ai_cache_repository.initialize_ai_cache_indexes",
            initialize,
        )
        monkeypatch.setattr(
            "telegram_assist_bot.infrastructure.mongodb.ai_audit_repository.initialize_ai_audit_indexes",
            initialize,
        )
        monkeypatch.setattr(
            "telegram_assist_bot.infrastructure.mongodb.provider_state_repository.initialize_provider_state_indexes",
            initialize,
        )
        monkeypatch.setattr(
            "telegram_assist_bot.infrastructure.mongodb.provider_metrics_repository.initialize_provider_metrics_indexes",
            initialize,
        )
        monkeypatch.setattr(
            "telegram_assist_bot.infrastructure.mongodb.ai_job_repository.MongoAIJobRepository",
            lambda *args: object(),
        )
        monkeypatch.setattr(
            "telegram_assist_bot.infrastructure.mongodb.ai_cache_repository.MongoAICacheRepository",
            lambda *args: object(),
        )
        monkeypatch.setattr(
            "telegram_assist_bot.infrastructure.mongodb.ai_audit_repository.MongoAIAuditRepository",
            lambda *args: object(),
        )
        monkeypatch.setattr(
            "telegram_assist_bot.infrastructure.mongodb.provider_metrics_repository.MongoProviderMetricsRepository",
            lambda *args: object(),
        )
        monkeypatch.setattr(
            "telegram_assist_bot.application.ai.provider_guard.ProviderGuard",
            lambda *args: object(),
        )
        monkeypatch.setattr(
            "telegram_assist_bot.application.ai.use_cases.execute_ai_with_fallback.ExecuteAIWithFallback",
            lambda **kwargs: object(),
        )
        monkeypatch.setattr(
            "telegram_assist_bot.application.ai.prompt_registry.PromptRegistry",
            lambda *args: object(),
        )

        # Mock handlers
        monkeypatch.setattr(
            "telegram_assist_bot.application.ai.task_handlers.advertisement_detection.AdvertisementDetectionHandler",
            lambda **kwargs: object(),
        )
        monkeypatch.setattr(
            "telegram_assist_bot.application.ai.task_handlers.semantic_duplicate.SemanticDuplicateHandler",
            lambda **kwargs: object(),
        )
        monkeypatch.setattr(
            "telegram_assist_bot.application.ai.task_handlers.categorization.CategorizationHandler",
            lambda **kwargs: object(),
        )
        monkeypatch.setattr(
            "telegram_assist_bot.application.use_cases.apply_ai_score.ApplyAIScore",
            lambda **kwargs: object(),
        )
        monkeypatch.setattr(
            "telegram_assist_bot.application.ai.task_handlers.scoring.ScoringHandler",
            lambda **kwargs: object(),
        )

        # Mock AIWorker
        class FakeAIWorker:
            def __init__(self, **kwargs: object) -> None:
                self.ran = False

            async def run(self) -> None:
                self.ran = True
                await asyncio.Event().wait()

        monkeypatch.setattr(
            "telegram_assist_bot.workers.ai_worker.AIWorker", FakeAIWorker
        )

        publishing = SimpleNamespace(
            operation_timeout_seconds=30,
            publication_lease_seconds=60,
            publication_max_attempts=3,
            retry_initial_delay_seconds=1,
            retry_maximum_delay_seconds=30,
            worker_poll_seconds=5,
            native_schedule_timeout_seconds=30,
            native_schedule_lease_seconds=60,
            native_schedule_poll_seconds=1,
        )
        destination = SimpleNamespace(
            telegram_channel_id=-1001, name="dest", enabled=True
        )

        # 1. Test when AI features are all disabled
        settings_disabled = SimpleNamespace(
            mongodb=SimpleNamespace(database_name="test"),
            destination_channels=(destination,),
            media=SimpleNamespace(root=cast("Any", "var/media")),
            publishing=publishing,
            features=SimpleNamespace(
                advertisement_detection_enabled=False,
                duplicate_detection_enabled=False,
                ai_scoring_enabled=False,
                ai_categorization_enabled=False,
            ),
        )
        loaded_disabled = SimpleNamespace(settings=settings_disabled)
        database = Database()
        foundation = SimpleNamespace(
            mongodb_client={"test": database},
            logger=SimpleNamespace(emit=lambda **values: None),
            repository=object(),
        )
        gateway = SimpleNamespace(
            publisher=lambda **kwargs: object(),
            native_scheduler=lambda **kwargs: object(),
        )
        report = SimpleNamespace(
            channels=(
                SimpleNamespace(
                    role=SimpleNamespace(value="Destination"),
                    channel=SimpleNamespace(channel_id=-1001),
                ),
            )
        )

        worker_disabled = await module._create_publication_worker(
            cast("Any", loaded_disabled),
            cast("Any", report),
            cast("Any", gateway),
            cast("Any", foundation),
        )
        assert worker_disabled is not None

        # 2. Test when one AI feature is enabled
        mock_provider = SimpleNamespace(
            name="mock-provider",
            enabled=True,
            api_key=SimpleNamespace(environment_variable="MOCK_API_KEY"),
        )
        settings_enabled = SimpleNamespace(
            mongodb=SimpleNamespace(database_name="test"),
            destination_channels=(destination,),
            media=SimpleNamespace(root=cast("Any", "var/media")),
            publishing=publishing,
            features=SimpleNamespace(
                advertisement_detection_enabled=False,
                duplicate_detection_enabled=False,
                ai_scoring_enabled=False,
                ai_categorization_enabled=True,  # enabled!
            ),
            ai=SimpleNamespace(
                queue=SimpleNamespace(worker_poll_seconds=5),
                providers=(mock_provider,),
                routes=(
                    SimpleNamespace(
                        task=AITaskType.CATEGORIZATION,
                        candidates=(
                            SimpleNamespace(
                                provider_name="mock-provider", model_name="mock-model"
                            ),
                        ),
                    ),
                ),
                audit=SimpleNamespace(enabled=False),
            ),
        )
        loaded_enabled = SimpleNamespace(
            settings=settings_enabled,
            secrets=SimpleNamespace(
                get=lambda k: SimpleNamespace(get_secret_value=lambda: "mock-key")
            ),
        )

        worker_enabled = await module._create_publication_worker(
            cast("Any", loaded_enabled),
            cast("Any", report),
            cast("Any", gateway),
            cast("Any", foundation),
        )

        class Runtime(RunApplication):
            async def wait(self) -> None:
                await worker_enabled.wait_ready()
                worker_enabled.mark_operational()
                await asyncio.sleep(0)
                assert Heartbeat.beats == ["starting", "running"]
                raise module.OperationalRuntimeError(
                    task_name=module.TELETHON_DISCONNECT_TASK, clean_disconnect=True
                )

            async def shutdown(self) -> None:
                await super().shutdown()
                worker_task.cancel()
                with pytest.raises(module.TextIngestionCleanupError) as failure:
                    await worker_task
                assert str(failure.value.__cause__) == "synthetic AI close failure"
                raise failure.value

        runtime = Runtime()
        runtime_foundation, sink, _ = setup()
        worker_task = asyncio.create_task(worker_enabled.run())

        def factory() -> module.TextIngestionApplication:
            assert runtime.starts == 0
            return cast("module.TextIngestionApplication", runtime)

        result = await run_operational_runtime(
            factory, Path("dummy.json"), environ={}, logger=runtime_foundation.logger
        )
        assert result is FoundationExitCode.INFRASTRUCTURE_ERROR
        assert runtime.shutdowns == 1
        assert Heartbeat.beats == ["starting", "running", "stopped"]
        assert [event["event_name"] for event in sink.events] == [
            "runtime_cleanup_failed"
        ]

    asyncio.run(scenario())
