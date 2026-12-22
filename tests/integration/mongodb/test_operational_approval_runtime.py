"""MongoDB integration proofs for delivery claims and due-now commands."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any, cast

import pytest
from pymongo import AsyncMongoClient

from telegram_assist_bot.application.publication import PublishResult, PublishStatus
from telegram_assist_bot.application.scheduling import RunDuePublication, RunDueStatus
from telegram_assist_bot.bootstrap.approval_queue import (
    _recover_rejected_documents_in_database,
)
from telegram_assist_bot.domain import ScheduleStatus, publication_identity
from telegram_assist_bot.infrastructure.persistence.mongodb import (
    MongoApprovalPostLoader,
    MongoOperationalApprovalRepository,
    MongoRuntimeHeartbeatRepository,
    MongoScheduleRepository,
    initialize_operational_approval_indexes,
    initialize_publication_indexes,
)
from telegram_assist_bot.workers import ScheduledPublicationWorker

if TYPE_CHECKING:
    from tests.integration.infrastructure.persistence.conftest import MongoTestSettings


def test_delivery_repository_rejects_unbounded_retry_configuration() -> None:
    with pytest.raises(ValueError, match="max_attempts"):
        MongoOperationalApprovalRepository(object(), object(), max_attempts=0)  # type: ignore[arg-type]


def test_runtime_heartbeat_freshness_and_staleness(
    mongodb_test_settings: MongoTestSettings,
) -> None:
    async def scenario() -> None:
        client: AsyncMongoClient[dict[str, object]] = AsyncMongoClient(
            mongodb_test_settings.uri, tz_aware=True
        )
        try:
            collection = client[mongodb_test_settings.database_name][
                "runtime_heartbeats"
            ]
            repository = MongoRuntimeHeartbeatRepository(collection)
            now = datetime(2026, 7, 13, 12, tzinfo=UTC)
            await repository.beat(
                "runtime-safe-id", started_at=now, now=now, status="running"
            )
            assert await repository.is_active(now=now, stale_after_seconds=15)
            assert not await repository.is_active(
                now=now + timedelta(seconds=16), stale_after_seconds=15
            )
            stored = await collection.find_one({"_id": "runtime-safe-id"})
            assert stored is not None
            assert set(stored) == {
                "_id",
                "instance_id",
                "started_at",
                "last_seen_at",
                "status",
            }
            await repository.beat(
                "runtime-safe-id",
                started_at=now,
                now=now + timedelta(seconds=17),
                status="stopped",
            )
            assert not await repository.is_active(
                now=now + timedelta(seconds=17), stale_after_seconds=15
            )
            restarted = now + timedelta(minutes=5)
            await repository.beat(
                "runtime-safe-id",
                started_at=restarted,
                now=restarted,
                status="starting",
            )
            assert not await repository.is_active(now=restarted, stale_after_seconds=15)
            await repository.beat(
                "runtime-safe-id", started_at=restarted, now=restarted, status="running"
            )
            assert await repository.is_active(now=restarted, stale_after_seconds=15)
            assert await collection.count_documents({}) == 1
        finally:
            await client.close()

    asyncio.run(scenario())


def test_ready_delivery_is_claimed_once_and_expired_lease_recovers(
    mongodb_test_settings: MongoTestSettings,
) -> None:
    async def scenario() -> None:
        client: AsyncMongoClient[dict[str, object]] = AsyncMongoClient(
            mongodb_test_settings.uri, tz_aware=True
        )
        try:
            database = client[mongodb_test_settings.database_name]
            preparations = database["content_preparations"]
            deliveries = database["approval_deliveries"]
            await initialize_operational_approval_indexes(deliveries)
            now = datetime(2026, 7, 13, tzinfo=UTC)
            await preparations.insert_one({"_id": "ready-1", "ready_at": now})
            first = MongoOperationalApprovalRepository(preparations, deliveries)
            second = MongoOperationalApprovalRepository(preparations, deliveries)
            assert await first.ensure_delivery("ready-1", ready_at=now)
            claims = await asyncio.gather(
                first.claim_ready(
                    owner="one", now=now, lease_until=now + timedelta(seconds=30)
                ),
                second.claim_ready(
                    owner="two", now=now, lease_until=now + timedelta(seconds=30)
                ),
            )
            assert sum(item is not None for item in claims) == 1
            assert await deliveries.count_documents({"_id": "ready-1"}) == 1
            recovered = await second.claim_ready(
                owner="two",
                now=now + timedelta(seconds=31),
                lease_until=now + timedelta(seconds=61),
            )
            assert recovered is not None
            assert recovered.owner == "two"
            assert await second.is_actionable("ready-1")
            assert await second.release_delivery(
                "ready-1",
                owner="two",
                category="transient",
                next_attempt_at=now + timedelta(seconds=62),
            )
            final = await first.claim_ready(
                owner="one",
                now=now + timedelta(seconds=63),
                lease_until=now + timedelta(seconds=93),
            )
            assert final is not None
            assert await first.complete_delivery("ready-1", owner="one")
            await first.record_destination_status(
                "ready-1",
                -1001,
                status="published",
                version=1,
                at=now + timedelta(seconds=64),
            )
            assert await first.destination_statuses("ready-1") == {-1001: "published"}
            sync = await first.claim_sync(
                owner="sync",
                now=now + timedelta(seconds=64),
                lease_until=now + timedelta(seconds=94),
            )
            assert sync is not None
            assert await first.complete_sync(
                "ready-1", owner="sync", version=sync.version
            )

            await preparations.insert_one({"_id": "bounded", "ready_at": now})
            bounded = MongoOperationalApprovalRepository(
                preparations, deliveries, max_attempts=1
            )
            assert await bounded.ensure_delivery("bounded", ready_at=now)
            bounded_claim = await bounded.claim_ready(
                owner="bounded",
                now=now,
                lease_until=now + timedelta(seconds=30),
            )
            assert bounded_claim is not None
            assert await bounded.release_delivery(
                "bounded",
                owner="bounded",
                category="transient",
                next_attempt_at=now,
                terminal=True,
            )
            assert (
                await bounded.claim_ready(
                    owner="bounded",
                    now=now + timedelta(seconds=31),
                    lease_until=now + timedelta(seconds=61),
                )
                is None
            )
        finally:
            await client.close()

    asyncio.run(scenario())


def test_delivery_claim_order_backoff_permanent_failure_and_explicit_retry(
    mongodb_test_settings: MongoTestSettings,
) -> None:
    async def scenario() -> None:
        client: AsyncMongoClient[dict[str, object]] = AsyncMongoClient(
            mongodb_test_settings.uri, tz_aware=True
        )
        try:
            database = client[mongodb_test_settings.database_name]
            preparations = database["content_preparations"]
            deliveries = database["approval_deliveries"]
            now = datetime(2026, 7, 13, 12, tzinfo=UTC)
            await preparations.insert_many(
                [
                    {"_id": "failing", "ready_at": now},
                    {"_id": "healthy", "ready_at": now + timedelta(microseconds=1)},
                ]
            )
            repository = MongoOperationalApprovalRepository(preparations, deliveries)
            assert await repository.ensure_delivery("failing", ready_at=now)
            assert await repository.ensure_delivery(
                "healthy", ready_at=now + timedelta(microseconds=1)
            )
            first = await repository.claim_ready(
                owner="worker", now=now, lease_until=now + timedelta(seconds=30)
            )
            assert first is not None
            assert first.post_id == "failing"
            await repository.record_administrator_delivery(
                "failing",
                7,
                owner="worker",
                status="retry",
                attempt_count=1,
                delivery_phase="content_message_send",
                next_attempt_at=now + timedelta(seconds=10),
                failure_category="transient",
                failure_type="ApprovalDeliveryTransientError",
            )
            assert await repository.release_delivery(
                "failing",
                owner="worker",
                category="transient",
                next_attempt_at=now + timedelta(seconds=10),
            )
            following = await repository.claim_ready(
                owner="worker",
                now=now + timedelta(seconds=1),
                lease_until=now + timedelta(seconds=31),
            )
            assert following is not None
            assert following.post_id == "healthy"
            assert await repository.complete_delivery("healthy", owner="worker")
            retry = await repository.claim_ready(
                owner="worker",
                now=now + timedelta(seconds=11),
                lease_until=now + timedelta(seconds=41),
            )
            assert retry is not None
            assert retry.post_id == "failing"
            assert retry.administrator_states[0].attempt_count == 1
            assert await repository.release_delivery(
                "failing",
                owner="worker",
                category="delivery_unavailable",
                next_attempt_at=now + timedelta(seconds=11),
                terminal=True,
            )
            assert (
                await repository.claim_ready(
                    owner="worker",
                    now=now + timedelta(minutes=1),
                    lease_until=now + timedelta(minutes=2),
                )
                is None
            )
            assert await repository.retry_delivery(
                "failing", now=now + timedelta(minutes=1)
            )
            assert not await repository.retry_delivery(
                "failing", now=now + timedelta(minutes=1)
            )
            explicit = await repository.claim_ready(
                owner="worker",
                now=now + timedelta(minutes=1),
                lease_until=now + timedelta(minutes=2),
            )
            assert explicit is not None
            assert explicit.post_id == "failing"
        finally:
            await client.close()

    asyncio.run(scenario())


def test_document_media_recovery_is_bounded_dry_run_and_idempotent(
    mongodb_test_settings: MongoTestSettings,
) -> None:
    async def scenario() -> None:
        client: AsyncMongoClient[dict[str, Any]] = AsyncMongoClient(
            mongodb_test_settings.uri, tz_aware=True
        )
        try:
            database = client[mongodb_test_settings.database_name]
            now = datetime(2026, 7, 16, 10, tzinfo=UTC)
            await database["posts"].insert_many(
                [
                    {
                        "_id": "document-rejected",
                        "source_channel_id": -1001,
                        "source_message_id": 11,
                    },
                    {
                        "_id": "photo-rejected",
                        "source_channel_id": -1001,
                        "source_message_id": 12,
                    },
                ]
            )
            await database["media_items"].insert_many(
                [
                    {
                        "_id": "media-document",
                        "source_channel_id": -1001,
                        "source_message_id": 11,
                        "media_type": "Document",
                    },
                    {
                        "_id": "media-photo",
                        "source_channel_id": -1001,
                        "source_message_id": 12,
                        "media_type": "Photo",
                    },
                ]
            )
            failed_state = {
                "status": "permanent_failed",
                "attempt_count": 3,
                "next_attempt_at": None,
                "delivery_phase": "content_message_send",
                "failure_category": "media_rejected",
                "failure_type": "ApprovalMediaRejectedError",
            }
            await database["approval_deliveries"].insert_many(
                [
                    {
                        "_id": "document-rejected",
                        "status": "permanent_failed",
                        "created_at": now,
                        "administrator_deliveries": {
                            "7": failed_state,
                            "8": {"status": "completed", "attempt_count": 0},
                        },
                    },
                    {
                        "_id": "photo-rejected",
                        "status": "permanent_failed",
                        "created_at": now,
                        "administrator_deliveries": {"7": failed_state},
                    },
                ]
            )

            dry_run = await _recover_rejected_documents_in_database(
                database,
                approval_post_id="document-rejected",
                started_at=None,
                ended_at=None,
                dry_run=True,
                limit=1,
                now=now + timedelta(minutes=1),
            )
            assert dry_run.matching_post_ids == ("document-rejected",)
            assert dry_run.requeued_post_ids == ()
            unchanged = await database["approval_deliveries"].find_one(
                {"_id": "document-rejected"}
            )
            assert unchanged is not None
            assert unchanged["status"] == "permanent_failed"

            recovered = await _recover_rejected_documents_in_database(
                database,
                approval_post_id=None,
                started_at=now - timedelta(minutes=1),
                ended_at=now + timedelta(minutes=1),
                dry_run=False,
                limit=1,
                now=now + timedelta(minutes=1),
            )
            assert recovered.matching_post_ids == ("document-rejected",)
            assert recovered.requeued_post_ids == ("document-rejected",)
            stored = await database["approval_deliveries"].find_one(
                {"_id": "document-rejected"}
            )
            assert stored is not None
            assert stored["status"] == "retry"
            assert stored["administrator_deliveries"]["7"]["status"] == "retry"
            assert stored["administrator_deliveries"]["7"]["attempt_count"] == 0
            assert stored["administrator_deliveries"]["8"]["status"] == "completed"
            photo = await database["approval_deliveries"].find_one(
                {"_id": "photo-rejected"}
            )
            assert photo is not None
            assert photo["status"] == "permanent_failed"

            repeated = await _recover_rejected_documents_in_database(
                database,
                approval_post_id="document-rejected",
                started_at=None,
                ended_at=None,
                dry_run=False,
                limit=1,
                now=now + timedelta(minutes=2),
            )
            assert repeated == type(repeated)((), ())
        finally:
            await client.close()

    asyncio.run(scenario())


def test_approval_loader_preserves_prepared_persian_entities_and_media(
    mongodb_test_settings: MongoTestSettings,
) -> None:
    async def scenario() -> None:
        client: AsyncMongoClient[dict[str, object]] = AsyncMongoClient(
            mongodb_test_settings.uri, tz_aware=True
        )
        try:
            database = client[mongodb_test_settings.database_name]
            now = datetime(2026, 7, 13, tzinfo=UTC)
            await database["posts"].insert_one(
                {
                    "_id": "prepared-1",
                    "source_channel_id": -2001,
                    "source_message_id": 10,
                    "source_channel_display_name": "منبع فارسی",
                    "source_channel_username": "source",
                    "source_published_at": now - timedelta(hours=1),
                    "original_content": {
                        "text": "متن اصلی",
                        "caption": None,
                        "text_entities": [],
                        "caption_entities": [],
                    },
                }
            )
            await database["content_preparations"].insert_one(
                {
                    "_id": "prepared-1",
                    "ready_at": now,
                    "category_result": {"category_id": "خبر"},
                    "duplicate_result": {"is_duplicate": False},
                    "artifacts": {
                        "dest": {
                            "text": "سلام\nایران 🇮🇷",  # noqa: RUF001
                            "entities": [
                                {
                                    "offset": 0,
                                    "length": 4,
                                    "entity_type": "bold",
                                    "custom_emoji_id": None,
                                }
                            ],
                        }
                    },
                }
            )
            await database["media_items"].insert_one(
                {
                    "_id": "media-1",
                    "source_channel_id": -2001,
                    "source_message_id": 10,
                    "item_index": 0,
                    "storage_path": "post/photo.jpg",
                    "media_type": "photo",
                    "cleaned_at": None,
                }
            )
            loader = MongoApprovalPostLoader(
                database["posts"],
                database["content_preparations"],
                database["media_items"],
                database["media_groups"],
                destination_names=("dest",),
            )
            loaded = await loader.load("prepared-1")
            assert loaded.content.text == "سلام\nایران 🇮🇷"  # noqa: RUF001
            assert loaded.content.text_entities[0].entity_type == "bold"
            assert loaded.content.media_paths == ("post/photo.jpg",)
            assert loaded.category == "خبر"
            assert loaded.duplicate == "خیر"
            assert loaded.source_message_id == 10
            assert loaded.source_published_at == now - timedelta(hours=1)
            assert loaded.content_type == "photo"
            assert loaded.media_count == 1
        finally:
            await client.close()

    asyncio.run(scenario())


def test_immediate_command_is_unique_due_now_and_does_not_advance_schedule_queue(
    mongodb_test_settings: MongoTestSettings,
) -> None:
    async def scenario() -> None:
        client: AsyncMongoClient[dict[str, object]] = AsyncMongoClient(
            mongodb_test_settings.uri, tz_aware=True
        )
        try:
            database = client[mongodb_test_settings.database_name]
            publications = database["publications"]
            schedules = database["scheduled_publications"]
            queues = database["schedule_queues"]
            await initialize_publication_indexes(publications, schedules, queues)
            repository = MongoScheduleRepository(schedules, queues)
            now = datetime(2026, 7, 13, tzinfo=UTC)
            identity = publication_identity("post-1", -1001, "immediate")
            results = await asyncio.gather(
                *(
                    repository.reserve_immediate(
                        job_id=identity,
                        post_id="post-1",
                        destination_id=-1001,
                        now=now,
                    )
                    for _ in range(8)
                )
            )
            assert sum(item.created for item in results) == 1
            assert results[0].job.due_at == now
            assert results[0].job.action == "immediate"
            assert await queues.count_documents({}) == 0
            claimed = await repository.claim_due(
                owner="runtime-after-restart",
                now=now,
                lease_until=now + timedelta(seconds=30),
                action="immediate",
            )
            assert claimed is not None
            assert claimed.job_id == identity
            assert (
                await repository.claim_due(
                    owner="competing-runtime",
                    now=now,
                    lease_until=now + timedelta(seconds=30),
                    action="immediate",
                )
                is None
            )
            assert await repository.complete(
                identity, owner="runtime-after-restart", at=now
            )
            assert (
                await repository.claim_due(
                    owner="runtime-after-restart",
                    now=now + timedelta(seconds=31),
                    lease_until=now + timedelta(seconds=61),
                    action="immediate",
                )
                is None
            )
        finally:
            await client.close()

    asyncio.run(scenario())


def test_future_scheduled_job_is_not_claimed_early_and_due_job_is_claimed_once(
    mongodb_test_settings: MongoTestSettings,
) -> None:
    async def scenario() -> None:
        client: AsyncMongoClient[dict[str, object]] = AsyncMongoClient(
            mongodb_test_settings.uri, tz_aware=True
        )
        try:
            database = client[mongodb_test_settings.database_name]
            schedules = database["scheduled_publications"]
            queues = database["schedule_queues"]
            await initialize_publication_indexes(
                database["publications"], schedules, queues
            )
            repository = MongoScheduleRepository(schedules, queues)
            now = datetime(2026, 7, 13, 12, tzinfo=UTC)
            reservation = await repository.reserve(
                job_id="future-scheduled",
                post_id="post-future",
                destination_id=-1001,
                now=now,
                interval=timedelta(minutes=5),
            )
            assert reservation.job.due_at == now + timedelta(minutes=5)
            assert (
                await repository.claim_due(
                    owner="runtime",
                    now=now + timedelta(minutes=4, seconds=59),
                    lease_until=now + timedelta(minutes=6),
                    action="scheduled",
                )
                is None
            )
            claims = await asyncio.gather(
                repository.claim_due(
                    owner="runtime-one",
                    now=reservation.job.due_at,
                    lease_until=reservation.job.due_at + timedelta(seconds=30),
                    action="scheduled",
                ),
                repository.claim_due(
                    owner="runtime-two",
                    now=reservation.job.due_at,
                    lease_until=reservation.job.due_at + timedelta(seconds=30),
                    action="scheduled",
                ),
            )
            assert sum(item is not None for item in claims) == 1
        finally:
            await client.close()

    asyncio.run(scenario())


def test_ambiguous_immediate_job_persists_safe_details_and_is_not_reclaimed(
    mongodb_test_settings: MongoTestSettings,
) -> None:
    async def scenario() -> None:
        client: AsyncMongoClient[dict[str, object]] = AsyncMongoClient(
            mongodb_test_settings.uri, tz_aware=True
        )
        try:
            database = client[mongodb_test_settings.database_name]
            schedules = database["scheduled_publications"]
            queues = database["schedule_queues"]
            await initialize_publication_indexes(
                database["publications"], schedules, queues
            )
            repository = MongoScheduleRepository(schedules, queues)
            now = datetime(2026, 7, 13, 12, tzinfo=UTC)
            identity = publication_identity("ambiguous-post", -1001, "immediate")
            await repository.reserve_immediate(
                job_id=identity,
                post_id="ambiguous-post",
                destination_id=-1001,
                now=now,
            )
            claimed = await repository.claim_due(
                owner="runtime",
                now=now,
                lease_until=now + timedelta(seconds=30),
                action="immediate",
            )
            assert claimed is not None
            assert await repository.fail(
                identity,
                owner="runtime",
                category="ambiguous",
                failure_type="PublisherError",
            )
            stored = await repository.get(identity)
            assert stored is not None
            assert stored.status is ScheduleStatus.OUTCOME_UNKNOWN
            assert stored.last_error_category == "ambiguous"
            assert stored.last_failure_type == "PublisherError"
            assert (
                await repository.claim_due(
                    owner="runtime-after-restart",
                    now=now + timedelta(days=1),
                    lease_until=now + timedelta(days=1, seconds=30),
                    action="immediate",
                )
                is None
            )
        finally:
            await client.close()

    asyncio.run(scenario())


def test_runtime_poll_claims_new_immediate_job_within_one_second_and_restart_is_idle(
    mongodb_test_settings: MongoTestSettings,
) -> None:
    async def scenario() -> None:
        client: AsyncMongoClient[dict[str, object]] = AsyncMongoClient(
            mongodb_test_settings.uri, tz_aware=True
        )
        try:
            database = client[mongodb_test_settings.database_name]
            schedules = database["scheduled_publications"]
            queues = database["schedule_queues"]
            await initialize_publication_indexes(
                database["publications"], schedules, queues
            )
            repository = MongoScheduleRepository(schedules, queues)
            published = asyncio.Event()
            publication_count = 0

            async def build(_post_id: str, _destination_id: int) -> object:
                return object()

            async def publish(_request: object) -> PublishResult:
                nonlocal publication_count
                publication_count += 1
                published.set()
                return PublishResult(PublishStatus.SUCCEEDED)

            def use_case(owner: str) -> RunDuePublication:
                return RunDuePublication(
                    cast("Any", repository),
                    owner=owner,
                    clock=lambda: datetime.now(UTC),
                    lease_seconds=30,
                    max_attempts=3,
                    retry_delay_seconds=1,
                    action="immediate",
                    build_request=cast("Any", build),
                    publish=cast("Any", publish),
                )

            worker = ScheduledPublicationWorker(
                use_case("runtime-one").execute_once, poll_seconds=0.1
            )
            task = asyncio.create_task(worker.run())
            await asyncio.sleep(0)
            started = asyncio.get_running_loop().time()
            identity = publication_identity("post-latency", -1001, "immediate")
            await repository.reserve_immediate(
                job_id=identity,
                post_id="post-latency",
                destination_id=-1001,
                now=datetime.now(UTC),
            )
            await asyncio.wait_for(published.wait(), timeout=1)
            stored = await repository.get(identity)
            while stored is not None and stored.status is not ScheduleStatus.COMPLETED:
                if asyncio.get_running_loop().time() - started >= 1:
                    break
                await asyncio.sleep(0.01)
                stored = await repository.get(identity)
            elapsed = asyncio.get_running_loop().time() - started
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

            assert elapsed < 1
            assert publication_count == 1
            assert stored is not None
            assert stored.status is ScheduleStatus.COMPLETED
            assert (
                await use_case("runtime-after-restart").execute_once()
                is RunDueStatus.IDLE
            )
            assert publication_count == 1
        finally:
            await client.close()

    asyncio.run(scenario())
