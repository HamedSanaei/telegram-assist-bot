# نقشه کد

## وضعیت

T001 پایهٔ قابل نصب و Quality Gateها را ایجاد کرد، T002 سامانهٔ typed و
immutable Configuration را افزود و T003 مدل خالص Post و چرخهٔ عمر حداقلی آن را
پیاده کرد. T004 اکنون Port مستقل Post و Adapter async MongoDB با Persistence
یکتا، TTL و Transition اتمیک را فراهم کرده است. T005 نیز taxonomy خطا، context
هم‌زمان، redaction، Logging ساختاریافته و Retry محدود را به Foundation افزود.
T006 نیز Composition Root، CLI و lifecycle واقعی Config/Logging/MongoDB را با
readiness و shutdown امن متصل کرده است. Milestone 1 (T007–T012) اکنون login و
Session محافظت‌شده، validation حساب/کانال، crawl روز جاری، Listener زنده، مسیر
واحد ingest/claim اتمیک و restart recovery را فراهم می‌کند. Milestone 2
15: محتوای مستقل مقصد، دسته‌بندی پایه و pipeline قابل‌بازیابی را افزوده است.
16: Milestone 3 تعامل Bot API/Approval و Milestone 4 انتشار User API را کامل نمودند.
17: Milestone 5 (T034–T046) ساختار کامل AI، زیرساخت چند Provider/Model، Queue، Retry/Fallback، Cache/Metrics و ۴ Feature اصلی (تبلیغات، دپلیکیت سمانتیک، دسته‌بندی و scoring) را به همراه تست‌های Contract و Integration تثبیت کرد.

## ساختار فعلی

```text
.
├── .github/workflows/quality.yml
├── .editorconfig
├── .gitattributes
├── .gitignore
├── .secrets.baseline
├── README.md
├── config/configuration.example.json
├── pyproject.toml
├── uv.lock
├── scripts/
│   ├── __init__.py
│   ├── check_distribution.py
│   └── check_text_integrity.py
├── src/telegram_assist_bot/
│   ├── __init__.py
│   ├── __main__.py
│   ├── py.typed
│   ├── domain/
│   │   ├── __init__.py
│   │   ├── ai_job.py
│   │   ├── advertisements/
│   │   │   ├── __init__.py
│   │   │   └── campaign.py
│   │   └── posts/
│   │       ├── __init__.py
│   │       ├── entities.py
│   │       ├── errors.py
│   │       ├── models.py
│   │       └── status.py
│   ├── application/
│   │   ├── config/
│   │   │   └── advertisements.py
│   │   ├── ai/
│   │   │   ├── __init__.py
│   │   │   ├── claim_ai_job.py
│   │   │   ├── contracts.py
│   │   │   ├── enqueue_ai_job.py
│   │   │   ├── exceptions.py
│   │   │   ├── prompt_registry.py
│   │   │   ├── response_normalizer.py
│   │   │   ├── response_parser.py
│   │   │   ├── response_validator.py
│   │   │   ├── retry.py
│   │   │   ├── routing.py
│   │   │   ├── schemas.py
│   │   │   ├── task_handlers/
│   │   │   │   └── categorization.py
│   │   │   ├── use_cases/
│   │   │   │   ├── __init__.py
│   │   │   │   └── execute_ai_with_fallback.py
│   │   │   └── prompts/
│   │   │       ├── advertisement_detection.txt
│   │   │       ├── categorization.txt
│   │   │       ├── scoring.txt
│   │   │       └── semantic_duplicate.txt
│   │   ├── authenticate_telegram_session.py
│   │   ├── use_cases/
│   │   │   └── categorize_with_ai.py
│   │   ├── validate_telegram_session.py
│   │   ├── crawl_today_text_posts.py
│   │   ├── handle_live_message.py
│   │   ├── ingest_post_idempotently.py
│   │   ├── text_ingestion.py
│   │   └── ports/
│   │       ├── __init__.py
│   │       ├── ai_job_repository.py
│   │       ├── ai_provider.py
│   │       ├── clock.py
│   │       ├── post_repository.py
│   │       └── telegram_source_gateway.py
│   ├── infrastructure/
│   │   ├── __init__.py
│   │   ├── ai/
│   │   │   ├── __init__.py
│   │   │   ├── deepseek.py
│   │   │   └── z_ai.py
│   │   ├── mongodb/
│   │   │   ├── __init__.py
│   │   │   └── ai_job_repository.py
│   │   ├── persistence/
│   │       ├── __init__.py
│   │       └── mongodb/
│   │           ├── __init__.py
│   │           ├── client.py
│   │           ├── errors.py
│   │           ├── indexes.py
│   │           ├── post_mapper.py
│   │           └── post_repository.py
│   │   └── telegram/user/
│   │       ├── session_adapter.py
│   │       ├── message_mapper.py
│   │       ├── history_adapter.py
│   │       ├── live_adapter.py
│   │       └── text_ingestion_gateway.py
│   ├── presentation/__init__.py
│   ├── workers/
│   │   ├── crawl_once.py
│   │   └── live_text_listener.py
│   ├── shared/
│   │   ├── __init__.py
│   │   ├── errors.py
│   │   ├── observability/
│   │   │   ├── __init__.py
│   │   │   ├── context.py
│   │   │   ├── logging.py
│   │   │   └── redaction.py
│   │   ├── retry/
│   │   │   ├── __init__.py
│   │   │   ├── executor.py
│   │   │   └── policy.py
│   │   └── config/
│   │       ├── __init__.py
│   │       ├── errors.py
│   │       ├── loader.py
│   │       └── models.py
│   └── bootstrap/
│       ├── __init__.py
│       ├── cli.py
│       ├── runtime.py
│       ├── telegram_login.py
│       ├── telegram_validation.py
│       └── text_ingestion.py
└── tests/
    ├── integration/
    │   ├── conftest.py
    │   ├── test_foundation_startup.py
    │   └── infrastructure/persistence/
    │       ├── conftest.py
    │       └── test_mongodb_post_repository.py
    ├── unit/
    │   ├── test_bootstrap.py
    │   ├── application/ports/test_post_repository_contract.py
    │   ├── domain/posts/
    │   │   ├── test_domain_architecture_policy.py
    │   │   ├── test_post_expiration.py
    │   │   ├── test_post_identity.py
    │   │   ├── test_post_lifecycle.py
    │   │   └── test_telegram_entity.py
    │   ├── infrastructure/persistence/
    │   │   ├── test_mongodb_post_repository_unit.py
    │   │   └── test_post_mapper.py
    │   ├── shared/config/
    │   │   ├── conftest.py
    │   │   ├── test_loader.py
    │   │   ├── test_secret_resolution.py
    │   │   └── test_validation.py
    │   ├── shared/observability/
    │   │   ├── test_redaction.py
    │   │   └── test_structured_logging.py
    │   ├── shared/retry/
    │   │   ├── test_executor.py
    │   │   └── test_policy.py
    │   ├── shared/test_foundation_architecture_policy.py
    │   ├── test_package_import.py
    │   ├── test_repository_policy.py
    │   └── test_text_integrity.py
    ├── contract/telegram/
    ├── e2e/test_text_ingestion_restart.py
    └── fixtures/persian_utf8.json
```

اسناد حافظهٔ پروژه در `docs/` و مشخصات Taskها در `docs/tasks/` قرار دارند.

## Package و مرزها

| مسیر | مسئولیت فعلی |
|---|---|
| `src/telegram_assist_bot/__init__.py` | metadata عمومی Package و نسخه `0.1.0` |
| `src/telegram_assist_bot/__main__.py` | Entry point بدون side effect برای `python -m telegram_assist_bot` |
| `bootstrap/cli.py` | parsing امن `--config`، commandهای runtime/approval و inspection/cancellation صریح صف، و exit codeهای پایدار |
| `bootstrap/runtime.py` | Composition Root concrete، lifecycle async، readiness، eventهای audit و ownership/cleanup دقیق Mongo client؛ exit code پایدار `4`، classification خطای Startup دائمی/گذرا و event واحد `startup_failed_permanently`/`startup_failed_transient` |
| `bootstrap/telegram_login.py` | Composition Root ورود صریح و prompt امن بدون Secret در CLI/log |
| `bootstrap/telegram_validation.py` | اتصال validation غیرتعاملی Session/Premium/channel به Startup |
| `bootstrap/text_ingestion.py` | orchestration یک Session؛ retry محدود validation/open، stop event، supervision taskهای حیاتی، heartbeat/publication/live پیش از crawl background و shutdown معکوس |
| `bootstrap/runtime_recovery.py` | Runtime-only lifecycle recovery, bounded backoff delays, safe recovery events and operator signal handling |
| `bootstrap/approval_bot.py` | long polling، delivery/sync/reconciliation worker، `/start`، callback و cleanup دقیق Bot/MongoDB |
| `container_entrypoint.py` | Entry point container؛ نگاشت exit code دائمی `4` به توقف تمیز بدون restart و event `container_terminal_startup_failure` |
| `bootstrap/publication_queue.py` | projection امن و read-only صف، لغو صریح، و recovery دقیق dry-run/clear/requeue برای failure اثبات‌شدهٔ pre-send همراه با درخواست sync صفحه‌کلید، بدون Telegram Session |
| `bootstrap/approval_queue.py` | projection امن صف approval، retry صریح و recovery محدود/dry-run فقط برای Documentهای `media_rejected` بدون reset مدیران موفق |
| `application/operational_approval.py` | delivery content-first و recovery هر مدیر؛ callback-to-command با لغو idempotent terminal failure، جبران CAS ناموفق و sync canonical بدون Telegram SDK؛ `ApprovalOutboxReconciliationLoop` برای backfill محدود و watermark-محور آماده‌های legacy |
| `application/ports/operational_approval.py` | DTO/Portهای outbox approval، `ReadyApprovalOutbox`، نتیجهٔ batch reconciliation و loader محتوای آماده |
| `application/ports/native_scheduling.py` | DTO، state و Portهای command/receipt/lease و gateway زمان‌بندی بومی |
| `application/native_scheduling.py` | claim، Slot پنج‌دقیقه‌ای، cancellation و reconciliation بومی restart-safe |
| `presentation/bot/runtime_handlers.py` | handlerهای SDK-independent برای `/start` و callback عملیاتی |
| `infrastructure/persistence/mongodb/operational_approval_repository.py` | claim ارزان و ایندکس‌شدهٔ فقط `approval_deliveries`، `ensure_delivery` idempotent، reconciliation محدود watermark-محور، وضعیت retry/permanent هر مدیر، heartbeat Runtime، status/due/sync outbox و loader تأیید |
| `bootstrap/media_cleanup.py` | Composition Root مشترک cleanup یک‌مرحله‌ای و Worker دوره‌ای با Config/Logging/lifecycle موجود |
| `bootstrap/scheduling.py` | Composition Root legacy؛ CLI عمومی آن پیش از Session fail-closed است |
| `bootstrap/__init__.py` | API عمومی Composition Root و CLI بدون اجرای Startup هنگام import |
| `domain/posts/models.py` | `PostId`، هویت منبع، محتوای اصلی، دکمهٔ URL قابل‌انتقال و aggregate frozen `Post` با انقضای ۱۴روزه |
| `domain/posts/entities.py` | Entity مستقل از SDK با مختصات UTF-16 و metadata محدود Custom Emoji |
| `domain/posts/status.py` | Enumها، جدول immutable Transition و history recordهای UTC |
| `domain/posts/errors.py` | Exceptionهای Domain برای invariant، زمان، transition، version و تغییر محتوای اصلی |
| `domain/ai_job.py` | مدل دامنه صف کارهای AI شامل وضعیت‌ها، مهلت اجاره (lease)، کنترل همروندی خوش‌بینانه و اعتبارسنجی |
| `domain/advertisement.py` | نتیجهٔ استاندارد تشخیص تبلیغ، چهار سیاست شکست مصوب و state مستقل پردازش تبلیغات |
| `domain/ai/provider_health.py` | وضعیت مستقل Provider/Model، Reservationهای چندگانه، پنجره ثابت درخواست و ماشین Closed/Open/HalfOpen |
| `domain/posts/__init__.py` | API عمومی و مستند قرارداد Post Domain |
| `domain/media/` | هویت و metadata immutable فایل Media بدون وابستگی به Filesystem/Telegram |
| `domain/duplicates/` | نتیجهٔ exact سازگار و نتیجه/state/policy نسخه‌دار semantic با similarity و confidence مستقل |
| `domain/categories/` | هویت دسته و نتیجهٔ auditپذیر دسته‌بندی پایه/دستی |
| `domain/publication.py` و `domain/scheduling.py` | stateهای Publication/Schedule، identity نسخه‌دار، receipt، retraction، lease، failure و audit due |
| `application/ports/post_repository.py` | insert یکتا با canonical ID/Conflict، claim اتمیک مرحلهٔ بعد، read/list و CAS مستقل از driver |
| `application/ports/telegram_source_gateway.py` | DTO، Port، result و errorهای application-owned برای auth، validation، History و subscription |
| `application/ports/media.py` | Portهای Stream/Storage/Persistence و DTOهای Media، Album، duplicate، category، artifact و readiness |
| `application/ports/publication.py` و `scheduling.py` | Portهای Publisher، deletion gateway، payload loader، claim Publication، certainty مرز send و صف پایدار |
| `application/ports/ai_job_repository.py` | قرارداد درگاه پایدار صف کارهای هوش مصنوعی |
| `application/ports/ai_provider.py` | درگاه کلاینت AI جهت برقراری تماس با مدل‌های مختلف و دریافت raw envelope |
| `application/ports/provider_state_repository.py` | Port رزرو اتمیک ظرفیت و ثبت outcome تایپ‌شدهٔ Provider/Model |
| `application/ports/ai_cache_repository.py` | قرارداد Cache نسخه‌دار، lookup معتبر و first-valid-write-wins مستقل از MongoDB |
| `application/ports/ai_audit_repository.py` | قرارداد eventهای immutable، sanitized و idempotent اجرای AI |
| `application/ports/post_repository.py` | Port و درخواست‌های CAS افزایشی نتیجه/شکست تبلیغات و Duplicate معنایی در کنار قراردادهای پایدار Post |
| `application/ports/provider_metrics_repository.py` | delta و snapshot آمار تجمعی مستقل هر Provider/Model |
| `application/publication/` | انتشار idempotent متن/Media/Album و حذف receipt-backed با retry محدود و `OutcomeUnknown` |
| `application/scheduling/` | رزرو Slot، اجرای Job due و لغو policyدار |
| `application/authenticate_telegram_session.py` | reuse Session معتبر و flow کد/2FA فقط با ورودی تعاملی تزریق‌شده |
| `application/validate_telegram_session.py` | تجمیع Premium، resolve canonical channel و access/permission issueها |
| `application/crawl_today_text_posts.py` | محاسبه بازهٔ نیمه‌باز روز محلی با Clock، pagination محدود و ingest متن/Caption |
| `application/handle_live_message.py` | فیلتر و ingest مشترک رویداد زنده بدون payload logging |
| `application/ingest_post_idempotently.py` | تنها write path Crawl/Listener؛ Created/AlreadyExists/Conflict و claim اتمیک |
| `application/download_post_media.py` | دانلود stream محدود، ثبت metadata و بازیابی file-commit/database-failure |
| `application/cleanup_expired_media.py` | پاک‌سازی batchدار، retry محدود per-candidate، recheck reference بلافاصله پیش از حذف و متریک افزودنی `reference_deferred` |
| `application/assemble_media_group.py` | ثبت arrival پیش از دانلود، عضوگیری replay-safe و quiet/max deadline پایدار Album |
| `application/text_normalization.py` و `detect_exact_duplicate.py` | normalization حداقلی نسخه ۱ و hash قطعی نسخه ۱ در پنجرهٔ دقیق ۱۴روزه |
| `application/content/` و `prepare_destination_content.py` | تبدیل خالص مقصد با edit span و rebasing Entityهای UTF-16؛ policy نسخه ۱ |
| `application/categorize_post.py` | precedence دستی، keyword قطعی و default منبع؛ policy نسخه ۱ |
| `application/prepare_post_pipeline.py` | resume مرحله‌ای از MongoDB، artifact مستقل مقصد و readiness اتمیک |
| `application/runtime_ingestion.py` | مسیر مشترک History/Live؛ observation پیش‌دانلود، claim/lease و anchor canonical Album، isolation خطای هر گروه و preparation idempotent |
| `application/ai/contracts.py` | قراردادهای عمومی AI شامل `AITaskType` و `AIResult` |
| `application/ai/schemas.py` | انتیتی‌ها و اعتبارسنجی ورودی/خروجی‌های AI |
| `application/ai/exceptions.py` | طبقه‌بندی و استثناهای پارس و اعتبارسنجی پاسخ هوش مصنوعی |
| `application/ai/response_parser.py` | پارسر پاسخ ارائه‌دهنده‌های هوش مصنوعی با پشتیبانی از حداکثر یک دور اصلاح (Repair) قطعی و اعتبارسنجی عمق JSON |
| `application/ai/response_validator.py` | اعتبارسنجی پاسخ هوش مصنوعی بر اساس Pydantic با حالت سخت‌گیرانه (Strict) و ممانعت از فیلدهای ناشناخته (extra=forbid) |
| `application/ai/response_normalizer.py` | یکسان‌ساز نتایج ارائه‌دهنده‌های متفاوت تلقیح شده در AIResult استاندارد |
| `application/ai/enqueue_ai_job.py` | Use Case برای درج idempotent کارها با کلید یکتا و سطح اولویت |
| `application/ai/claim_ai_job.py` | Use Case برای دریافت و رزرو اتمیک کارهای due بر اساس اولویت و مهلت اجاره |
| `application/ai/routing.py` | انتخاب و رتبه‌بندی قطعی کاندیداهای کارهای AI بر اساس نوع وظیفه و اولویت |
| `application/ai/retry.py` | اجرای نامتقارن و بازآزمایی خطاهای گذرا با Backoff و Jitter روی مدل‌های هوش مصنوعی |
| `application/ai/provider_guard.py` | Guard هر تلاش خارجی با policy صریح، Reservation پایدار، outcome امن و nearest eligibility |
| `application/ai/cache_key.py` | canonical JSON UTF-8، hash رمزنگاری‌شده و هویت Cache نسخه‌دار بدون Provider/Model |
| `application/ai/use_cases/execute_ai_with_fallback.py` | ارکستراتور انتخاب، Retry/Fallback و Guard با bypass کامل Provider روی Cache hit و side effectهای امن Audit/Metrics |
| `application/detect_advertisement.py` | enqueue یکتای `advertisement_detection` با رعایت هم‌زمان flag سراسری/per-source و حفظ متن اصلی |
| `application/ai/task_handlers/advertisement_detection.py` | اعمال idempotent نتیجه یا شکست نهایی AIJob روی Post با CAS، audit امن و handoff تایپ‌شده بررسی دستی |
| `application/detect_semantic_duplicate.py` | short-circuit exact، query نامزد ۱۴روزه و enqueue یکتای یک AIJob semantic با context بدون شناسه داخلی |
| `application/ports/semantic_duplicate_candidates.py` | projection application-owned نامزدها و Port query با Clock ثابت |
| `application/ai/task_handlers/semantic_duplicate.py` | validation آستانه، انتخاب قطعی بیشترین similarity و اعمال result/failure با CAS و Audit امن |
| `infrastructure/mongodb/ai_job_repository.py` | پیاده‌سازی مخزن کارهای هوش مصنوعی با به روزرسانی اتمیک و همروند دیتابیس و تعیین ایندکس‌ها |
| `infrastructure/mongodb/provider_state_repository.py` | Adapter اتمیک MongoDB برای ظرفیت، پنجره درخواست، Cooldown، Circuit و Reservationهای بدون TTL |
| `infrastructure/mongodb/ai_cache_repository.py` | Cache disposable با unique identity، TTL، expiry صریح و write اتمیک |
| `infrastructure/mongodb/ai_audit_repository.py` | Audit append-only با event ID یکتا، indexهای query و retention اختیاری |
| `infrastructure/mongodb/provider_metrics_repository.py` | increment اتمیک شمارنده‌ها، tokenها و مجموع/sample latency بدون average mutable |
| `infrastructure/ai/z_ai.py` | آداپتور تک-Attempt ارائه‌دهنده z-ai با مدل glm-4.7-flash، رد هدایت مجدد و Base URL غیراستاندارد، و طبقه‌بندی و پاک‌سازی خطاها |
| `infrastructure/ai/deepseek.py` | آداپتور تک-Attempt DeepSeek برای Modelهای allowlisted v4، با capability ثابت، host/redirect allowlist، سقف پاسخ و خطاهای redacted؛ بدون Retry/Fallback و بدون اتصال Runtime |
| `application/ai/prompt_registry.py` | رجیستری پرامپت‌ها با محاسبه هش قطعی و بارگذاری قالب‌ها |
| `application/ports/__init__.py` | API عمومی Port و قراردادهای Persistence پست |
| `infrastructure/persistence/mongodb/client.py` | ساخت `AsyncMongoClient` از Config/Secret، timeout محدود، Stable API و بررسی حداقل MongoDB 7.0؛ دسترسی به collection پایدار `posts` |
| `infrastructure/persistence/mongodb/indexes.py` | Indexهای source identity، TTL و scan قطعی پنجره semantic با validation تکرارشونده و fail-fast |
| `infrastructure/persistence/mongodb/semantic_duplicate_candidates.py` | query حداقلی MongoDB برای نامزدهای معتبر ۱۴روزه با ترتیب قطعی |
| `infrastructure/persistence/mongodb/post_mapper.py` | Schema `1`، round-trip Domain/UTC/Entity/URL-button و state/result تبلیغ و semantic با default امن legacy |
| `infrastructure/persistence/mongodb/post_repository.py` | insert/duplicate/canonical conflict، claim مرحله بعد و CAS اتمیک lifecycle/پردازش تبلیغ و semantic |
| `infrastructure/persistence/mongodb/content_repository.py` | expiration مستقل و legacy-safe Media، index نسخه‌دار (شامل `ix_content_preparation_readiness_v1` روی `(ready_at, _id)`)، انتخاب candidate دو‌کلاسی و منصفانه (فیلترهای `never_attempted_candidate_filter` / `due_retry_candidate_filter` و index `ix_media_cleanup_fairness_v4`)‌، بازگرداندن timestamp آماده‌شدن canonical از `mark_preparation_ready`، آزادسازی مرجع Approval منقضی و recheck consumerهای پایدار و state آماده‌سازی/Album |
| `infrastructure/persistence/mongodb/publication_repository.py` | unique index، claim/lease اتمیک Publication، retraction و Schedule، cancel/recompact |
| `infrastructure/persistence/mongodb/native_schedule_repository.py` | outbox مستقل native schedule، receipt ID، request boundary و lease مقصد |
| `infrastructure/persistence/mongodb/publication_payload_loader.py` | بازسازی payload آمادهٔ متن/Media/Album، metadata اختیاری `text_url` و ردیف‌های دکمهٔ URL بدون binary در MongoDB |
| `infrastructure/media/local_storage.py` | ذخیره خصوصی content-addressed با stream/hash/size، temp یکتا و rename اتمیک |
| `workers/media_cleanup.py` | محرک one-shot و loop دوره‌ای cancellation-safe؛ هر wake-up حداکثر `max_batches_per_cycle` batch محدود و MongoDB-backed را drain می‌کند و بین batchها yield و stop-event را بررسی می‌کند |
| `infrastructure/telegram/user/media_adapter.py` | resolve reference و stream فقط Photo/Document concrete تلگرام، با رد امن WebPage/Media نامعتبر |
| `infrastructure/telegram/user/session_adapter.py` | Adapter Telethon برای Session lock/path/permission، login، Premium، channel access، auto-reconnect محدود و await کردن disconnect نهایی همان client مالک |
| `infrastructure/telegram/user/message_mapper.py` | mapping بدون normalization متن/Caption/Entityهای UTF-16، دکمه‌های `KeyboardButtonUrl` و نگه‌داشتن WebPage preview به‌صورت متن عادی |
| `infrastructure/telegram/user/history_adapter.py` | pagination و query bounded History بدون token SDK در Application |
| `infrastructure/telegram/user/live_adapter.py` | subscription bounded، backpressure، خطای mapping امن per-message و unsubscribe cancellation-safe |
| `infrastructure/telegram/user/text_ingestion_gateway.py` | facade یک client برای validation، History، Listener، MediaSource و lifetime signal همان client |
| `infrastructure/telegram/media_serializer.py` | upload مشترک immediate/native با filename امن، InputMedia نوع‌صحیح و Album مرتب |
| `infrastructure/telegram/url_button_fallback.py` | تبدیل bounded ردیف‌های URL منبع به خطوط متنی مرتب برای محدودیت keyboard در User API |
| `infrastructure/telegram/user_publisher.py` | mapping Entity/Custom Emoji، fallback متنی URL-button، نرمال‌سازی شناسهٔ BSON مقصد، ارسال متن/Media/Album و حذف receipt مقصد با serializer مشترک Telethon |
| `infrastructure/telegram/native_scheduler.py` | خواندن Scheduled Messages خارجی و `schedule=due_at` همراه fallback متنی URL با serializer مشترک همان client Runtime |
| `infrastructure/telegram/bot/adapter.py` | تحویل content/control با Bot API، upload نوع‌صحیح Media زیر root محصور و نگاشت امن network/rate-limit/server failures به retry Application |
| `infrastructure/persistence/mongodb/errors.py` | خطاهای داخلی، ثابت و redacted اتصال، Index و Document؛ هیچ exception مربوط به driver از Infrastructure خارج نمی‌شود |
| `presentation/` | Scaffold Handlerها و View modelهای مدیریتی آینده |
| `workers/crawl_once.py` | محرک نازک Use Case crawl تک‌اجرا |
| `workers/live_text_listener.py` | consumer محدود با isolation خطای هر پیام، reconnect فقط برای stream/connection و shutdown امن |
| `workers/scheduled_publication_worker.py` | loop polling محدود بدون نگهداری صف در حافظه |
| `shared/config/models.py` | Schema نسخهٔ ۱ و مدل‌های Pydantic frozen برای همهٔ بخش‌های Config |
| `shared/config/loader.py` | خواندن UTF-8/JSON، تجمیع validation، resolve امن Environment/Local Secret و API واحد Composition Root |
| `shared/config/errors.py` | Exceptionها و issueهای immutable، pathدار، secret-safe و دارای category ساختاری Configuration |
| `shared/config/__init__.py` | سطح عمومی مدل‌ها، خطاها و `load_configuration` |
| `shared/errors.py` | taxonomy پایدار ده‌گانه، classification immutable و برچسب retryable مستقل از Provider |
| `shared/observability/context.py` | `CorrelationContext` frozen و binding مبتنی بر `ContextVar` با isolation میان coroutineها |
| `shared/observability/redaction.py` | کپی و redaction بازگشتی Secret، Header، URI، Exception و محتوای کامل Telegram با marker ثابت |
| `shared/observability/logging.py` | ساخت eventهای structured دارای زمان UTC، level، نام، correlation/context و خطای redacted؛ JSON با Unicode واقعی |
| `shared/retry/policy.py` | `RetryPolicy` و قرارداد timeout خارجی immutable با attempt/backoff/cap/jitter محدود |
| `shared/retry/executor.py` | اجرای async فقط برای operation صراحتاً safe/idempotent، logging تلاش/شکست، sleeper/jitter تزریق‌شده و propagation cancellation |
| `py.typed` | اعلام typed بودن Package به مصرف‌کننده‌ها |

هیچ Import از Domain/Application به Config، Infrastructure، Presentation یا SDK
خارجی وجود ندارد. Port فقط Domain و کتابخانه استاندارد را می‌شناسد؛ PyMongo،
BSON، Collection و Query صرفاً داخل `infrastructure.persistence.mongodb`
می‌مانند. Config فقط به Pydantic v2 و دادهٔ IANA بستهٔ `tzdata` وابسته است و
هیچ Adapter را Import نمی‌کند.

## جریان Domain پست

```text
دادهٔ داخلی Adapter آینده
    -> SourceMessageIdentity + OriginalPostContent + TelegramEntity + TelegramUrlButton
    -> Post(Discovered, version=0, history=())
    -> transition_to(..., expected_version)
    -> snapshot تازهٔ Stored یا Expired + history افزایشی
    -> PostTransitionRequest(expected_version, expected_status)
    -> PostRepository Protocol
    -> MongoPostRepository + post_mapper
    -> collection posts (schema_version=1)
```

هویت Idempotency زوج شناسهٔ کانال/پیام منبع است و با `PostId` داخلی یکی نیست.
متن و Caption اصلی، Entityهای جداگانه و ردیف‌های دکمهٔ URL آن‌ها frozen و بدون
normalization می‌مانند. `expires_at` فقط از زمان UTC دریافت و retention ثابت ۱۴ روز محاسبه
می‌شود. Mapper زمان‌های BSON را همراه remainder میکروثانیه بازسازی می‌کند؛
`expires_at` برای جلوگیری از حذف زودهنگام TTL به بالا گرد می‌شود و query پس از
فیلتر MongoDB مرز دقیق Domain را نیز بررسی می‌کند. درج بدون check مقدماتی به
Unique Index تکیه دارد و Transition فقط با شرط ترکیبی `_id`، `schema_version`،
`version` و `status` جاری موفق می‌شود.

## جریان Persistence پست

```text
Post immutable
    -> insert_idempotently
    -> insert_one مستقیم
    -> Created | AlreadyExists | Conflict + canonical PostId
    -> claim_next_stage با filter اتمیک markerهای خالی
    -> Claimed | AlreadyClaimed

Post.transition_to(...)
    -> PostTransitionRequest
    -> find_one_and_update با CAS نسخه/وضعیت
    -> snapshot بازسازی‌شده | NotFound | ConcurrencyConflict
```

در `posts`، زوج `source_channel_id + source_message_id` با Unique Index یکتا
است. Index تک‌فیلدی `expires_at` با `expireAfterSeconds=0` cleanup دیرهنگام
MongoDB را فعال می‌کند، ولی همهٔ readهای Application-facing شرط
`expires_at > as_of` و بررسی exact Domain دارند. Index initializer تعریف
ناسازگار هم‌نام یا هم‌کلید را بدون drop خودکار Fail-fast می‌کند.

## جریان Configuration

```text
configuration.local.json (ignored, UTF-8) + Environment Mapping
    -> load_configuration(...)
    -> strict JSON/schema/semantic/reference validation
    -> Environment یا Local Secret resolution
    -> LoadedConfiguration(ApplicationConfig, ResolvedSecrets)
    -> Composition Root T006/T012
```

`ApplicationConfig` فقط Environment Variable nameها را نگه می‌دارد؛ مقدارهای
resolveشده در container جدا و redacted هستند. Loader هیچ Session file، Socket،
MongoDB، Telegram یا AI endpoint را لمس نمی‌کند.

## جریان Startup، دریافت متن و Shutdown

```text
python -m telegram_assist_bot --config PATH
    -> CLI > TAB_CONFIG_PATH > default path
    -> load/validate Config پیش از I/O
    -> configured logger + lifecycle audit logger
    -> create client -> ping/hello -> existing T004 indexes
    -> MongoPostRepository -> readiness
    -> shutdown task مشترک -> close client دقیقاً یک‌بار -> exit
```

هر event Startup/Shutdown همان `CorrelationContext` را دارد و پیش از Sink از
Redactor دارای Secretهای resolveشده عبور می‌کند. failure Config exit `2` و هیچ
client نمی‌سازد؛ failure اتصال/Index exit `3` است. cancellation پس از cleanup
کامل عبور می‌کند. در command `ingest` و alias `ingest-text` پس از Foundation این مسیر افزوده می‌شود:

```text
Session موجود -> validation Premium/Source/Destination
    -> subscribe bounded پیش از crawl
    -> crawl [local start-of-day, now) با pagination محدود
    -> IngestPostIdempotently -> Mongo unique insert + atomic claim
    -> consume live events تا cancellation
    -> unsubscribe -> close Telegram/session lock -> Foundation shutdown
```

هیچ Media/AI/Bot API/Scheduler یا downstream worker در graph Milestone 1 نیست.

## جریان آماده‌سازی محتوای Milestone 2

```text
Telegram Media stream -> DownloadPostMedia -> LocalMediaStorage
    -> metadata MongoDB -> Album durable assembly (در صورت group)
    -> exact duplicate v1 -> baseline category v1
    -> destination artifact v1 per destination
    -> atomic preparation readiness

CleanupExpiredMedia -> bounded fair candidates
    -> class A: expired never-attempted candidates (_id order)
    -> class B: due deferred retries (cleanup_next_check_at then _id)
    -> reference recheck -> confined idempotent delete under var/media
    -> reference-protected defer (cleanup_next_check_at, reference_deferred)
```

MongoDB منبع حقیقت resume هر مرحله است. Worker پس از restart نتیجه‌های duplicate،
category و artifact موجود را دوباره مصرف می‌کند و readiness تنها یک برنده دارد.
AIهای آینده صدا زده نمی‌شوند و state آن‌ها در این milestone صریحاً
`NotRequested` است.

Media جدید `media_expires_at = registered_at + retention_days` دارد؛ مقدار پیش‌فرض
دو روز است. Post `expires_at` و پنجرهٔ Exact/Semantic Duplicate مستقل و دقیقاً
چهارده روز باقی مانده‌اند. legacy Media از expiration قبلی خود استفاده می‌کند و
هیچ migration blocking در startup اجرا نمی‌شود.

## جریان تأیید Milestone 3

```text
aiogram Update -> private actor mapping -> AuthorizeAdminAction
    -> opaque callback lookup/revalidation -> destination CAS
    -> latest persisted state -> header/keyboard render
    -> best-effort edit of every active ApprovalReference
```

`domain/admin_approval.py` مدل‌های Admin، Callback، ApprovalReference و selection
نسخه‌دار را نگه می‌دارد. `application/approvals/` use caseهای authorization،
token، delivery، keyboard، toggle و sync را دارد. `application/ports/admin.py`
مرز Bot/MongoDB است. Adapterهای concrete در
`infrastructure/telegram/bot/adapter.py` و
`infrastructure/persistence/mongodb/approval_repository.py` قرار دارند؛
`presentation/bot/handlers.py` فقط mapping و dispatch مجوزمحور انجام می‌دهد و
`bootstrap/admin_approval.py` Composition Root صریح و بدون side effect import است.

جریان دائم تحویل جدا از این مسیر است:

```text
PreparePostPipeline -> mark_preparation_ready -> ReadyApprovalOutbox.ensure_delivery
    -> approval_deliveries (یک هویت منطقی)
ApprovalDeliveryLoop -> claim_ready (یک findAndModify ایندکس‌شده)
    -> DeliverApproval -> record/complete/release
ApprovalOutboxReconciliationLoop -> batch محدود ready_at/watermark (فقط legacy)
```

موتور claim هیچ‌گاه `content_preparations` را نمی‌خواند؛ این تفکیک در
`tests/unit/infrastructure/persistence/test_operational_approval_outbox.py` و
`tests/integration/mongodb/test_approval_outbox_reconciliation.py` با assert تعداد
عملیات و `explain` محافظت می‌شود.

## جریان Observability و Retry

```text
CorrelationContext frozen
    -> bind_log_context (ContextVar task-local)
    -> StructuredLogger.emit
    -> base fields + allowlisted context + error classification
    -> Redactor پیش از Sink/JSON
    -> structured event بدون Secret یا متن کامل Telegram

operation صراحتاً safe/idempotent
    -> execute_with_retry
    -> classify_error
    -> retry_scheduled + delay capped/jittered + sleeper تزریق‌شده
    -> success | retry_exhausted + همان Exception نهایی
```

فقط `transient`، `timeout` و `rate_limit` retryable هستند. Validation،
Configuration، Authorization، Permission، Permanent، Conflict و Already-completed
خودکار retry نمی‌شوند. هیچ Adapter موجود به executor متصل نشده است؛ T005 فقط
قرارداد و Foundation مستقل را فراهم می‌کند.

## قرارداد Restart و Container

```text
خطای Startup دائمی/غیرقابلretry
    -> exit 4 + event واحد startup_failed_permanently (CRITICAL)
    -> container_entrypoint: exit 4 -> exit 0 (توقف تمیز، بدون restart)
خطای گذرا یا نامشخص
    -> exit 3 + event واحد startup_failed_transient (ERROR)
    -> سیاست Compose on-failure:20 با backoff داخلی Docker
```

healthcheck MongoDB در حالت پایدار هر ۳۰ ثانیه یک‌بار اجرا می‌شود،
`start_interval: 2s` تشخیص Startup را سریع نگه می‌دارد و `init: true` روی سرویس
دیتابیس، proccessهای healthcheck را reap می‌کند.

## Tooling و Quality Gateها

| مسیر | مسئولیت |
|---|---|
| `pyproject.toml` | metadata، Python `>=3.12,<3.15`، PyMongo async، Telethon `1.44.0`، Hatchling و تنظیم pytest/Ruff/mypy/coverage |
| `uv.lock` | نسخه‌های دقیق runtime، توسعه و build backend |
| `.github/workflows/quality.yml` | اجرای Gateها روی Python 3.12، 3.13 و 3.14 با MongoDB موقت نسخه‌ثابت، URI آزمایشی loopback و بدون Secret |
| `.editorconfig` و `.gitattributes` | UTF-8، LF و قواعد پایدار متن |
| `.gitignore` | جلوگیری از Track عادی Secret، Session، Config محلی، Runtime data و Artifact |
| `.secrets.baseline` | policy خالی و بازبینی‌شده برای Secret scanner آفلاین |
| `scripts/check_text_integrity.py` | اسکن read-only فایل‌های changed/all برای UTF-8 و corruption |
| `scripts/check_distribution.py` | اعتبارسنجی دقیق Wheel، sdist، metadata و حضور ماژول‌های Config/Post Domain/Observability/Retry/Bootstrap |
| `README.md` | workflow رسمی نصب، Build، Quality Gateها و استفاده امن از Local Config مستقیم |

Build رسمی CI از `hatchling==1.31.0` موجود در گروه قفل‌شدهٔ توسعه و گزینه
`--no-build-isolation` استفاده می‌کند. `uv 0.11.28` نسخهٔ ابزار الزامی است.

## تست‌ها

- `test_package_import.py`: import همهٔ لایه‌ها و تطبیق نسخه Package/Distribution.
- `bootstrap/test_startup_failure_contract.py`: classification خطای Startup
  دائمی/گذرا، exit code پایدار `4`/`3`، تک‌event بودن و عدم نشت Secret.
- `deployment/test_container_entrypoint.py`: نگاشت exit code دائمی به توقف تمیز،
  حفظ exit codeهای گذرا و event ساختاریافته بدون Secret.
- `deployment/test_boot_recovery_contract.py`: واحد `oneshot` بازیابی Reboot،
  ایدمپوتنت بودن اسکریپت و ممنوعیت flagهای مخرب و سیاست restart شناور.
- `infrastructure/persistence/test_operational_approval_outbox.py`: اثبات عدم
  دسترسی مسیر polling به `content_preparations`، idempotency `ensure_delivery`،
  حفظ پیشرفت موجود، bounded/incremental بودن reconciliation، پنجرهٔ guard و
  بازگرداندن watermark داخل پنجرهٔ جدید.
- `application/test_approval_outbox_reconciliation.py`: batch محدود، مکث،
  aggregate eventها، ارسال guard، سکوت pass بی‌کار و re-verify پنجره و رد Config
  نامحدود.
- `deployment/test_compose_contract.py`: سیاست restart محدود، healthcheck
  کم‌هزینهٔ MongoDB، `init: true` و entrypoint یکسان.
- `test_text_integrity.py`: UTF-8 سخت‌گیرانه، BOM، Mojibake، allowlist محدود،
  path discovery و round-trip دقیق متن فارسی/Emoji/نیم‌فاصله.
- `test_repository_policy.py`: رفتار واقعی `.gitignore` برای مسیرهای حساس،
  generated، template و fixture.
- `shared/config/test_loader.py`: نمونهٔ امن، parsing UTF-8/JSON، Schema، نبود
  اتصال خارجی، immutability و Exception context امن.
- `shared/config/test_validation.py`: strict type، Enum/Range/ZoneInfo، تجمیع
  structural/semantic، یکتایی و destination/provider referenceها و حفظ دقیق
  فارسی، نیم‌فاصله، line break و Emoji.
- `shared/config/test_secret_resolution.py`: resolve تزریق‌پذیر Environment،
  missing/empty/invalid Secret، snapshot و redaction بدون نشت sentinel.
- `domain/posts/test_post_identity.py`: هویت داخلی/منبع، validation، equality،
  hash و immutability محتوای اصلی.
- `domain/posts/test_post_lifecycle.py`: جدول کامل Transition، version/history،
  optimistic conflict، rehydration و redaction.
- `domain/posts/test_post_expiration.py`: UTC-aware بودن، canonicalization،
  انقضای دقیق ۱۴روزه و boundaryهای ماه/سال/DST.
- `domain/posts/test_telegram_entity.py`: مختصات UTF-16، Custom Emoji و حفظ دقیق
  فارسی، نیم‌فاصله، خط‌شکست و Emoji.
- `domain/posts/test_domain_architecture_policy.py`: منع import بیرونی و کنترل
  API مستند و مدل‌های frozen Domain.
- `application/ports/test_post_repository_contract.py`: قرارداد result، request
  یک Transition منسجم، exceptionهای امن و استقلال Port از MongoDB/BSON.
- `infrastructure/persistence/test_post_mapper.py`: Schema دقیق، document
  نامعتبر/نسخه ناشناخته، datetime UTC، remainder میکروثانیه و round-trip کامل
  فارسی، نیم‌فاصله، خط‌شکست، Emoji، Custom Emoji و history.
- `infrastructure/persistence/test_mongodb_post_repository_unit.py`: نگاشت خطا و
  DuplicateKey، timeout، queryهای exact، CAS و redaction با Collectionهای fake.
- `integration/infrastructure/persistence/conftest.py`: پذیرش فقط URI بدون
  credential روی loopback، database تصادفی `tab_t004_*` و cleanup محافظت‌شده.
- `integration/infrastructure/persistence/test_mongodb_post_repository.py`:
  MongoDB واقعی آزمایشی برای Indexهای دقیق/تکرارشونده، درج هم‌زمان، عدم
  overwrite، query منقضی، CAS رقابتی و round-trip Unicode/Entity.
- `shared/observability/test_redaction.py`: redaction بازگشتی و non-mutating برای
  کلید/مقدار/URI/Header/Exception، cycle/depth، محتوای Telegram و حفظ متن فارسی.
- `shared/observability/test_structured_logging.py`: schema پایه، JSON UTF-8،
  سطح Config، context nested و isolation دو coroutine هم‌زمان.
- `shared/retry/test_policy.py`: همهٔ دسته‌های خطا، mapping خطاهای Config/Post
  موجود، cause، timeout contract، attempt bound، backoff، cap و jitter قطعی.
- `shared/retry/test_executor.py`: موفقیت/بازیابی/exhaustion، operation امن،
  redaction رخدادها، شکست sink و cancellation حین operation/backoff بدون sleep.
- `shared/test_foundation_architecture_policy.py`: منع dependency از Foundation
  به Telegram، MongoDB/BSON، AI/HTTP، Scheduler و لایه‌های بیرونی.
- `test_bootstrap.py`: precedence و exit code CLI، wiring order، readiness،
  event/correlation، redaction، failure میانی، shutdown دقیقاً یک‌باره، race و
  cancellation چندباره و import بدون side effect با تمام boundaryهای fake.
- `integration/test_foundation_startup.py`: Config موقت UTF-8 و Environment
  مصنوعی روی MongoDB واقعی loopback، Startup دوباره و Indexهای ثابت، Config
  نامعتبر بدون client attempt و target credential-bearing ناموجود با timeout.
- `contract/telegram/`: contractهای Session، channel access و live message با SDK
  boundary مصنوعی و بدون Secret.
- `integration/test_crawl_today_text_posts.py` و `test_live_text_listener.py`:
  round-trip متن/Entity و duplicate delivery روی MongoDB واقعی آزمایشی.
- `integration/test_concurrent_idempotent_ingestion.py`: barrier قطعی چند producer،
  یک document/canonical ID/claim و استقلال identityهای متفاوت.
- `integration/test_ingestion_recovery.py` و `e2e/test_text_ingestion_restart.py`:
  disconnect، crash boundary، Session/database مشترک و restart بدون prompt/duplicate.
- `application/test_download_post_media.py` و `infrastructure/media/`: timeout،
  cancellation، size، temp cleanup، containment/symlink، rename اتمیک و حفظ فایل سالم.
- `application/test_cleanup_expired_media.py`: مرز retention، reference/shared hash،
  orphan grace، missing file، recheck، متریک `reference_deferred` و رقابت دو
  cleanup worker.
- `integration/test_media_retention_cleanup.py`: MongoDB واقعی loopback؛ وجود
  indexهای cleanup، ترتیب دو‌کلاسی و منصفانهٔ candidate، Regression گرسنگی در
  چند Cycle محدود Worker با گذر از فاصلهٔ defer، referenceهای Approval
  (تمام‌شدهٔ منقضی/زنده/legacy و `pending`/`claimed`/`retry`)، Publication و
  Schedule فعال، Media تازهٔ همان مسیر، رقابت دو worker و رکورد legacy.
- `application/test_assemble_media_group.py`: replay، ترتیب، deadline، late-member
  policy و finalization تک‌برنده.
- `application/test_detect_exact_duplicate.py` و `test_text_normalization.py`:
  fixtureهای فارسی/ZWNJ/Emoji، serialization نسخه‌دار و مرز دقیق ۱۴روزه.
- `application/content/` و `test_categorize_post.py`: spanهای UTF-16، Custom Emoji،
  immutability، pruning مقصد و precedence قطعی دسته‌بندی.
- `integration/test_content_preparation_pipeline.py` و
  `e2e/test_content_preparation_restart.py`: MongoDB واقعی، readiness اتمیک،
  restart/recovery و عدم تکرار side effectهای کامل‌شده.

Unit/Contract Suite هیچ سرویس خارجی لازم ندارد. اجرای Integrationهای MongoDB و Full Suite به
`TEST_MONGODB_URI` صریح، credential-free و loopback با
`directConnection=true` نیاز دارد؛ هیچ تست Foundation به production، Telegram یا AI
متصل نمی‌شود و نبود MongoDB باعث skip خاموش نمی‌شود. تست live Telegram اختیاری و
از suite پیش‌فرض حذف است.

## امتیازدهی تأخیری AI (T045)

| مسیر | مسئولیت |
|---|---|
| `domain/scoring.py` و `domain/posts/models.py` | state مستقل scoring، نتیجهٔ strict، failure metadata و transitionهای CAS |
| `application/use_cases/schedule_ai_scoring.py` | boundary صریح approval، محاسبهٔ UTC due و enqueue قطعی Job یکتا |
| `application/use_cases/apply_ai_score.py` | تبدیل AIResult استاندارد، persistence یک‌باره، retry/unavailable و fan-out منطقی |
| `application/ai/task_handlers/scoring.py` | seam ایزولهٔ Worker برای claimed Job و stale check پیش از Provider |
| `application/scoring_approval.py` و `application/approvals/services.py` | refresh هدر از state تازه با حفظ keyboard و DestinationSelection |
| `infrastructure/persistence/mongodb/post_mapper.py` و `post_repository.py` | mapper افزایشی legacy-safe و update اتمی scoring با expected version/state |
| `tests/unit/application/test_delayed_ai_scoring.py` و `test_apply_ai_score.py` | delay، boundary، idempotency، failure policy و stale execution |
| `tests/integration/workflows/test_delayed_ai_scoring.py` | MongoDB واقعی، due claim، restart، score persistence و legacy Post |

## دریافت و Cache منبع تبلیغ (T049)

| مسیر | مسئولیت |
|---|---|
| `domain/advertisement_source.py` | هویت پایدار منبع، snapshot نسخه‌دار، مرجع Media ذخیره‌شده و hash محتوای canonical UTF-8 |
| `application/advertisements/fetch_advertisement_source.py` | اجرای policyهای `latest`، `cached` و `periodic_refresh` با timeout/retry صریح و fallback مصوب |
| `application/ports/advertisement_repository.py` | قرارداد snapshot جاری، CAS نسخه، ثبت شکست امن و indexهای retention |
| `application/ports/advertisement_source_gateway.py` | DTO و خطاهای مستقل از SDK برای دریافت Post/Album از Telegram User API |
| `infrastructure/telegram/user/advertisement_source_gateway.py` | resolve امن URL عمومی Telegram و نگاشت فوری Telethon به DTO داخلی |
| `infrastructure/persistence/mongodb/advertisement_repository.py` | snapshot جاری یکتا، تاریخچهٔ immutable، CAS رقابتی و TTL فقط برای نسخه‌های تاریخی |
| `tests/unit/application/advertisements/` و `tests/integration/advertisements/` | policy، URL، Entity/Media/Album، retry، restart و رقابت روی MongoDB واقعی |

## Slotهای پایدار تبلیغات (T050)

| مسیر | مسئولیت |
|---|---|
| `domain/advertisement_slot.py` | هویت قطعی campaign+destination+UTC، state پایه و audit امن DST |
| `application/advertisements/expand_advertisement_slots.py` | expansion بازهٔ inclusive، تبدیل ZoneInfo، انتخاب fold اول و reconciliation |
| `application/ports/advertisement_repository.py` | قرارداد مستقل repository برای upsert و reconciliation Slot |
| `infrastructure/persistence/mongodb/advertisement_repository.py` | collection اختصاصی Slot، unique/due index و حفظ اجرای Completed |
| `tests/unit/application/advertisements/test_expand_advertisement_slots.py` | تاریخ/زمان/مقصد چندگانه، DST و عدم فعالیت Campaign غیرفعال |
| `tests/integration/mongodb/test_advertisement_slots.py` | رقابت، restart، index یکتا و reconciliation Config روی MongoDB واقعی |

## انتشار یکتای تبلیغات (T051)

| مسیر | مسئولیت |
|---|---|
| `domain/advertisement_slot.py` | lifecycle اجرای Slot، مالک/Lease، Retry، نتیجهٔ terminal و Audit انتشار |
| `application/advertisements/publish_advertisement_slot.py` | claim یک Slot due، ساخت payload وفادار از Snapshot و استفاده از Publication یکتای T029 |
| `application/ports/advertisement_repository.py` | عملیات CAS برای claim، complete، defer و fail Slot |
| `infrastructure/persistence/mongodb/advertisement_repository.py` | claim اتمیک قدیمی‌ترین Slot، بازیابی Lease و persistence امن نتیجه/تأخیر |
| `workers/advertisement_publication_worker.py` | seam polling ایزوله و ثبت‌نشده در Runtime برای اجرای use case |
| `tests/unit/application/advertisements/test_publish_advertisement_slot.py` | fidelity متن/Entity/Album، Retry، ambiguity، guard و CAS |
| `tests/integration/advertisements/test_idempotent_advertisement_publication.py` | رقابت Worker، Restart/Lease، idempotency و Audit روی MongoDB واقعی |

## حل تداخل صف تبلیغ (T052)

| مسیر | مسئولیت |
|---|---|
| `domain/publication_collision.py` | projection و planner خالص اولویت، tie-break، فاصلهٔ دوطرفه و حفظ ترتیب |
| `domain/advertisement_slot.py` | `effective_due_at`، state حل تداخل و audit امن بدون تغییر هویت Slot |
| `application/advertisements/resolve_publication_collision.py` | orchestration مقصد و Retry محدود تعارض CAS |
| `application/ports/publication_collision.py` | snapshot حداقلی و apply-plan مستقل از MongoDB |
| `infrastructure/persistence/mongodb/publication_collision_repository.py` | CAS اسناد Slot/normal، همگام‌سازی queue و recovery idempotent |
| `tests/unit/application/advertisements/test_resolve_publication_collision.py` | مرز gap، اولویت/lexical، ترتیب عادی و conflict تایپ‌شده |
| `tests/integration/advertisements/test_advertisement_queue_collision.py` | رقابت، Restart، claim boundary و immutability روی MongoDB واقعی |

## گزارش مدیریتی تبلیغات (T053)

| مسیر | مسئولیت |
|---|---|
| `application/advertisements/report_advertisement_runs.py` | ساخت مرز UTC از timezone صریح، Query محدود و DTO/Renderer فارسی مستقل از SDK |
| `application/ports/advertisement_repository.py` | `AdvertisementReportRepository` و Projection امن/حداقلی گزارش |
| `infrastructure/persistence/mongodb/advertisement_repository.py` | Queryهای bounded، فیلتر مقصد، ترتیب قطعی و Indexهای schedule/failure |
| `presentation/bot/advertisement_reports.py` | Handler نازک private/admin/`approval.view` پیش از دسترسی به داده |
| `bootstrap/approval_bot.py` | ثبت مشروط `/ads_today`، `/ads_upcoming` و `/ads_failures` فقط هنگام فعال‌سازی صریح |
| `tests/unit/application/advertisements/test_report_advertisement_runs.py` | مرز timezone، limit و overflow بدون Query نامحدود |
| `tests/unit/presentation/bot/test_advertisement_report_renderer.py` | Empty، success/failure، فارسی/ZWNJ و truncation آیتم‌کامل |
| `tests/integration/advertisements/test_advertisement_admin_reports.py` | MongoDB واقعی، Bot fake، Authorization، filtering، read-only و concurrency |

## پذیرش End-to-end فاز دوم (T054)

| مسیر | مسئولیت |
|---|---|
| `tests/fixtures/advertisements/phase_two_campaign.json` | Campaign، Caption فارسی/ZWNJ، Custom Emoji و Album sanitized بدون Secret |
| `tests/integration/advertisements/test_phase_two_end_to_end.py` | Config، Snapshot، Slot، Collision، Publication یکتا و Report روی MongoDB واقعی |
| `tests/integration/advertisements/test_phase_two_restart.py` | دوام Snapshot/Slot، Lease منقضی و reclaim تک‌برنده پس از بازسازی repository |
| `tests/integration/advertisements/test_phase_two_concurrency.py` | reconcile، resolve و claim هم‌زمان با یک Slot قابل اجرا |
| `docs/REQUIREMENTS.md`، ماتریس بخش ۱۷ | ردیابی دقیق هر ۱۲ معیار پذیرش به مالک و تابع آزمون |

## پذیرش End-to-end فاز اول (T047)

| مسیر | مسئولیت |
|---|---|
| `tests/fixtures/telegram/phase_one_post_fixture.json` | Fixture متنی Sanitized با ZWNJ، Emoji، Custom Emoji و URLهای منبع/مقصد |
| `tests/fixtures/telegram/phase_one_album_fixture.json` | Fixture آلبوم out-of-order Sanitized با `grouped_id` و Caption فارسی |
| `tests/fixtures/ai/phase_one_ai_responses.json` | Envelopeهای پاسخ Fake AI برای ۴ Task تشخیص تبلیغات، دپلیکیت سمانتیک، دسته‌بندی و scoring |
| `tests/e2e/test_phase_one_text_flow.py` | سناریوی E2E ۱: دریافت یکتا، AI، Approval، انتشار فوری، User API Fake، و امتیازدهی تاخیری بدون دستکاری محتوای منتشرشده |
| `tests/e2e/test_phase_one_media_schedule_flow.py` | سناریوی E2E ۲: آلبوم out-of-order، حفظ Caption/Entity، Toggle زمان‌بندی، restart/recovery و انتشار زمان‌بندی‌شده یکتا |
| `tests/e2e/test_phase_one_restart_idempotency.py` | سناریوی E2E ۳: Idempotency دریافت، بازیابی Lease منقضی AI Job، هم‌زمانی خوش‌بینانه، امنیت Callback، توکن جعلی و Redaction |

## بسته‌بندی و انتشار Production (T080–T082)

| مسیر | مسئولیت |
|---|---|
| `Dockerfile` و `.dockerignore` | Build چندمرحله‌ای Wheel قفل‌شده، runtime غیرroot و حذف context محلی/Secret |
| `compose.yaml` و `deploy/compose.env.example` | MongoDB و سه Process برنامه با resourceهای per-instance، سیاست `on-failure:20` برای Processهای برنامه، healthcheck ساده/کم‌هزینهٔ MongoDB با `init: true` |
| `install.sh` و `install.ps1` | نصب هدایت‌شده، preflight، dry-run و Config مستقل Linux/Windows |
| `deploy/manage.sh` و `deploy/manage.ps1` | lifecycle، login، backup، update، uninstall و purge صریح یک Instance |
| `deploy/permissions.sh` و `deploy/permissions.ps1` | audit/repair متمرکز و idempotent مالکیت و permission بدون تغییر محتوای Instance |
| `deploy/boot_recovery.sh` و `deploy/systemd/telegram-assist-boot.service` | بازیابی Reboot در لایهٔ Host: Unit از نوع `oneshot` که برای هر Instance یک `docker compose up -d` ایدمپوتنت می‌زند، بدون تضعیف قرارداد `on-failure:20` |
| `deploy/tabctl.sh` | wrapper سراسری: بدون آرگومان منوی Bash و با آرگومان مدیر Python قبلی را اجرا می‌کند |
| `deploy/menu.sh` | منوی تعاملی Bash ۱۸ بخشه (سرویس، Session، Bot، کانال‌ها، Config، Logs، Queueها، Media، Backup، Docker، Update، Instance، Doctor، Uninstall) با actionهای غیرتعاملی `--action` |
| `deploy/tabctl.py` و `deploy/tabctl.ps1` | registry/metadata سراسری، menu و dispatch چند Instance با exit code پایدار |
| `deploy/tabctl.py` lifecycle | backup (core/full با session+media+`.env`، رمزنگاری AES-256-CBC اختیاری)، verify/restore با plan و `--to-instance`، export/import archive، update rollback، repair plan و diagnostics export redacted |
| `deploy/tabctl.py` status/session/service/queue/media/env/config | `status --json`، `session status/reset`، `service start|stop|restart|recreate`، wrapperهای `queue` و `recover`، `media usage|cleanup|clear`، `env list|set` (stdin) و `config set` |
| `bootstrap/deployment_compatibility.py` | policy تایپ‌شدهٔ Kernel/MongoDB و رد Image شناور یا ترکیب اثبات‌نشده |
| `bootstrap/instance_config.py` | تولید typed و اتمیک Config مینیمال Production و parser چند Admin/Source بدون persistence وابسته به OS |
| `bootstrap/operator_config.py` | mutation lockدار Admin/Source/Destination/retention/logging با backup، validation و rollback |
| `infrastructure/telegram/bot/adapter.py` | preflight UTF-16 Caption و fallback Media + متن کامل با partial-delivery ID |
| `application/approvals/services.py` | persistence/restart-safe resume پیام متن پس از Media موفق |
| `.github/workflows/quality.yml` | Quality Python و Docker/Compose/installer acceptance بدون Push |
| `.github/workflows/release.yml` | validation Tag/نسخه، Build wheel/sdist و Bundle، GHCR چندسکویی، SBOM/provenance و ایجاد/تکمیل idempotent GitHub Release |
| `scripts/v1_acceptance.sh` | smoke nonroot، Installer و isolation دو Instance بدون Telegram live |
| `docs/RELEASE_CHECKLIST.md` | Gate دستی Tag و GitHub Release `v1.1.2` |

## T101 runtime recovery paths

| Path | Responsibility |
|---|---|
| `workers/background.py` | Bounded approval lifetime retry and CRITICAL suspension; cancellation propagation |
| `bootstrap/approval_bot.py` | Wraps delivery, sync, cleanup and reconciliation independently of polling |
| `application/ports/operational_approval.py` | Explicit absent-original / not-ready outcomes and terminal sync port |
| `application/operational_approval.py` | Retires irrecoverable sync requests through the application port |
| `infrastructure/persistence/mongodb/operational_approval_repository.py` | Atomic terminal owner/version/lease guard; preserves publication history |
| `workers/media_cleanup.py`, `bootstrap/media_cleanup.py` | Cycle backoff, safe failure events and restartable signal exit |
| `tests/integration/mongodb/test_orphan_approval_sync.py` | Real MongoDB history preservation, concurrency and restart regressions |
| `tests/unit/workers/test_background.py` | Recovery budgets, critical errors, clean exits and cancellation |

## T102 ingestion recovery and CPU paths

| Path | Responsibility |
|---|---|
| `application/runtime_ingestion.py` | Completed-stage fast path, leased partial recovery, immutable conflicts, album holds and aggregate counters |
| `application/download_post_media.py` | Preflight/stream limits, durable attempt budget, rejection and FloodWait-safe retries |
| `application/retry_rejected_media.py`, `bootstrap/media_recovery.py` | Authorized audited reset and session-free `media-retry` command |
| `application/prepare_post_pipeline.py` | Resume readiness/outbox handoff without recomputing content |
| `application/crawl_today_text_posts.py`, `application/ports/history_checkpoint.py` | Streaming page acknowledgement, bounded retries, source snapshots and catchup |
| `infrastructure/persistence/mongodb/history_checkpoint.py` | Source-revision CAS checkpoints and permanent item dispositions |
| `infrastructure/persistence/mongodb/content_repository.py` | Durable media/recovery state, isolated snapshot TTL, stage leases and cleanup-safe member completion |
| `infrastructure/telegram/user/history_adapter.py`, `media_adapter.py` | Exclusive descending-ID cursors, ordered cutoff and bounded provider streams |
| `shared/runtime_metrics.py`, `infrastructure/persistence/mongodb/client.py` | Process-resource samples and payload-free client-local database command counts |
| `scripts/benchmark_ingestion.py` | Same synthetic workload against baseline/fixed source roots and real loopback MongoDB |
| `tests/fixtures/telegram/production_oversized_history.json` | Credential-free incident identity, Persian source text and 100 MiB boundary |
| `tests/unit/application/test_history_recovery.py`, `test_media_incident_recovery.py`, `test_ingestion_recovery_boundaries.py`, `test_ingestion_edit_conflicts.py` | Cursor, rejection, retry-budget, crash, album, edit and authorization races |
| `tests/unit/application/test_history_acknowledgement_edges.py`, `test_ingestion_stage_completion_races.py`, `tests/unit/infrastructure/telegram/user/test_history_error_classification.py` | Unsafe cursor rejection, completion/lease crash gaps and provider error taxonomy |
| `tests/unit/application/test_media_cleanup_failures.py` | Preserve primary rejection/cancellation and surface secondary stream-cleanup failures |
| `tests/unit/test_history_continuation_bootstrap.py` | Finish bounded history pages without restarting the process |
| `tests/integration/test_history_checkpoint.py`, `test_media_incident_recovery.py`, `mongodb/test_ingestion_state_boundaries.py`, `mongodb/test_media_recovery_command.py` | Real Mongo CAS, restart, TTL, cleanup and command authorization |

## T104 native scheduling and scoped production recovery

| Path | Responsibility |
|---|---|
| `bootstrap/native_scheduling.py` | SDK-specific transport classification, cancellable capped-jitter cycle recovery and safe recovery telemetry |
| `application/native_scheduling.py` | Durable native commands, permanent-error propagation and conservative lost-acknowledgement fencing |
| `infrastructure/telegram/native_scheduler.py` | Shared-client native reads/sends/deletions and owned FloodWait mapping |
| `infrastructure/telegram/user/session_adapter.py` | Existing session OS lock/reconnection plus preservation of exhausted RPC error identity |
| `deploy/kingofilter_runtime.py`, `kingofilter-runtime.override.yaml`, `systemd/telegram-assist-kingofilter-runtime.service` | Identity-checked one-runtime crash/boot recovery and explicit administrative stop |
| `deploy/boot_recovery.sh` | Retains dependent boot recovery while excluding the opt-in systemd-owned runtime |
| `tests/unit/test_native_scheduling_recovery.py`, `tests/integration/mongodb/test_native_schedule_repository.py` | Transient/permanent/cancellation and real durable send-certainty regressions |
| `tests/unit/deployment/test_kingofilter_recovery.py` | Scoped lifecycle safety, OS-lock contention, marked boot behavior and isolated Docker restart smoke |
