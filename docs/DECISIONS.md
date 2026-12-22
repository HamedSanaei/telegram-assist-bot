# تصمیم‌های معماری

این فایل فقط تصمیم‌های اثرگذار و پایدار را ثبت می‌کند. گزینه‌های حل‌نشده در `docs/ARCHITECTURE.md `17` می‌مانند و پس از تصمیم قطعی به اینجا منتقل می‌شوند.

## ADR-001 — Python زبان برنامه

- **Status:** Accepted
- **Context:** نیازمندی، پروژه را Python تعریف کرده و اکوسیستم مناسبی برای Telegram، MongoDB، HTTP و پردازش Async لازم است.
- **Decision:** Application با Python ساخته می‌شود. Baseline رسمی CPython 3.12 و بازهٔ پشتیبانی‌شده `>=3.12,<3.15` است؛ CI روی 3.12، 3.13 و 3.14 اجرا می‌شود. `uv 0.11.28` مدیریت و قفل dependencyها و `hatchling 1.31.0` ساخت Package را انجام می‌دهند.
- **Reason:** انطباق مستقیم با نیازمندی و دسترسی به SDKها و ابزارهای تست بالغ.
- **Consequences:** Type checking و مرزبندی ماژول‌ها صریح است؛ عملیات I/O نباید Event Loop را Block کند؛ نسخه‌های resolveشده در `uv.lock` قرار می‌گیرند و Build CI از backend قفل‌شده بدون build isolation استفاده می‌کند. افزودن Minor جدید Python نیازمند عبور همهٔ Gateها و به‌روزرسانی metadata، CI، Lockfile و مستندات است.

## ADR-002 — MongoDB دیتابیس اصلی

- **Status:** Accepted
- **Context:** Postها، وضعیت‌های پردازش و Jobهای پایدار ساختار Document-oriented و Atomic update می‌خواهند.
- **Decision:** MongoDB منبع حقیقت اصلی Post، Publication، Schedule، AI Job و Advertisement Job است.
- **Reason:** الزام `docs/REQUIREMENTS.md` و پشتیبانی از Unique/TTL Index و Claim اتمیک.
- **Consequences:** Index setup و Schema evolution باید صریح باشند؛ TTL حذف دقیق در لحظه را تضمین نمی‌کند؛ Query و Mapperها پشت Port می‌مانند.

## ADR-003 — مرزهای Clean Architecture

- **Status:** Accepted
- **Context:** منطق اصلی نباید به Telegram، MongoDB، AI، فایل‌سیستم یا Scheduler وابسته شود.
- **Decision:** Domain مستقل است؛ Application Use Case و Portها را دارد؛ Adapterها در Infrastructure و Handlerها در Presentation قرار می‌گیرند.
- **Reason:** تست‌پذیری و امکان جایگزینی سرویس‌های خارجی بدون بازنویسی قواعد.
- **Consequences:** SDK objectها از مرز Adapter عبور نمی‌کنند؛ Wiring فقط در Composition Root انجام می‌شود؛ برای هر رفتار خارجی تست Contract لازم است.

## ADR-004 — Telegram User API برای Crawl و انتشار نهایی

- **Status:** Accepted
- **Context:** دریافت History/Media و حفظ Premium/Custom Emoji به حساب کاربری Premium نیاز دارد.
- **Decision:** Crawl، Listener، دریافت URL تبلیغ و انتشار نهایی با یک Session حساب Telegram User API انجام می‌شود.
- **Reason:** الزام فاز اول و حفظ Entityهای Premium.
- **Consequences:** Session یک Secret Runtime است؛ ورود اولیه تعاملی و اجرای بعدی غیرتعاملی است؛ Adapter باید Flood Wait، Timeout و Session invalidation را مدیریت کند.

## ADR-005 — Telegram Bot API فقط برای تعامل مدیران

- **Status:** Accepted
- **Context:** Command، Callback و پیام تأیید مدیریتی به Bot API مناسب‌اند ولی انتشار نهایی نباید با Bot باشد.
- **Decision:** Bot API فقط Presentation مدیریتی است.
- **Reason:** جداسازی دسترسی مدیران از حساب Premium و انطباق با نیازمندی.
- **Consequences:** هر Handler و Callback باید Authorization و وضعیت فعلی را بررسی کند؛ پیام‌های تأیید Reference پایدار می‌خواهند؛ Bot credential Secret است.

## ADR-006 — Jobهای پایدار در MongoDB

- **Status:** Accepted
- **Context:** Schedule، AI و Slot تبلیغ باید پس از Restart باقی بمانند و چند Worker آن‌ها را دوبار اجرا نکنند.
- **Decision:** Job پیش از اجرا در MongoDB ذخیره و با Atomic Claim، Lease و Idempotency Key اجرا می‌شود.
- **Reason:** دوام، بازیابی و کنترل هم‌زمانی بدون افزودن Broker در نسخه اولیه.
- **Consequences:** Worker باید Lease منقضی را بازیابی کند؛ Unique Index لازم است؛ Scheduler درون حافظه فقط Wake-up mechanism است، نه منبع حقیقت.

## ADR-007 — Fallback هوش مصنوعی Config-driven

- **Status:** Accepted
- **Context:** Providerهای رایگان ناپایدار و محدودند و ترتیب آن‌ها باید بر اساس Task قابل تغییر باشد.
- **Decision:** Provider/Model routing، Retry، Fallback و رفتار شکست نهایی از Configuration خوانده و خروجی به مدل داخلی واحد تبدیل می‌شود.
- **Reason:** عدم وابستگی Application به Provider و امکان ادامه سرویس هنگام Timeout/Quota/پاسخ نامعتبر.
- **Consequences:** Providerهای واقعی باید جداگانه انتخاب شوند؛ Schema validation، Rate limit reservation، Circuit Breaker، Cache و Audit بخشی از Pipeline هستند؛ نتیجه جعلی ممنوع است.

## ADR-008 — هیچ Secret در Git

- **Status:** Accepted
- **Context:** Telegram credentials، Session، Bot token، Mongo password و AI key بسیار حساس‌اند.
- **Decision:** Git فقط Config نمونه بدون مقدار حساس دارد. Secretها در Production از Environment/Secret Manager و برای اجرای محلی فقط از فایل ignored با نام `configuration.local.json` یا `configuration.<profile>.local.json` خوانده می‌شوند. Session/Media از مسیر Runtime خوانده می‌شوند.
- **Reason:** الزام امنیتی صریح.
- **Consequences:** `.gitignore` و Secret scanning در Bootstrap لازم‌اند؛ Config محلی plaintext است و جای ACL یا رمزگذاری سیستم‌عامل را نمی‌گیرد؛ Log redaction اجباری است؛ Fixtureها باید مصنوعی باشند؛ Config ناقص Fail-fast می‌شود.

## ADR-009 — Configuration Schema نسخه‌دار و Snapshot immutable

- **Status:** Accepted
- **Context:** کلیدهای Configuration قرارداد عمومی Taskهای بعدی‌اند و Startup
  باید خطاهای nested، ارجاعی و Secret را پیش از اتصال خارجی، بدون coercion یا
  افشای ورودی خام، به‌صورت تجمیعی گزارش کند. ZoneInfo سیستم نیز روی همهٔ
  پلتفرم‌های پشتیبانی‌شده یکسان در دسترس نیست.
- **Decision:** Schema اولیه عدد صحیح `1` است و مدل‌های آن با Pydantic v2 به‌صورت
  frozen، strict و `extra="forbid"` ساخته می‌شوند. Config نمونه و غیرمحلی فقط نام
  Environment Variable را در `SecretReference` نگه می‌دارند؛ Local Config می‌تواند
  literalهای Secret را داشته باشد که Loader پیش از ساخت Model به binding opaque
  تبدیل می‌کند. Loader یک Snapshot شامل `ApplicationConfig` و `ResolvedSecrets`
  redacted می‌سازد. `tzdata` منبع IANA
  قابل‌قفل برای محیط‌های فاقد tzdb سیستم است. نسخهٔ ناشناخته Fail-fast است و
  Migration یا Dynamic reload در این مرحله وجود ندارد.
- **Reason:** این قرارداد type-safe، deterministic و قابل‌آزمون است، typo و
  coercion پنهان را رد می‌کند، متن Unicode را بدون normalization نگه می‌دارد و
  Domain/Application را از JSON، Environment و کتابخانه‌های Adapter مستقل
  نگه می‌دارد.
- **Consequences:** تغییر ناسازگار کلیدها یا معنا به Schema جدید و Migration
  صریح نیاز دارد؛ Pydantic و tzdata runtime dependencyهای قفل‌شده‌اند؛
  Composition Root تنها مصرف‌کنندهٔ Loader است؛ Configuration پس از Startup
  read-only است و تغییر آن Restart کنترل‌شده می‌خواهد.

## ADR-010 — چرخهٔ عمر حداقلی Post و مختصات UTF-16 Entity

- **Status:** Accepted
- **Context:** فهرست وضعیت‌های بخش ۱۰ نیازمندی‌ها پیشنهادی است و حالت‌های
  پردازش، انتخاب چند مقصد و انتشار را مخلوط می‌کند. در عین حال Domain باید پیش
  از انتخاب Telegram SDK، هویت و Entityهای متن اصلی را بدون از دست‌دادن Custom
  Emoji تثبیت کند.
- **Decision:** وضعیت کلی Post در Milestone 0 فقط مقادیر پایدار `Discovered`،
  `Stored` و `Expired` دارد. Transitionهای مجاز عبارت‌اند از
  `Discovered → Stored` پیش از انقضا و `Discovered/Stored → Expired` در یا پس از
  مرز انقضا؛ `Expired` Terminal است. هر Transition یک snapshot frozen تازه با
  history و version افزایشی می‌سازد. وضعیت آیندهٔ هر مقصد در مدل مستقل
  `Post × Destination` قرار می‌گیرد. Entity اصلی offset و length را صریحاً با
  UTF-16 code unit و شناسهٔ Custom Emoji را به‌صورت رشتهٔ opaque نگه می‌دارد.
- **Reason:** این تفکیک، وضعیت جزئی چند مقصد را به یک Enum سراسری تحمیل نمی‌کند،
  optimistic concurrency را بدون وابستگی به MongoDB قابل‌آزمون می‌کند و با
  قرارداد offset تلگرام و حفظ Premium/Custom Emoji سازگار است.
- **Consequences:** نام وضعیت‌ها و واحد Entity قرارداد persistence آینده‌اند و
  تغییر ناسازگارشان migration می‌خواهد. Adapter تلگرام مسئول mapping بدون
  normalization و Mapper MongoDB مسئول بازسازی UTC/history است. Atomic compare
  and set در T004 پیاده می‌شود و افزودن وضعیت یا workflow مقصد فقط در Task
  صریح مربوط مجاز است.

## ADR-011 — قرارداد MongoDB پست، PyMongo async و هم‌زمانی اتمیک

- **Status:** Accepted
- **Context:** T004 باید هویت منبع را زیر رقابت واقعی یکتا کند، TTL چهارده‌روزه
  را بدون حذف زودهنگام اعمال کند، timestamp و محتوای اصلی را دقیق بازسازی کند و
  optimistic concurrency دامنه را بدون نشت نوع یا خطای MongoDB به Application
  enforce کند. Driver async و حداقل نسخهٔ Server نیز پیش‌تر تثبیت نشده بودند.
- **Decision:** Adapter رسمی از `PyMongo AsyncMongoClient` با dependency
  `pymongo>=4.13,<5`، Stable API v1 strict و حداقل MongoDB 7.0 (wire version 21)
  استفاده می‌کند. read/write retry داخلی driver غیرفعال و تمام عملیات با timeout
  محدود Configuration اجرا می‌شوند. Collection پایدار `posts` فقط سند دقیق
  `schema_version = 1` را می‌پذیرد. Indexهای مالکیت‌شده `uq_posts_source_identity_v1`
  روی زوج شناسهٔ منبع با `unique: true` و `ttl_posts_expires_at_v1` روی
  `expires_at` با `expireAfterSeconds: 0` هستند. درج مستقیم و DuplicateKey دقیق
  جای check-then-insert را می‌گیرد؛ Transition با CAS روی شناسه، نسخهٔ Schema،
  version و status انجام می‌شود. Mapper timestampهای BSON را با remainder
  میکروثانیه بازسازی و `expires_at` را رو به بالا ذخیره می‌کند تا TTL پیش از مرز
  Domain حذف نکند.
- **Reason:** API async فعلی PyMongo از ورود API منسوخ به قرارداد جلوگیری
  می‌کند؛ Unique Index و CAS صحت را میان Processها تأمین می‌کنند و timeout/retry
  صریح رفتار خارجی را قابل‌کنترل نگه می‌دارد. Schema و Index نام‌دار نیز تغییر
  ناسازگار را به‌جای فساد یا migration ضمنی آشکار می‌کنند.
- **Consequences:** MongoDB قدیمی‌تر از 7.0 در startup رد می‌شود؛ Index ناسازگار
  هرگز خودکار drop یا بازسازی نمی‌شود و migration صریح می‌خواهد. تغییر Schema،
  نام collection/index، وضعیت persistence-facing یا encoding زمان نیازمند
  migration و تصمیم سازگاری است. Application فقط Port/result/exception خود را
  می‌بیند؛ PyMongo، BSON و جزئیات Query در Infrastructure باقی می‌مانند. TTL
  همچنان eventual است، پس queryهای Application-facing باید انقضا را منطقی و
  دقیق فیلتر کنند. retry قابل مشاهده و failure-aware در T005 تعریف می‌شود و
  Adapter نباید retry پنهان driver را دوباره فعال کند.

## ADR-012 — Taxonomy خطا، Observability task-local و Retry صریح

- **Status:** Accepted
- **Context:** Adapterهای آینده به دسته‌بندی خطای مشترک، Log قابل‌همبستگی و Retry
  محدود نیاز دارند، اما Foundation نباید به Telegram، MongoDB، AI/HTTP یا
  Scheduler وابسته شود. Secret ممکن است در Mapping، Header، URI، Exception یا
  ساختار nested باشد و context سراسری mutable میان coroutineها نشت می‌کند.
- **Decision:** categoryهای پایدار عبارت‌اند از `validation`، `configuration`،
  `authorization`، `permission`، `permanent`، `transient`، `timeout`،
  `rate_limit`، `concurrency_conflict` و `already_completed`؛ فقط سه category
  موقت، timeout و rate-limit retryable هستند. خطاهای boundary موجود با tag رشته‌ای
  همین قرارداد، بدون dependency معکوس به Foundation متصل می‌شوند. Correlation
  context یک value object frozen در `ContextVar` است. Structured event پیش از
  Sink/JSON با marker ثابت `[REDACTED]` پاک می‌شود و JSON فارسی را با
  `ensure_ascii=False` نگه می‌دارد. Retry حداکثر ۱۰ attempt دارد، sleeper و jitter
  source تزریق می‌شوند و caller باید safe/idempotent بودن operation را صریح اعلام
  کند. Cancellation حتی در cause chain فوراً عبور می‌کند؛ exhaustion همان
  Exception نهایی را بازمی‌گرداند.
- **Reason:** قراردادهای application-owned رفتار Adapterها را بدون SDK مشترک
  می‌کنند؛ `ContextVar` isolation هم‌زمانی می‌دهد؛ redaction پیش از خروج، مسیرهای
  نشت را متمرکز می‌کند؛ و opt-in بودن retry از تکرار side effect جلوگیری می‌کند.
- **Consequences:** نام categoryها، fieldهای پایه Log، marker redaction و semantics
  attempt قرارداد سازگاری‌اند و rename آن‌ها تصمیم/migration می‌خواهد. T005 هیچ
  retry را به Adapter موجود وصل نمی‌کند و Fallback، FloodWait، Circuit Breaker،
  DLQ و persistence شکست در Taskهای مربوط باقی می‌مانند. T006 فقط wiring و Sink
  واقعی Startup را روی همین API می‌سازد.

## ADR-013 — Composition Root یک‌مرحله‌ای و قرارداد lifecycle پایه

- **Status:** Accepted
- **Context:** Foundation به Entry point قابل‌اجرا نیاز داشت، ولی پیش از T007 هیچ
  Worker محصولی وجود ندارد. Startup باید Config را پیش از I/O validate، مسیر
  MongoDB و Index موجود را بدون duplication مصرف، تمام eventهای audit را حتی با
  Log Level بالای Application ثبت و resource نیمه‌ساخته را زیر failure یا
  cancellation آزاد کند.
- **Decision:** `telegram_assist_bot.bootstrap.runtime` تنها Composition Root
  concrete است و `python -m telegram_assist_bot` یک Startup check یک‌مرحله‌ای
  اجرا می‌کند. مسیر Config با precedence ثابت CLI، سپس `TAB_CONFIG_PATH` و سپس
  `config/configuration.json` resolve می‌شود. exit codeها `0`، `2` و `3` به‌ترتیب
  success، Configuration و Infrastructure هستند. logger تنظیم‌شدهٔ Application
  از Level Config پیروی می‌کند و logger audit lifecycle جداگانه با همان Sink،
  correlation و Redactor، eventهای اجباری را بدون فیلتر Level ثبت می‌کند. Mongo
  client تنها resource مالکیت‌دار است؛ shutdown task مشترک close را دقیقاً یک‌بار
  اجرا و cancellation را فقط پس از join شدن cleanup عبور می‌دهد.
- **Reason:** این قرارداد هم Startup واقعی Milestone 0 را قابل smoke می‌کند و هم
  بدون daemon یا Worker جعلی، ترتیب، readiness، observability و cleanup را قطعی
  و تست‌پذیر نگه می‌دارد.
- **Consequences:** CLI فعلی پس از readiness فوراً shutdown می‌شود؛ T007 فقط با
  command صریح می‌تواند رفتار authentication را اضافه کند. تغییر precedence،
  exit code یا نام eventهای lifecycle تغییر قرارداد عمومی است. shutdown حین
  state `STARTING` رد می‌شود و cancellation خود Startup مسیر cleanup مالک همان
  lifecycle را اجرا می‌کند. هیچ retry تازه‌ای به MongoDB متصل نشده است.

## ADR-014 — Telethon برای Telegram User API و Session فایل‌محور محافظت‌شده

- **Status:** Accepted
- **Context:** Milestone 1 به SDK ناهمگام نگهداری‌شده‌ای نیاز دارد که Session
  پایدار، History، event زنده، Entity/Custom Emoji و توسعهٔ بعدی Media را پشتیبانی
  کند، بدون نشت typeهای SDK به Application.
- **Decision:** `Telethon 1.44.0` به‌صورت exact pin انتخاب شد. Adapterهای آن فقط در
  `infrastructure/telegram/user` هستند و SDK objectها را به DTO و خطاهای
  application-owned تبدیل می‌کنند. Session فقط زیر runtime ignored نگه‌داری و
  mutation آن با lock محدود محافظت می‌شود. login تعاملی فقط command صریح `login`
  است؛ startup و `ingest-text` هرگز prompt نمی‌زنند.
- **Reason:** API کامل asyncio، Session پایدار، mapping Entityها و event handler
  قابل حذف، نیاز Milestone را بدون framework چند-SDK برآورده می‌کند.
- **Consequences:** تغییر SDK نیازمند Adapter و migration/re-authentication صریح
  Session است. روی POSIX permissionهای `0700/0600` best-effort اعمال می‌شوند؛ روی
  Windows حفاظت محرمانگی به ACL دایرکتوری runtime حساب کاربری وابسته است.

## ADR-015 — مسیر واحد ingest، claim اتمیک و subscribe-before-crawl

- **Status:** Accepted
- **Context:** Crawl و Listener می‌توانند هم‌زمان یک identity را تحویل دهند و
  restart ممکن است بین insert و claim رخ دهد. correctness نباید به lock محلی یا
  check-then-insert وابسته باشد و gap میان crawl و listener باید محدود شود.
- **Decision:** هر دو producer فقط `IngestPostIdempotently` را صدا می‌زنند.
  unique source identity، بازگرداندن canonical Post ID و marker افزایشی claim با
  عملیات اتمیک MongoDB منبع حقیقت‌اند. Composition Root ابتدا subscription محدود
  را ایجاد، سپس crawl امروز را اجرا و بعد buffered listener را مصرف می‌کند.
- **Reason:** duplicate delivery و restart بدون outbox یا broker تازه به یک document
  و یک claim می‌رسند و eventهای حین crawl در buffer محدود باقی می‌مانند.
- **Consequences:** schema version تغییر نکرده و خواندن سندهای قدیمی فاقد هر دو
  marker claim سازگار است. claim فقط hand-off مرحلهٔ بعد را ثبت می‌کند و هیچ Media،
  AI job یا downstream worker در Milestone 1 ایجاد نمی‌شود.

## ADR-016 — Media خصوصی content-addressed و state پایدار آماده‌سازی

- **Status:** Accepted
- **Context:** Milestone 2 باید دانلود Media و مرحله‌های آماده‌سازی را زیر crash،
  restart و workerهای هم‌زمان بدون ذخیرهٔ binary در MongoDB یا اتکا به timer/lock
  درون process ایمن کند.
- **Decision:** `LocalMediaStorage` فقط زیر root خصوصی پیکربندی‌شده، با stream،
  hash/size هم‌زمان، temp یکتا و rename اتمیک می‌نویسد. MongoDB metadata، Album،
  duplicate/category، artifact مقصد و readiness را نگه می‌دارد. Album deadlineهای
  quiet/max-wait بر پایهٔ زمان observation دارد؛ observation پیش از دانلود ثبت
  می‌شود و finalization با claim/lease، retry bounded و terminal state هر گروه
  انجام می‌گیرد. anchor از Post canonical همان source/group استخراج می‌شود و عضو
  دیررس پس از finalization نادیده گرفته می‌شود. Pipeline هر نتیجهٔ پایدار را پیش از اجرای مرحله reload و readiness را
  مشروط ایجاد می‌کند.
- **Reason:** فایل committed سالم از شکست پایگاه‌داده جان سالم به در می‌برد و در
  restart بدون truncate بازیابی می‌شود؛ state پایدار و عملیات اتمیک نیز correctness
  چند worker را بدون singleton، timer منبع حقیقت یا check-then-write تأمین می‌کند؛
  malformed بودن یک گروه نیز task بحرانی Runtime را متوقف نمی‌کند.
- **Consequences:** binary Media خارج MongoDB و خارج Git است؛ backup باید MongoDB
  و root خصوصی را هماهنگ پوشش دهد. POSIX permissionها best-effort و محرمانگی Windows
  وابسته به ACL است. Object Storage و orchestration محصولی خارج از Milestone 2 است.

## ADR-017 — سیاست‌های نسخه‌دار و قطعی آماده‌سازی محتوا

- **Status:** Accepted
- **Context:** duplicate، pruning مقصد و دسته‌بندی باید restart-safe، قابل audit و
  مستقل از runtime باشند و محتوای اصلی فارسی/Entityها را تغییر ندهند.
- **Decision:** normalization و content hash نسخه `1` حداقلی است و هیچ تبدیل
  `ی/ي`، `ک/ك` یا ZWNJ انجام نمی‌دهد؛ hashهای Media مرتب وارد serialization قطعی
  می‌شوند. destination-content policy نسخه `1` و مختصات UTF-16 با edit spanهای
  non-overlap استفاده می‌کند. category policy نسخه `1` precedence ثابت manual
  override، keyword و source default دارد و tie-break از ترتیب mapping مستقل است.
- **Reason:** versionها امکان مقایسه و migration صریح را می‌دهند و artifactهای
  مشتق‌شده بدون mutation متن/Caption/Entity اصلی بازتولیدپذیر می‌مانند.
- **Consequences:** تغییر هر normalization، serialization، entity clipping، pruning
  یا precedence نیازمند version تازه و migration/recompute صریح است. semantic/fuzzy
  duplicate، AI categorization و publication در این تصمیم و milestone وجود ندارند.

## ADR-018 — aiogram و توپولوژی خصوصی مدیریت

- **Status:** Accepted
- **Decision:** Bot API با `aiogram==3.29.1` پیاده می‌شود و type/exceptionهای آن
  فقط در Infrastructure/Presentation می‌مانند. فقط private chat و مدیر عددی
  Config‌شده با role یکتای `admin` و permissionهای `approval.view` و
  `approval.toggle` پشتیبانی می‌شود. Authorization همیشه default-deny است.
- **Consequences:** هر مدیر یک کپی مستقل Approval می‌گیرد؛ group/channel/topic و
  inline mode رد می‌شوند. تغییر SDK یا topology نیازمند ADR و migration است.

## ADR-019 — Callback opaque و پیام Approval مستقل

- **Status:** Accepted
- **Decision:** Callback با `c1_` و ۱۲۸ بیت CSPRNG بدون padding ساخته، claim فقط
  server-side ذخیره و پس از ۱۴ روز صریحاً منقضی می‌شود. Token برای actor/action/
  post/destination bind و در نخستین اجرای مجاز اتمیک consume/revoke می‌شود؛
  keyboard همگام‌شده Token تازه می‌سازد. برای هر
  مدیر یک header canonical قابل‌ویرایش و content مستقل ارسال می‌شود؛ metadata
  مدیریتی هرگز وارد artifact انتشار نمی‌شود.
- **Consequences:** MongoDB unique/TTL index منبع حقیقت است؛ HMAC/JWT و claim در
  callback ممنوع‌اند. شکست delivery فقط پس از دریافت شناسه‌های واقعی reference
  موفق می‌سازد و recovery باید idempotent باشد.

## ADR-020 — Keyboard، Toggle و Sync چندمدیره

- **Status:** Accepted
- **Decision:** هر مقصد مجاز دقیقاً یک ردیف scheduled/immediate با Token opaque
  دارد؛ حداکثر ۲۰ مقصد و بدون truncation/pagination. Toggle مستقل مقصد فقط میان
  `none`، `immediate` و `scheduled` با CAS نسخه‌دار است و انتشار/Job نمی‌سازد.
  Sync از آخرین state، best-effort و version-aware است؛ message-not-modified موفق،
  deleted دائمی و خطای موقت حداکثر سه attempt با claim اتمیک دارد.
- **Consequences:** stale sync نمی‌تواند UI جدید را overwrite کند، شکست یک مدیر
  بقیه را rollback نمی‌کند و Milestone 3 هیچ publication یا scheduling ندارد.

## ADR-021 — Trigger پس از Selection و هویت پایدار Publication/Schedule

- **Status:** Accepted
- **Decision:** Transition موفق به `immediate` فقط پس از commit Selection،
  Publication را dispatch می‌کند؛ Transition به `scheduled` نیز پس از commit یک
  Schedule Job می‌سازد و بازگشت به `none` آن را لغو می‌کند. Confirm جدا وجود
  ندارد. هویت‌های نسخه‌دار به‌ترتیب `post + destination + immediate + v1` و
  `post + destination + scheduled + v1` هستند و payload، actor، Token و زمان در
  هویت وارد نمی‌شوند.
- **Consequences:** Handler منتشر یا Query MongoDB اجرا نمی‌کند. تاریخچه Publication
  با تغییر Selection پاک نمی‌شود و Bot API هرگز مقصد را منتشر نمی‌کند.

## ADR-022 — Publication claim، Retry پیش‌ارسال و OutcomeUnknown

- **Status:** Accepted
- **Decision:** Publication با unique key و claim/lease اتمیک اجرا می‌شود. فقط
  خطای transient اثبات‌شدهٔ پیش از send retry می‌شود. خطایی که پس از امکان رسیدن
  request به Telegram رخ دهد `OutcomeUnknown` پایدار و terminal است و خودکار
  reopen یا resend نمی‌شود. reconciliation خارج Milestone 4 است.
- **Consequences:** raw payload، Session، credential، مسیر خصوصی و exception SDK
  ذخیره نمی‌شوند. Success و OutcomeUnknown با lease expiry دوباره claim نمی‌شوند.

## ADR-023 — صف مستقل مقصد، lease Worker و سیاست Cancellation

- **Status:** Accepted
- **Decision:** فاصله پیش‌فرض `300` ثانیه و Configurable/positive/bounded است.
  Slot خالی `now + interval` و Slot بعدی `last_due + interval` است و reservation
  اتمیک per Destination در MongoDB انجام می‌شود. Worker قدیمی‌ترین Job due را با
  lease claim می‌کند. Cancellation پیش‌فرض `preserve` است؛ `recompact` فقط Jobهای
  later و eligible همان Destination را atomically جابه‌جا و old/new due را audit
  می‌کند. Job claimed/running/terminal جابه‌جا یا دزدیده نمی‌شود.
- **Consequences:** MongoDB منبع حقیقت restart است؛ timer درون‌حافظه‌ای وجود ندارد.
  UI فقط پس از commit موفق sync می‌شود و conflict/rollback هیچ sync ندارد.

## ADR-024 — یک Session برای دریافت متن/Media و orchestration پایدار آماده‌سازی

- **Status:** Accepted
- **Decision:** فرمان `ingest` و alias `ingest-text` یک Composition Root مشترک دارند. همان client قفل‌شدهٔ Telethon برای validation، History، Listener و stream Media استفاده می‌شود. Crawl و Listener فقط `RuntimeMessageIngestor` را صدا می‌زنند؛ این مسیر قراردادهای موجود دانلود، Album و preparation را روی state پایدار MongoDB ادامه می‌دهد. finalizer آلبوم یک task محدود است و deadline پایدار collection منبع حقیقت باقی می‌ماند. cleanup به‌صورت command یک‌مرحله‌ای `media-cleanup` اجرا می‌شود.
- **Consequences:** session رقیب، write path موازی و task نامحدود ایجاد نمی‌شود. restart فایل و metadata سالم را reuse می‌کند، اما اجرای زنده همچنان به session معتبر، Premium account، دسترسی کانال و storage پایدار نیاز دارد.

## ADR-025 — مالک واحد User API و تفکیک Approval Bot

- **Status:** Accepted
- **Decision:** فرمان `runtime` ingestion، Media/Album finalization و اجرای commandهای
  انتشار فوری و زمان‌بندی‌شده را با یک `TelethonTextIngestionGateway` و یک client
  مشترک اجرا می‌کند. callback فقط command پایدار MongoDB می‌سازد. فرمان
  `approval-bot` تنها Aiogram Bot API و MongoDB را مالک است و Session کاربر را باز
  نمی‌کند. `ingest` سازگار می‌ماند و lock همان Session اجازه رقابت آن با `runtime`
  را نمی‌دهد؛ `schedule-worker` legacy پیش از Session fail-closed است.
- **Consequences:** دو client رقیب برای یک فایل Session وجود ندارد؛ restart کارهای
  approval/publication را از outbox/lease ادامه می‌دهد. production به دو Process
  `runtime` و `approval-bot` نیاز دارد و `schedule-worker` نباید هم‌زمان با runtime
  روی همان Session اجرا شود. عمر process با await کردن signal قطع همان client و
  stop event صریح نگه داشته می‌شود؛ پایان crawl یا registration دلیل shutdown نیست.
  polling فوری از native scheduling/reconciliation مستقل است و هر دو از serializer
  رسانهٔ مشترک روی همان client استفاده می‌کنند.

## ADR-026 — زمان‌بندی بومی Telegram با Outbox مستقل

- **Status:** Accepted
- **Decision:** انتخاب scheduled جدید دیگر `scheduled_publications` داخلی نمی‌سازد.
  Approval Bot یک command نسخه‌دار در `native_schedule_commands` ثبت می‌کند و
  Runtime با همان Telethon client مالک Session، تمام Scheduled Messages مقصد را
  می‌خواند. Slot برابر پنج دقیقه پس از بیشینهٔ `now` و آخرین زمان Telegram است و
  با lease مستقل مقصد serialize می‌شود. Telegram message IDها و UTC due پایدارند؛
  لغو فقط همان IDها را حذف می‌کند. مرز `request_started` مانع resend نتیجهٔ مبهم
  است و reconciliation نتیجهٔ ناپدیدشدن را قطعیِ «منتشر شد» فرض نمی‌کند.
- **Consequences:** زمان‌بندی‌های ساخته‌شده خارج برنامه در Slot اثر دارند و مدیر
  فوراً Scheduled Message را در Telegram می‌بیند. jobهای scheduled داخلی قدیمی
  بدون migration، execution یا cancellation خودکار inert می‌مانند. تغییر scheduled
  به immediate تا حذف بومی موفق صبر می‌کند؛ Bot API هرگز Session کاربر را باز
  نمی‌کند.

## ADR-047 — Toggle پایدار انتشار فوری و حذف receipt-backed

- **Status:** Accepted
- **Decision:** کلیک دوم Toggle فوری به‌جای اجرای مستقیم Telegram، روی سند
  `Publication` موفق یک درخواست retraction با state، lease، retry و
  `selection_version` ثبت می‌کند. فقط Runtime که مالک User API است آن را claim
  کرده و با `destination_id` و `message_ids` همان receipt حذف می‌کند. Approval
  Bot هرگز Session کاربر را باز نمی‌کند. تکمیل حذف idempotent است و انتخاب فوری
  بعدی پس از reset اتمیک receipt و نگه‌داری history محلی قابل فعال‌سازی است.
- **Consequences:** حذف source، مقصد دیگر و Approval message از این مسیر ممکن
  نیست؛ restart و چند Worker به‌کمک MongoDB و lease امن هستند. خطای ambiguous
  حذف retry محدود دارد چون حذف تکراری مخرب نیست، اما publication ambiguous همچنان
  مطابق ADR-022 terminal باقی می‌ماند.

## ADR-027 — آداپتور اول ارائه‌دهنده هوش مصنوعی (z-ai)

- **Status:** Accepted
- **Context:** پیاده‌سازی اولین مدل هوش مصنوعی (z-ai) برای تشخیص تبلیغات، تشابه معنایی، دسته‌بندی و امتیازدهی پست‌های تلگرام به صورت ناهمگام (Async) بدون ایجاد وابستگی در لایه Application.
- **Decision:**
  - نام ارائه‌دهنده: `z-ai`
  - مدل مورد استفاده: `glm-4.7-flash`
  - آدرس رسمی پایگاه: `https://api.z.ai/api/paas/v4/chat/completions`
  - روش احراز هویت: HTTP Bearer Token
  - متغیر محیطی Secret: `TAB_ZAI_API_KEY`
  - بدون قابلیت Streaming
  - تسک‌های پشتیبانی شده: `advertisement_detection` ،`semantic_duplicate` ،`categorization` ،`scoring`
  - سیاست Timeout: پیش‌فرض ۳۰ ثانیه
  - سیاست اندازه پاسخ (Response Size Protection): محدودیت حداکثر پاسخ به ۱ مگابایت (1,048,576 بایت)
  - فرمت درخواست/پاسخ: مطابق استاندارد Chat Completions REST API ارسالی با فیلد `model` و ساختار `messages` و خروجی فیلد `choices[0].message.content`
  - مدیریت استثناءها: دسته‌بندی و نگاشت دقیق تمام حالت‌های شکست به خطاهای بومی (transient, timeout, rate_limit, permanent, authorization) بدون اعمال هرگونه تلاش مجدد (Retry) یا Fallback داخلی در آداپتور.
- **Reason:** ارائه‌دهنده سریع با مدل glm-4.7-flash برای تسک‌های فاز اول با سرعت و پاسخ‌دهی بالا بدون نیاز به منابع پردازشی سنگین.
- **Consequences:** آداپتور مستقل از بقیه اجزاء و به صورت مجزا تعریف می‌شود و هیچ تغییری در موتور اصلی سیستم یا کلاس‌های اصلی به غیر از تعاریف پیکربندی ایجاد نمی‌کند. کلیدهای احراز هویت و پاسخ‌های خام به هیچ‌وجه در لاگ‌ها، خطاها و خروجی‌ها نشت نخواهند کرد.

## ADR-028 — آداپتور دوم ارائه‌دهنده هوش مصنوعی (deepseek)

- **Status:** Accepted
- **Context:** پیاده‌سازی دومین ارائه‌دهنده هوش مصنوعی (deepseek) برای هم‌زیستی با ارائه‌دهنده اول و ارائه مدل‌های جایگزین برای تسک‌های تشخیص تبلیغات، تشابه معنایی، دسته‌بندی و امتیازدهی به صورت کاملاً مستقل و ایزوله.
- **Decision:**
  - نام ارائه‌دهنده: `deepseek`
  - مدل‌های مورد استفاده: `deepseek-v4-flash` (مدل پیش‌فرض) و `deepseek-v4-pro` (مدل جایگزین)
  - آدرس رسمی پایگاه: `https://api.deepseek.com`
  - قرارداد رسمی API: درخواست `POST /chat/completions` مطابق مستند رسمی Chat Completions؛ redirect و هر میزبان production دیگر رد می‌شود.
  - روش احراز هویت: HTTP Bearer Token
  - متغیر محیطی Secret: `TAB_DEEPSEEK_API_KEY`
  - بدون قابلیت Streaming
  - غیرفعال‌سازی صریح حالت تفکر (Thinking mode) با ارسال فیلد `"thinking": {"type": "disabled"}` در ریشه درخواست
  - فرمت خروجی صریح با ارسال `"response_format": {"type": "json_object"}`
  - تسک‌های پشتیبانی شده برای هر دو مدل: `advertisement_detection` ،`semantic_duplicate` ،`categorization` ،`scoring`
  - سیاست Timeout: پیش‌فرض ۳۰ ثانیه
  - سیاست Quota: مقدار ثابت محلی حدس زده نمی‌شود؛ پاسخ `429` و مقدار عددی امن `Retry-After` فقط طبقه‌بندی و به policy آینده T039 تحویل می‌شود و Adapter هیچ Retry انجام نمی‌دهد.
  - سیاست اندازه پاسخ (Response Size Protection): محدودیت حداکثر پاسخ به ۱ مگابایت (1,048,576 بایت)
  - Fixture قرارداد: پاسخ‌های sanitized محلی برای هر دو Model و حالت‌های success/error؛ تماس live بخشی از Suite یا شرط Done نیست.
  - مدیریت استثناءها: دسته‌بندی و نگاشت دقیق تمام حالت‌های شکست به خطاهای بومی (transient, timeout, rate_limit, permanent, authorization) بدون اعمال هرگونه تلاش مجدد (Retry) یا Fallback داخلی در آداپتور.
- **Reason:** ارائه دهنده قدرتمند و اقتصادی DeepSeek با مدل‌های flash و pro برای ارائه جایگزین با کارایی بالا در پایپ‌لاین تحلیل هوشمند.
- **Consequences:** آداپتور به صورت مستقل تحت ماژول جدا پیاده‌سازی می‌شود، کلاینت و ساختار درخواست‌های آن تفکیک شده است و هیچ وابستگی متقابلی بین آداپتور z-ai و deepseek وجود ندارد. اطلاعات حساس و احراز هویت به صورت کامل در خروجی‌ها و استثناها فیلتر و ردکت می‌شوند.

## ADR-029 — عدم نگهداری Prompt و پاسخ خام در Cache و Audit AI

- **Status:** Accepted
- **Decision:** T041 فقط `AIResult` استاندارد و metadata امن را در Cache، Audit و
  Metrics ذخیره می‌کند. نگهداری Prompt، ورودی یا پاسخ خام غیرفعال است و Configuration
  فعلی فقط مقدار `false` را می‌پذیرد. فعال‌سازی آینده به ADR، قرارداد Sanitization و
  Retention مستقل نیاز دارد.
- **Consequences:** Cache و Audit برای کاهش مصرف سهمیه و مشاهده‌پذیری قابل استفاده‌اند،
  اما برای بازسازی payload خام Provider طراحی نشده‌اند. hash ورودی مجوز ذخیره متن
  اصلی نیست و failureهای persistence نیز فقط با reason code امن گزارش می‌شوند.

## ADR-030 — سیاست صریح شکست تشخیص تبلیغ و handoff بررسی دستی

- **Status:** Accepted
- **Decision:** تشخیص تبلیغ فقط چهار policy صریح `continue_processing`،
  `stop_processing`، `retry_later` و `manual_review` را می‌پذیرد و هیچ default ضمنی
  ندارد. وقتی قابلیت با flag سراسری و per-source مؤثر است، policy معتبر باید در
  Configuration وجود داشته باشد؛ در حالت غیرفعال configuration قدیمی بدون آن معتبر
  می‌ماند. `continue_processing` شکست را نگه می‌دارد و مرحلهٔ بعد را مجاز می‌کند؛
  `stop_processing` پردازش خودکار را متوقف می‌کند؛ `retry_later` فقط زمان‌بندی موجود
  AIJob را مصرف می‌کند؛ و `manual_review` حالت
  `AdvertisementManualReviewRequired` با reason ثابت
  `advertisement_check_failed` را برای handoff Application تأیید ثبت می‌کند.
- **Consequences:** شکست همه Providerها هرگز به نتیجهٔ «غیرتبلیغاتی» یا AIResult
  ساختگی تبدیل نمی‌شود. مسیر دستی در T042 فقط state/contract است و Telegram UX یا
  Runtime wiring ندارد. تغییر این چهار policy یا افزودن threshold confidence به
  تصمیم مستقل آینده نیاز دارد.

## ADR-031 — آستانه، schema و policy تشخیص Duplicate معنایی

- **Status:** Accepted
- **Decision:** Semantic Duplicate فقط با threshold صریح typed فعال می‌شود؛ مقدار
  اولیهٔ مصوب `0.88` است و مرز `similarity >= threshold` Duplicate محسوب می‌شود.
  نبود threshold یا policy هنگام فعال‌بودن مؤثر feature خطای Configuration است و
  مقدارهای example default پنهان نیستند. خروجی Semantic به prompt `2.0.0` و schema
  `2` ارتقا یافته و `similarity` و `confidence` دو مقدار مستقل‌اند؛ ناسازگاری Boolean
  و similarity نتیجهٔ Provider را نامعتبر می‌کند. policy نتیجه فقط یکی از `reject`،
  `manual_review` یا `continue_processing` است. نامزد را Application از query قطعی
  ۱۴روزه انتخاب می‌کند و Provider اجازهٔ انتخاب Post داخلی ندارد.
- **Consequences:** exact duplicate T016 مقدم و دست‌نخورده است. reject پردازش بعدی
  را متوقف می‌کند، manual review فقط handoff تایپ‌شدهٔ Application می‌سازد و
  continue_processing نتیجهٔ Duplicate را حفظ ولی مرحلهٔ بعد را مجاز می‌کند. هیچ
  Vector DB، embedding، Telegram UX، Worker یا Runtime wiring در T043 اضافه نشده است.

## ADR-032 — ترتیب روش‌ها، هویت Category و تقدم override دستی

- **Status:** Accepted
- **Decision:** دسته‌بندی T044 فقط با ترتیب typed و صریح از روش‌های `ai`، `keyword`
  و `source_default` اجرا می‌شود. روش `source_default` دقیقاً یک‌بار و آخر است؛ روش
  تکراری رد می‌شود و هیچ ترتیب یا fallback پیش‌فرض پنهانی وجود ندارد. شکست AI یا
  Category نامعتبر طبق policy صریح `fallback_baseline` فقط روش‌های بعد از AI را
  اجرا می‌کند. هویت پایدار نتیجه `category_id` است؛ فقط ID فعال یا alias دقیق
  پیکربندی پذیرفته می‌شود و display name هویت persistence نیست. prompt دسته‌بندی
  نسخهٔ `2.0.0` و schema نسخهٔ `2` است. override دستی موجود یا هم‌زمان همیشه بر
  نتیجهٔ AI مقدم می‌ماند.
- **Consequences:** keyword پیش از AI هیچ AIJob، Cache، Guard یا Provider activity
  ایجاد نمی‌کند. نتیجهٔ fallback با method واقعی T018 ذخیره می‌شود و AI نامیده
  نمی‌شود. تغییر IDهای فعال یا aliasها fingerprint و در نتیجه cache identity را
  تغییر می‌دهد. پیکربندی قدیمی در حالت غیرفعال معتبر است، اما فعال‌سازی AI بدون
  ترتیب و fallback صریح خطای Configuration است. T044 تا task تثبیت pipeline به
  Runtime یا Worker متصل نیست.

## ADR-033 — تأخیر، schema، شکست و نبود gate در امتیازدهی AI

- **Status:** Accepted
- **Decision:** امتیازدهی فقط با `ai_scoring_enabled` فعال می‌شود. در حالت فعال،
  `delay_seconds` صریح با حداقل `1200` و یکی از policyهای صریح `retry_later` یا
  `mark_unavailable` الزامی است و هیچ default پنهانی وجود ندارد. `due_at` فقط از
  `source_published_at + delay_seconds` در UTC محاسبه می‌شود. قرارداد scoring به prompt
  `2.0.0` و schema `2` ارتقا یافته و score صحیح ۰ تا ۱۰۰، confidence، reason و
  componentهای واقعاً برگشتی را می‌پذیرد؛ component غایب ساخته یا overall score از
  آن‌ها محاسبه نمی‌شود.
- **Consequences:** `retry_later` همان AIJob و سیاست retry صف را مصرف می‌کند و پس از
  exhaustion به unavailable ختم می‌شود؛ `mark_unavailable` score یا AIResult ساختگی
  نمی‌سازد. score هیچ gate تأیید، انتشار فوری، زمان‌بندی، لغو، اولویت یا انتخاب مقصد
  ایجاد نمی‌کند. fan-out فقط پیام کنترل Approval را best-effort از state تازه بازسازی
  می‌کند و keyboard، callback و DestinationSelection را حفظ می‌کند. wiring عملیاتی
  Worker و startup به T046 واگذار شده است.

## ADR-034 — مدل و اعتبارسنجی پیکربندی Campaignهای تبلیغاتی فاز دوم

- **Status:** Accepted
- **Decision:** شناسهٔ `campaign_id` هویت پایدار ماشین به‌صورت slug کاراکترهای ASCII (`^[a-zA-Z0-9_-]+$`) با حداکثر طول ۶۴ است. `name` نام نمایشی UTF-8 انسان‌خوانا با حفظ حروف فارسی، ZWNJ و Emoji است. آدرس منبع `source_post_url` فقط به فرم کانونی عمومی HTTPS به‌صورت `https://t.me/<username>/<message_id>` پذیرفته می‌شود و `source_channel_username` باید با segment نام کاربری URL یکسان باشد. مرجع مقصدهای campaign باید در کل مقاصد پیکربندی‌شده موجود باشد و در صورتی که campaign فعال است، مقاصد مربوطه نیز باید فعال باشند. تمام فیلدهای عددی و زمان/روز/تاریخ به‌صورت صریح بدون coercion بولین اعتبارسنجی می‌شوند. عدم حضور کلید `campaigns` یا لیست خالی به‌معنای غیرفعال بودن تبلیغات زمان‌بندی‌شده است.
- **Consequences:** پیکربندی در زمان startup به‌صورت snapshot غیرقابل‌تغییر (Immutable) بارگذاری می‌شود و fail-fast تجمعی پیش از هرگونه اتصال خارجی رخ می‌دهد. هیچ سند MongoDB، Job، Worker یا تماس شبکه/تلگرام در فاز پیکربندی ساخته نمی‌شود. خطاهای اعتبارسنجی آدرس‌های نامعتبر را کامل فاش نمی‌کنند.

## ADR-035 — سیاست دریافت، نسخه‌بندی و نگهداری منبع تبلیغ

- **Status:** Accepted
- **Decision:** هر Campaign فعال باید policy دریافت را صریحاً از میان `latest`، `cached` یا
  `periodic_refresh` انتخاب کند. حالت periodic بازهٔ صریح ۶۰ تا ۸۶۴۰۰ ثانیه می‌خواهد. سیاست عدم
  دسترسی فقط `use_last_valid_snapshot` یا `fail_closed` است و retention تاریخچه باید صریحاً بین ۱ تا
  ۳۶۵ روز باشد. تنظیم سراسری fetch نیز timeout، حداکثر تلاش و backoff اولیهٔ صریح دارد؛ مقادیر نمونهٔ
  ۲۰، ۳ و ۲ default کد نیستند. محتوای یکسان نسخهٔ تازه نمی‌سازد؛ edit واقعی snapshot immutable جدید
  با hash قطعی SHA-256 canonical UTF-8 می‌سازد. حذف منبع با reason پایدار `source_deleted` ثبت می‌شود
  و snapshot سالم قبلی را از بین نمی‌برد. تغییر URL یا username پس از restart هویت منبع تازه می‌سازد.
- **Consequences:** snapshot جاری صرفاً به‌علت سن حذف نمی‌شود و TTL تنها تاریخچه را مطابق retention
  پاک می‌کند. `cached` پس از cache اولیه تماس تازه ندارد، `latest` در هر resolve refresh می‌کند و
  `periodic_refresh` فقط در سررسید refresh می‌کند. پیکربندی ناقص Campaign فعال پیش از تماس Telegram
  fail-fast است؛ Campaign غیرفعال با پیکربندی legacy همچنان بارگذاری می‌شود.

## ADR-036 — مرز زمانی، DST و reconciliation برای Slot تبلیغ

- **Status:** Accepted
- **Decision:** برای هر ترکیب Campaign، مقصد و زمان محلی configured در بازهٔ تاریخ inclusive دقیقاً یک
  Slot پایدار ساخته می‌شود. instant در UTC ذخیره و timezone و مقدار محلی نیز حفظ می‌شوند. زمان محلی
  ناموجود DST با audit امن `nonexistent_local_time` رد می‌شود؛ زمان ambiguous فقط occurrence نخست
  (`fold=0`) را می‌سازد. expansion کل بازهٔ finite Campaign را پوشش می‌دهد و اجرای دوباره/restart با
  هویت SHA-256 و unique index idempotent است. تغییر Config پس از restart فقط Slotهای آیندهٔ اجرا‌نشده را
  reconcile می‌کند.
- **Consequences:** Slotهای `completed` هرگز حذف، عقب‌برده یا بازتفسیر نمی‌شوند. زمان‌های گذشتهٔ بازه
  هویت اصلی خود را حفظ می‌کنند و اجرای آینده می‌تواند آن‌ها را طبق صف durable claim کند. این تصمیم هیچ
  publication یا collision resolution را در T050 فعال نمی‌کند.

## ADR-037 — انتشار یکتا و نتیجهٔ مبهم تبلیغ

- **Status:** Accepted
- **Decision:** انتشار تبلیغ از Telegram User API و Publication یکتای action=`scheduled` با هویت
  Slot و مقصد استفاده می‌کند. `max_retries` Campaign تعداد Retryهای پس از تلاش نخست است؛ فقط خطای
  موقت قطعی طبق backoff محدود زیرساخت Publication تکرار می‌شود. اگر درخواست ممکن است به Telegram
  رسیده باشد، نتیجه `outcome_unknown` و terminal است و ارسال کور تکرار نمی‌شود. Audit شامل due time،
  زمان واقعی، مقصد، message IDs، تعداد تلاش، execution delay و طبقه‌بندی امن شکست است.
- **Consequences:** رقابت Worker، تحویل تکراری و Restart حداکثر یک اثر Publication برای Slot/مقصد
  دارند. شکست مبهم نیازمند بررسی عملیاتی است و success جعلی تولید نمی‌کند. Worker T051 فقط seam
  ایزوله است؛ Runtime و سیاست Collision صف عادی را فعال یا تغییر نمی‌دهد.

## ADR-038 — اولویت تبلیغ و فاصله با صف عادی

- **Status:** Accepted
- **Decision:** Advertisement Slot بر محتوای عادی اولویت دارد و زمان اصلی تبلیغ برنده تغییر نمی‌کند.
  محتوای عادی با فاصلهٔ کمتر از `minimum_gap_seconds` به نخستین زمان آزاد پس از تبلیغ منتقل می‌شود و
  ترتیب و فاصلهٔ نسبی صف عادی حفظ می‌گردد. بین دو تبلیغ، priority عددی بیشتر و سپس
  `campaign_id` واژگانی برنده است؛ بازنده به نخستین زمان معتبر آزاد می‌رود. مرز برابر gap معتبر است.
  سند executing یا published جابه‌جا نمی‌شود. زمان مؤثر از هویت/زمان اصلی Slot جدا و تمام تغییرها با
  CAS و audit نسخهٔ policy انجام می‌شوند. هیچ سقف زمانی مصنوعی یا missed-window discard افزوده نمی‌شود؛
  «نخستین زمان معتبر» نتیجهٔ قطعی مجموعهٔ finite موجود است.
- **Consequences:** T051 فقط Slot حل‌شده را بر اساس `effective_due_at` claim می‌کند. overlap با اجرای
  غیرقابل‌جابه‌جایی به‌صورت metadata امن و صریح ثبت می‌شود و وضعیت آن سند دست‌نخورده می‌ماند. Resolver
  تماس Telegram، تغییر Content یا Runtime wiring ندارد و تعارض CAS فقط با تعداد تلاش صریح و bounded
  تکرار می‌شود.

## ADR-039 — قرارداد محدود و مجاز گزارش تبلیغات

- **Status:** Accepted
- **Decision:** سه Command ثابت `/ads_today`، `/ads_upcoming` و `/ads_failures` فقط در
  private Bot chat، برای مدیر فعال دارای `approval.view` و فقط روی مقصدهای مجاز او
  داده برمی‌گردانند. Configuration گزارش اختیاری است؛ نبود آن یا `enabled=false`
  Commandها را غیرفعال می‌کند و حالت فعال timezone، افق آینده ۱ تا ۳۱ روز، افق شکست
  ۱ تا ۹۰ روز، سقف ۱ تا ۵۰ و policy یکتای `truncate` را صریح می‌خواهد. Today روز
  تقویمی نیمه‌باز timezone گزارش، Upcoming بازهٔ نیمه‌باز و Failures بازهٔ inclusive
  مصوب را به UTC Query می‌کند.
- **Consequences:** Repository حداکثر `max_items + 1` Projection حداقلی می‌خواند؛
  Pagination/Callback state وجود ندارد و Footer فارسی فقط در صورت overflow افزوده
  می‌شود. گزارش‌ها read-only هستند، موفقیت دارای شکست قدیمی در failures دیده نمی‌شود،
  جزئیات خام خطا/Secret/Admin ID/URL/Media path نمایش داده نمی‌شود و Config نمونه هیچ
  default پنهان ایجاد نمی‌کند.

## ADR-040 — مرز حفظ Proxy و دکمه‌های قابل‌انتقال تلگرام

- **Status:** Accepted
- **Decision:** پاک‌سازی referenceهای نامرتبط تلگرام، لینک عملیاتی
  `t.me/proxy` را فقط با `server`، `port` و `secret` غیرخالی و `t.me/socks` را
  فقط با `server` و `port` غیرخالی حفظ می‌کند. ردیف‌های `KeyboardButtonUrl` منبع
  به مدل مستقل `TelegramUrlButton` با schemeهای `http`، `https` یا `tg` تبدیل و
  بدون تغییر label، target یا ترتیب در Post و Publication payload نگه‌داری می‌شوند.
  callback، login، WebApp و دکمه‌های context-dependent منبع قابل‌انتقال تلقی
  نمی‌شوند.
- **Consequences:** کانال صرفاً نام‌گذاری‌شدهٔ `proxy` و Query ناقص همچنان حذف
  می‌شوند. اسناد قدیمی Post بدون `inline_keyboard` معتبر و معادل صفحه‌کلید خالی‌اند.
  Publisher فوری و Native Scheduler تنها در مرز Infrastructure دکمه‌ها را به
  Telethon نگاشت می‌کنند؛ صفحه‌کلید Approval، callback tokenها و Runtime
  Milestoneهای ۵ و ۶ تغییر نمی‌کنند.

## ADR-041 — Retention مستقل Media و fallback محافظه‌کارانهٔ legacy

- **Status:** Accepted
- **Context:** TTL چهارده‌روزهٔ Post و پنجرهٔ چهارده‌روزهٔ Duplicate قراردادهای
  پایدارند، اما نگه‌داری binary محلی باید مستقل و پیش‌فرض دو روز باشد. دادهٔ T014
  فقط `expires_at` مبتنی بر retention قدیمی دارد.
- **Decision:** Media جدید expiration خود را از Clock تزریق‌شده و
  `media.retention_days` در فیلد Infrastructure-owned `media_expires_at` می‌گیرد.
  cleanup پیش از حذف، shared path و consumerهای durable nonterminal را recheck
  می‌کند. رکورد legacy فاقد فیلد جدید از `expires_at` موجود خود استفاده می‌کند؛
  index نسخه ۲ کنار index نسخه ۱ ایجاد می‌شود و هیچ startup backfill یا drop
  خودکار اجرا نمی‌شود. Config Schema نسخه ۱ می‌ماند، چون هر دو کلید جدید default
  backward-compatible دارند.
- **Consequences:** دادهٔ legacy ناگهان با default دو روز حذف نمی‌شود و در عین
  حال silently دائمی نمی‌ماند. Post metadata و Duplicate history چهارده‌روزه
  هستند. expiration اولیه Media deadline Publication نیست؛ reference فعال فایل
  را حفظ و terminal شدن آخرین reference آن را دوباره candidate می‌کند. حذف پیام
  Telegram و Approval فقط در T079 مجاز است.

## ADR-042 — یک Image مشترک و Compose project مستقل برای هر Instance

- **Status:** Accepted
- **Context:** نسخهٔ اول باید روی Linux و Windows نصب ساده، چند Instance هم‌زمان
  و مسیر انتشار قابل تکرار داشته باشد، بدون اینکه Config، Session، Media،
  MongoDB یا Network Instanceها مشترک شوند.
- **Decision:** یک Image immutable نسخهٔ `1.0.0` تمام entry pointهای Python را
  دارد؛ Compose آن را برای Processهای جدا با project name و volume/network
  per-instance اجرا می‌کند. هیچ host port یا container name سراسری تعریف
  نمی‌شود. PR فقط build/smoke می‌کند و انتشار GHCR فقط از Tag یا dispatch صریح
  با permission حداقلی، Image چندسکویی، SBOM و provenance انجام می‌شود.
- **Consequences:** چند نصب روی یک Host collision ندارند و Upgrade با تغییر
  Image tag انجام می‌شود. MongoDB/Media/Session با `down` حفظ و فقط purge صریح
  همان project حذف می‌شوند. Telegram live در CI اجرا نمی‌شود و Release واقعی
  پس از checklist دستی خارج از T082 است.

## ADR-043 — مرز permission غیرroot و pin سازگار MongoDB

- **Status:** Accepted
- **Context:** Renderer کانتینری با UID `10001` نمی‌توانست داخل مسیر خصوصی Host
  Config بنویسد و MongoDB 8.0.21 روی Linux Kernel 6.19+ پیش از healthcheck
  متوقف می‌شد.
- **Decision:** UID/GID Runtime per-instance قابل‌تنظیم ولی پیش‌فرض
  `10001:10001` است. helper مشترک POSIX/Windows فقط ownership/ACL مسیرهای
  deployment را audit/repair می‌کند؛ Processهای پایدار غیرroot می‌مانند و یک
  init محدود root فقط root حجم‌های Session/Media را آماده می‌کند. MongoDB از
  `TAB_MONGODB_IMAGE` با pin دقیق `mongo:7.0.32` انتخاب می‌شود و preflight
  تایپ‌شده Image شناور و MongoDB 8.x روی Kernel 6.19+ را رد می‌کند.
- **Consequences:** نصب root، sudo-user و Docker Desktop به patch دستی نیاز
  ندارد و `.env` world-readable نمی‌شود. تغییر UID/GID یک Instance موجود باید
  همراه repair انجام شود. پذیرش نسخهٔ آیندهٔ MongoDB نیازمند pin دقیق، تست
  Kernel 6.19+، Compose smoke و سپس تغییر آگاهانهٔ default است.

## ADR-044 — Config mutation تراکنشی در Python

- **Status:** Accepted
- **Context:** تغییر عملیاتی Config با `sed`، `jq` یا Shell inline نمی‌تواند
  invariantهای مدل، رقابت دو operator و rollback پس از restart ناموفق را امن
  نگه دارد.
- **Decision:** همهٔ mutationها از boundary پایتونی `operator_config` عبور
  می‌کنند: lock per-instance، read strict UTF-8، copy، mutation تایپ‌شده،
  validation کامل `ApplicationConfig` و Secret reference، backup timestamped،
  replace اتمیک و restart از Port مستقل. failure پس از replace نسخهٔ قبلی را
  byte-for-byte restore می‌کند.
- **Consequences:** Shell/PowerShell فقط orchestration هستند؛ MongoDB، Docker و
  SDK وارد Config core نمی‌شوند. عملیات destructive مقصد و آخرین Admin فعال
  fail-closed است و تاریخچهٔ Post/Audit هرگز با حذف Config پاک نمی‌شود.
  Container یک‌بارهٔ mutation با UID صفر اجرا می‌شود تا ownership فایل bindشده
  را دقیق نگه دارد؛ این مجوز به renderer اولیه یا سرویس‌های پایدار تعمیم ندارد
  و تمام آن‌ها non-root باقی می‌مانند.

## ADR-045 — Update بدون Session و مالکیت عددی مستقل از Host identity

- **Status:** Accepted
- **Context:** `install -g 10001` روی Host فاقد group متناظر قابل‌حمل نبود و
  اجرای login توسط Installer هنگام update، هم‌زمان با Runtime فعال یک Session
  Telegram را از دو process باز می‌کرد.
- **Decision:** helper Linux دایرکتوری‌ها را بدون owner/group lookup می‌سازد و
  سپس UID/GID عددی و mode نهایی را جداگانه اعمال می‌کند. Installerهای Linux و
  Windows روی Instance دارای Config، update را session-neutral اجرا می‌کنند:
  Config check و rollout باقی می‌ماند، اما login، session validation و
  stop/down خودکار انجام نمی‌شود.
- **Consequences:** Runtime identity لازم نیست account یا group محلی Host داشته
  باشد. نصب تازه همچنان login اولیه دارد. login مجدد نیازمند اقدام صریح
  operator با ترتیب `stop`، `login`، `start` است؛ Config، Session، Media،
  MongoDB و volumeها در update مهاجرت یا بازنویسی نمی‌شوند.

## ADR-047 — منوی مدیریت Bash به‌عنوان UX اولیه با مدیر Python به‌عنوان backend

- **Status:** Accepted
- **Context:** README عملیاتی پر از فرمان‌های Docker Compose/Python بود و
  کاربر عادی باید ساختار `.env`، volume و Config را می‌فهمید. UX هدف، تجربهٔ
  یک‌فرمانی/منومحور مشابه BackPack و 3x-ui است بدون بازنویسی منطق Domain در
  Bash.
- **Decision:** `deploy/menu.sh` (Bash خالص، بدون وابستگی terminal) منوی تعاملی
  اولیه است و فقط orchestration می‌کند؛ هر عملیات از طریق مدیر Python
  `deploy/tabctl.py` (که API متنی و `status --json` ارائه می‌دهد) و Docker
  Compose اجرا می‌شود. `deploy/tabctl.sh` بدون آرگومان منو و با آرگومان همان
  CLI قبلی را اجرا می‌کند. نصب پیش‌فرض instance به نام `default` دارد و پس از
  نصب تعاملی منو را باز می‌کند. Backup/Restore با حالت‌های core/full، manifest
  و checksum، رمزنگاری اختیاری و restore با `--to-instance` گسترش یافت.
- **Consequences:** CLIهای موجود و اتوماسیون بدون تغییر کار می‌کنند؛ خروجی
  ساختاریافته (`status --json`) پایهٔ اتوماسیون آینده است. PowerShell parity
  عمداً عقب‌تر است و دلیلی برای شکستن رفتار Windows نیست. بازنویسی Domain در
  Bash ممنوع است و همهٔ تغییرات Config از طریق mutation تراکنشی Python انجام
  می‌شود.

## ADR-046 — fallback متنی دکمه‌های URL در مرز User API

- **Status:** Accepted
- **Context:** T077 دکمه‌های `KeyboardButtonUrl` را تا Publication payload حفظ
  می‌کرد، اما Fakeهای Adapter فقط دریافت آرگومان `buttons` را می‌سنجیدند.
  Telegram/Telethon keyboard را فقط برای Bot account پشتیبانی می‌کند؛ انتشار
  نهایی پروژه عمداً با User account انجام می‌شود تا Entity و Premium/Custom
  Emoji حفظ شوند، پس markup در مقصد ظاهر نمی‌شد.
- **Decision:** مدل و persistence مستقل `TelegramUrlButton` حفظ می‌شود، اما
  Publisher فوری و Native Scheduler ردیف‌های آن را درست پیش از User API به
  خطوط مرتب `label: URL` در انتهای متن یا Caption تبدیل می‌کنند و `buttons`
  ارسال نمی‌کنند. حد UTF-16 پیام/Caption پیش از شبکه fail-closed کنترل می‌شود.
- **Consequences:** لینک proxy در مقصد قابل‌مشاهده و قابل‌کلیک می‌ماند و
  offset Entityهای قبلی تغییر نمی‌کند. callback، Login، WebApp و دادهٔ opaque
  منبع همچنان تفسیر نمی‌شوند. Post legacy فاقد `inline_keyboard` چیزی برای
  بازیابی ندارد و migration یا refetch خودکار انجام نمی‌شود.

## ADR-048 — انصاف دو‌کلاسی صف Candidate پاک‌سازی Media

- **Status:** Accepted
- **Context:** در Production با `media.retention_days = 1`، ترتیب Candidate بر
  پایهٔ `_id` باعث شد مرجع‌های همیشه deferشده در ابتدای صف برگردند و در هر Cycle
  سقف bounded را مصرف کنند؛ هزاران رکورد منقضی و unreferenced پشت آن‌ها بدون
  هیچ تلاش پاک‌سازی باقی ماندند و اجرای دستی صف را آزاد کرد. یک sort تک‌پرسشی بر
  پایهٔ `cleanup_next_check_at` هم مسئله را کامل حل نمی‌کند: چون
  `media_expires_at` در index نیست، در یک نصب واقعی با جمعیت بزرگ Media تازه،
  پلن انتخابی به مدل هزینهٔ MongoDB وابسته می‌شود و ممکن است جمعیت تازه را اسکن
  کند.
- **Decision:** انتخاب Candidate به دو کلاس صریح و دو Query جدا تقسیم می‌شود:
  کلاس هرگز-بررسی‌نشده (`cleanup_next_check_at: None` که هم `null` صریح و هم
  فیلد غایب را می‌گیرد) با ترتیب `_id` و استفاده از indexهای موجود مرزدار روی
  انقضا؛ و کلاس retry موعد-رسیده (`cleanup_next_check_at: {$lte: now}` که به
  دلیل type-bracketed بودن مقایسه با datetime هرگز `null`/غایب را نمی‌گیرد) با
  ترتیب `cleanup_next_check_at`/`_id` و index افزودنی
  `ix_media_cleanup_fairness_v4` = `(cleaned_at, cleanup_next_check_at, _id)`.
  نتیجهٔ کلاس اول سپس کلاس دوم با بودجهٔ باقی‌مانده بازگردانده می‌شود.
- **Reason:** رفع گرسنگی قطعی، حفظ determinism داخل هر کلاس، محدود ماندن هر دو
  Query به جمعیت منقضی، و داشتن یک Query بدون SORT برای retryها؛ همه بدون
  بزرگ‌کردن Batch، بدون حذف سقف Cycle Worker و بدون backfill یا migration مخرب.
- **Consequences:** هرگز-بررسی‌نشده‌ها همیشه پیش از retryها بررسی می‌شوند،
  کلاس هرگز-بررسی‌نشده یک top-k sort محدود روی جمعیت منقضی دارد و کلاس retry
  کاملاً index-served است. دو کلاس disjoint هستند و هر رکورد در هر Batch حداکثر
  یک بار برمی‌گردد. رکوردهای legacy فاقد `cleanup_next_check_at` در کلاس پیش‌تاز
  قرار می‌گیرند. رفتار و پلن این دو Query با Test روی MongoDB آزمایشی و یک
  Dataset با اندازهٔ Production اثبات می‌شود؛ تغییر این سیاست باید صریح و مستند
  باشد.

## ADR-049 — انقضای Approval مرجع محافظ Media را آزاد می‌کند

- **Status:** Accepted
- **Context:** بررسی مرجع Approval تمام‌شده فقط `status == "completed"` و فعال
  بودن Post را می‌سنجید. در Production، ۳۲۵۴ Approval تمام‌شده که چرخهٔ عمر
  تأییدشان صریحاً منقضی شده بود (`approval_expired = True`) Media را تا پایان
  پنجرهٔ مستقل ۱۴روزهٔ Post زنده نگه می‌داشتند، در حالی که
  `MongoOperationalApprovalRepository.is_actionable()` همان رکوردها را
  غیرقابل‌اقدام می‌دانست.
- **Decision:** مرجع Approval تمام‌شده فقط با شرط
  `"approval_expired": {"$ne": True}` محافظت می‌کند. مقدار `True` آزاد می‌کند،
  مقدار `False` و فیلد غایب legacy همچنان محافظت می‌کنند. مرجع‌های غیرterminal
  (`pending`، `claimed`، `retry`) و بررسی Post فعال دست‌نخورده می‌مانند.
- **Reason:** هم‌راستایی مرجع Media با مرز واقعی قابل‌اقدام بودن Approval،
  بدون تغییر Retention چهارده‌روزهٔ Post و بدون بازنویسی رکورد تاریخی Approval.
- **Consequences:** Media پس از پایان پنجرهٔ اقدام مدیریتی و در اولین تلاش
  واجدشرایط پاک می‌شود، اما فقط اگر هیچ مصرف‌کنندهٔ پایدار دیگری (Media تازه،
  Album/preparation، Publication، Schedule، Native Schedule، Advertisement یا
  Approval غیرterminal) آن را لازم نداشته باشد. Post همچنان به‌تنهایی داخل
  پنجرهٔ ۱۴روزه منقضی نمی‌شود و هیچ Backfill یا حذف گروهی انجام نمی‌شود.
- **Race audit:** مسیر باقی‌ماندهٔ حذف پیام Approval پس از `approval_expired=True`
  فقط به شناسهٔ پیام وابسته است: `CleanupExpiredApprovals._process_claim`
  نخست `expire_ui` را commit می‌کند و سپس برای هر message id فقط
  `ApprovalMessageDeleteGateway.delete_approval_message(chat_id, message_id)` را
  صدا می‌زند که در
  `infrastructure/telegram/bot/adapter.py::delete_approval_message` به
  `Bot.delete_message(chat_id, message_id)` نگاشت می‌شود. هیچ Storage، مسیر
  Media یا upload محلی در این مسیر وجود ندارد؛ پس پاک‌شدن همزمان فایل محلی
  امن است. تحویل تمام‌شده نیز دوباره claim نمی‌شود، چون `claim_ready` فقط
  `pending`، `retry` موعد-رسیده و `claimed` با lease منقضی را می‌گیرد.

## ADR-050 — هویت تحویل Approval در مرز آماده‌شدن ساخته می‌شود و polling هرگز تاریخی اسکن نمی‌کند

- **Status:** Accepted
- **Context:** در Production،
  `MongoOperationalApprovalRepository.claim_ready()` در هر poll هر ۵ ثانیه کل
  `content_preparations` آماده را اسکن می‌کرد و برای هر رکورد یک تلاش
  `insert_one` و یک `update_one` انجام می‌داد. با ۵۰۰۰+ آمادهٔ تاریخی این کار
  حدود ۴۰–۷۰٪ یک CPU روی `approval-bot` و ترافیک داخلی ~۸۵/۱۵۴ GB در چهار روز
  بین هر approval-bot و MongoDB تولید می‌کرد؛ هیچ‌کدام از این هزینه‌ها به تعداد
  کار واقعی وابسته نبود.
- **Decision:** هویت durable هر تحویل (`approval_deliveries._id = post_id`) دقیقاً
  در مرز آماده‌شدن پایدار ساخته می‌شود: `PreparePostPipeline` پس از
  `mark_preparation_ready` — که اکنون timestamp آماده‌شدن canonical را برمی‌گرداند —
  `ReadyApprovalOutbox.ensure_delivery` را با همان مقدار صدا می‌زند. این upsert
  فقط با `$setOnInsert` روی `_id` می‌نویسد، idempotent و safe تحت اجرای تکراری و
  هم‌زمان است و هیچ status، پیشرفت یا ordering موجودی را بازنویسی نمی‌کند.
  `claim_ready()` فقط یک `find_one_and_update` ایندکس‌شده روی
  `approval_deliveries` است و مجاز نیست `content_preparations` را بخواند،
  بشمارد یا بنویسد. برای آماده‌های legacy، `ApprovalOutboxReconciliationLoop` یک
  catch-up محدود، watermark-محور و restart-safe اجرا می‌کند که watermark پایدار
  خود را در `approval_outbox_state` نگه می‌دارد.
- **Reason:** حذف کامل وابستگی هزینهٔ idle poll به تاریخ، بدون حذف دوام، retry،
  lease یا مسیر بازیابی و بدون migration دستی مخرب. وابسته‌کردن cost به کار واقعی
  به‌جای اندازهٔ دیتابیس، تنها اصلاح علت ریشه‌ای است؛ افزایش
  `approval_delivery_poll_seconds` فقط Frequency را کم می‌کند و O(N) باقی می‌ماند.
- **Consequences:** `ensure_delivery` بخشی از قرارداد
  `OperationalApprovalRepository` نیست بلکه Protocol جداگانهٔ `ReadyApprovalOutbox`
  است تا نوشتن هویت به مسیر آماده‌سازی تزریق شود. reconciliation فقط در
  `approval-bot` اجرا می‌شود و در هر pass حداکثر یک batch (پیش‌فرض `200`) را
  می‌خواند؛ pass بدون کار صفر نوشتن و صفر event دارد. index
  `ix_content_preparation_readiness_v1` روی `(ready_at, _id)` تنها ساختمان
  افزودنی موردنیاز این اسکن مرزدار است. مطابق این ADR، بازگرداندن هر Query
  `content_preparations` به مسیر hot polling یک Regression است و Test دارد.

## ADR-051 — Restart محدود برای خطای Startup گذرا و توقف قطعی برای خطای دائمی

- **Status:** Accepted
- **Context:** یک نصب Production با `restart: unless-stopped` روی
  `telegram-assist-mehrdadproxy-runtime-1` به‌دلیل `TelegramPremiumRequiredError`
  حدود ۲۸٬۷۷۶ بار در چهار روز restart شد. خطای Premium یک خطای پیکربندی دائمی و
  غیرقابل‌retry است، اما Docker نمی‌تواند کلاس exception را تشخیص دهد و
  `unless-stopped` بین خطای دائمی و گذرا تفاوت نمی‌گذارد.
- **Decision:** قرارداد Process/Container سه لایه دارد: (۱) exit code پایدار `4`
  برای خطای Startup دائمی که بر پایهٔ category اعلام‌شدهٔ خود خطا تعیین می‌شود؛
  (۲) `telegram_assist_bot.container_entrypoint` که فقط exit code `4` را به توقف
  تمیز (exit `0`) نگاشت می‌کند و یک event `container_terminal_startup_failure`
  در سطح `CRITICAL` ثبت می‌کند؛ (۳) سیاست `restart: on-failure:20` برای سه Service
  برنامه که restart خطاهای گذرا را محدود و backoff-دار نگه می‌دارد.
- **Reason:** تصمیم‌گیری بر پایهٔ نوع خطا باید در Application باشد، نه در Docker؛
  در همان حال هیچ خطای ناشناخته‌ای نباید مسیر بازیابی زیرساختی را از دست بدهد.
  classification فقط category خود خطا را می‌پذیرد و errorهای ناشناخته همیشه
  transient می‌مانند تا توقف دائمی اشتباه رخ ندهد.
- **Consequences:** sleep مصنوعی در Application حل نیست؛ Docker signal و lifecycle
  دست‌نخورده می‌ماند. هزینهٔ پذیرفته‌شده: سیاست `on-failure` در Restart خودکار
  Docker Daemon شرکت نمی‌کند، بنابراین پس از Reboot سرور Serviceها باید با
  `tabctl start` یا `docker compose up -d` بالا بیایند؛ این مورد در
  `docs/OPERATIONS.md` مستند شده است. هر خطای Startup جدید باید category خود را
  صریح اعلام کند، وگرنه transient تلقی می‌شود.

## ADR-052 — Healthcheck دیتابیس ارزان و reaped باقی می‌ماند

- **Status:** Accepted
- **Context:** Healthcheck پیشین هر ۵ ثانیه یک Process کامل `mongosh` با Ping
  اجرا می‌کرد؛ در دو نصب Production این کار روزانه ده‌ها هزار Process کوتاه‌عمر
  و تعدادی `<defunct>` روی Host تولید می‌کرد. Healthcheck همان لحظه‌ای که CPU و
  I/O سرور اشباع بود، به فشار اضافه دامن می‌زد.
- **Decision:** فاصلهٔ پایدار به `30s` با `timeout: 10s`، `retries: 5` و
  `start_period: 60s` تغییر می‌کند و تشخیص سریع Startup با `start_interval: 2s`
  حفظ می‌شود. `mongosh ping` همان دستور باقی می‌ماند (تنها مکانیزم قابل‌اعتماد در
  Image رسمی MongoDB برای این نسخه) و `init: true` روی Service دیتابیس اضافه می‌شود
  تا Processهای کوتاه‌عمر reap شوند.
- **Reason:** کاهش حدود شش‌برابری تعداد Process در حالت پایدار بدون افزودن تأخیر
  Startup غیرقابل‌قبول و بدون تضعیف معناداری Healthcheck؛ Healthcheck هنگام
  در‌دسترس‌نبودن واقعی MongoDB همچنان fail می‌شود.
- **Consequences:** `start_interval` نیازمند Docker Engine و Compose امروزی است؛
  این Repository همان نسخه‌ها را از طریق Installer رسمی خود نصب و در Gate
  پذیرش اعتبارسنجی می‌کند. Zombieهای دیده‌شده به‌عنوان پیامد اثبات‌شدهٔ انحصاری
  Healthcheck فرض نشدند؛ `init: true` به‌عنوان reaper قطعی اضافه شد.

## ADR-053 — پنجرهٔ Guard ترمیم Outbox و بازیابی Reboot در لایهٔ Host

- **Status:** Accepted.
- **Context:** پس از حذف اسکن تاریخی از `claim_ready()`، ترمیم هویتی که نوشتن
  درون‌خطی‌اش بلافاصله پس از آماده‌شدن شکست خورده است نمی‌تواند به اسکن دوره‌ای
  تکیه کند. همچنین سیاست `restart: on-failure:20` که restart storm را می‌بندد در
  Restart خودکار Docker Daemon شرکت نمی‌کند.
- **Decision:** Reconciliation فقط آماده‌های قدیمی‌تر از
  `now - approval_outbox_reconcile_guard_seconds` (پیش‌فرض `300`) را اسکن می‌کند؛
  watermark هرگز داخل این پنجره جلو نمی‌رود و اگر guard بزرگ‌تر شود و watermark
  داخل یا جلوتر از پنجرهٔ جدید بیفتد، همان pass یک‌بار watermark را به مرز پنجره
  برمی‌گرداند. بازیابی Reboot به لایهٔ Host منتقل می‌شود:
  `deploy/systemd/telegram-assist-boot.service` (از نوع `oneshot`) و
  `deploy/boot_recovery.sh` برای هر Instance یک `docker compose up -d` ایدمپوتنت
  می‌زنند.
- **Reason:** Markerهای تازه همیشه جلوتر از watermark می‌مانند، پس هویت گم‌شده در
  یکی از passهای بعدی ساخته می‌شود و هیچ تأییدیه‌ای گم نمی‌شود، درحالی‌که حجم اسکن
  به نرخ ورودی نزدیک پنجره محدود می‌ماند. بازیابی Reboot هم بدون بازگرداندن حلقهٔ
  بی‌پایان ممکن می‌شود.
- **Consequences:** `approval_outbox_reconcile_guard_seconds` کلید Config جدید است
  (بازهٔ `0` تا `86400`، پیش‌فرض `300`؛ مقدار `0` حالت forward-only قدیمی را حفظ
  می‌کند). passهای re-verify که هویتی نمی‌سازند هیچ eventی ثبت نمی‌کنند تا لاگ در
  حالت پایدار ساکت بماند. Unit بازیابی با `systemctl enable` نصب می‌شود و سیاست
  Compose بدون تغییر (`on-failure:20`) می‌ماند.

## ADR-054 — Terminal orphan sync and independent approval background recovery

- **Status:** Accepted.
- **Context:** Original posts expire under TTL while approval/publication history
  remains. A generic loader ValueError could terminate sync and all Bot polling.
  A cleanup signal also returned 0, which `on-failure:20` correctly left stopped.
- **Decision:** Retire missing-original sync atomically using owner/version/live
  lease and additive terminal metadata, without deleting or rewriting publication
  history. Missing preparation with a surviving original remains recoverable.
  Retry each approval background lifetime independently within a three-start
  budget, then suspend it with CRITICAL visibility while polling stays available.
  Cleanup cycles retry three times; exhausted cycles and signal shutdown exit 3.
- **Consequences:** Historical callbacks become non-actionable. Status updates
  from publishers still persist without re-enabling orphan sync. Operators must
  fix the underlying fault and restart suspended approval workers. Explicit
  Docker stops stay stopped; externally delivered signals become restartable.
  Existing data/session formats and bounded restart policy need no destructive
  migration. The signal sender cannot be identified from the old log.

## ADR-055 — Durable ingestion dispositions and acknowledged history cursors

- **Status:** Accepted.
- **Context:** An oversized history item propagated through ingestion into an
  unbounded whole-source retry; completed messages still repeated media and
  preparation work. A max-ID checkpoint alone would lose older pages and albums.
- **Decision:** Stream exclusive descending-ID pages, acknowledge them through
  source-revision CAS, and schedule page-limited continuations fairly. Persist
  permanent item dispositions before advancing; retry only the failed bounded
  operation with jitter and server-respecting FloodWait. Keep live ingestion
  independent of the history watermark.
- **Decision:** Reuse durable preparation readiness/outbox state for the fast
  path. Lease incomplete work, consume media attempts before external operations,
  and terminalize oversized/permanent/exhausted operations. Explicit local
  `media-retry` rechecks an active configured administrator and every affected
  destination, retains rejection audit and queues the saved original DTO.
- **Decision:** Coalesce same-item callers with weakly held process-local locks;
  otherwise an active durable attempt could be mistaken for FloodWait by its
  concurrent peer. No result/completion/authorization cache is introduced.
  MongoDB stage leases and unique indexes remain authoritative across processes.
- **Consequences:** New checkpoint/failure collections use unique `_id` keys;
  recovery/hold indexes and a snapshot-only TTL are additive. Full source payload
  snapshots expire with Posts, not durable preparation/publication history.
  Album holds are snapshot-scoped and installed before listeners. Readiness
  remains an anchor-only concept; member completion is separately acknowledged.
  An abrupt worker death can hold a Post lease for up to one hour. Rollback
  readers may ignore additive state but reintroduce the original CPU defect;
  a rollback must leave the affected runtime stopped.

## ADR-056 — Native-cycle transport recovery and scoped Kingofilter supervision

- **Status:** Accepted.
- **Context:** Kingofilter native scheduling let PyMongo NetworkTimeout escape
  from claim operations outside its transport handlers. Critical-task supervision
  correctly stopped the process, but the previous rollout's observation-only
  restart=no pin then prevented recovery.
- **Decision:** Retry only classified transient transport failures around the
  whole native scheduling cycle, with capped exponential jitter, FloodWait
  minimums and prompt cancellation. Keep SDK knowledge in the composition root.
  Preserve durable request uncertainty across lost acknowledgements; never replay
  ambiguous Telegram sends or replace the shared session/client.
- **Decision:** Do not use unless-stopped: it restarts even exit zero and defeats
  ADR-051's permanent-authentication stop contract. Restore on-failure:20 for only
  Kingofilter runtime and use a dedicated enabled systemd oneshot for host/Docker
  recovery. A marker makes legacy boot recovery exclude only that runtime.
  Persistent administrative shutdown disables/stops the dedicated unit.
- **Consequences:** Other instances and worker restart policies remain unchanged.
  Docker bounds crash pressure; permanent startup failures stay stopped until an
  explicit start or the next enabled host/daemon recovery event. The session lock
  protects one shared filesystem, not cloned sessions on another host. Explicit
  unknown publication outcomes remain operator-review items, never auto-resends.

T105 adds recovery inside the runtime process for known transient Telegram
startup or disconnect failures. The process waits for ownership release before
creating a new lifecycle. Docker remains the bounded crash guard for unrelated
or unknown failures, and the systemd unit retains responsibility for host/daemon
boot. This division preserves permanent exits and explicit administrative stops.
