# Claimward — المستخلصات الشهرية

برنامج المكتب الفني للمقاول لعمل المستخلص الشهري للمالك: استيراد
المقايسة من إكسيل، إدخال حصر الشهر بندًا بندًا، أوامر التغيير
المعتمدة، حساب السابق والحالي والتراكمي والمحتجز واسترداد الدفعة
المقدمة وغرامة التأخير، إخراج المستخلص مع كشوف الحصر، تسجيل خصم
استشاري المالك بمقداره وسببه — والمستخلص التالي يبدأ من **المعتمد**
لا من المطلوب — ثم المستخلص الختامي آخر المشروع.

Claimward is the contractor's technical-office program for the monthly
payment claim to the owner: BOQ import from Excel, item-by-item measured
quantities, approved variation orders, previous/current/cumulative with
retention, advance-payment recovery and delay damages, the claim pack
with measurement sheets, the owner's consultant's deduction recorded
with its amount and reason — the next claim starts from **certified**,
not claimed — and the final claim at project end.

## التقريب التراكمي وتغيير الفئة — Cumulative rounding and rate changes

قيمة البند التراكمية = الكمية التراكمية × الفئة مقرّبة بقاعدة
تقريب العقد المختارة، وقيمة الشهر الحالي = التراكمي ناقص السابق
المعتمد. السابق المعتمد ثابت زي ما اتعتمد ومابيتحسبش تاني، فقرش
التقريب مايضيعش ولا يتكرر بين الشهور، وأي فرق قرش من حساب قديم
يظهر مرة واحدة في حالي المستخلص الجاي. لو فئة البند اتغيرت بأمر
تغيير معتمد، كل فئة ليها جزءها: التراكمي مجموع الأجزاء (كمية كل
فئة × فئتها، وكل جزء يتقرّب بقاعدة العقد لوحده)، والكميات المعتمدة
قبل التغيير تفضل بفئتها القديمة إلا لو قرار التعديل المعتمد قال
صراحة إنه يشملها — وساعتها الفرق على الكميات المعتمدة قبل كده
يظهر سطرًا مسمّى برقم أمر التغيير ومرجع اعتماده في المستخلص الجاي،
والمستخلص المعتمد القديم مايتغيرش. نقص الكمية (خصم أو تصحيح)
بينقص من أحدث جزء فئة الأول. دي قاعدة حددها المستخدم للبرنامج؛
مفيش مصدر منشور بيفرضها، وقاعدة التقريب نفسها اختيار المستخدم
في إعدادات العقد. ولو أجزاء بند قديم ما طابقتش المعتمد، الصفحات
تفتح بتنبيه باسم البند والرقمين وإيه اللي يتصلّح، والرفض بالاسم بس
وقت حساب أو تقديم أو اعتماد مستخلص فيه البند.
(Cumulative amount = cumulative quantity x rate, rounded by the
contract's chosen rounding rule; current = cumulative minus the
previously certified amount, which stays frozen exactly as certified.
A rate change splits the item into one part per rate, each part
rounded by the contract rule separately; quantities certified before
the change stay at the old rate unless the approved amendment
decision explicitly includes them, in which case the difference is a
named line, labelled with the variation order and its approval
reference, in the next claim. A quantity reduction comes off the
most recent rate part first. This is a user-determined rule for the
program; no published source imposes it, and the rounding rule
itself is the user's contract setting. Claims certified before rate
parts were recorded are rebuilt from the approved claim chain
itself — each claim's movement at the rate printed in it, deductions
off the last part — and if the rebuilt amount differs from the
approved amount by more than one piastre of rounding per certified
claim, no split is guessed: every page still opens with a warning
naming the item, both numbers and what to correct, and only
calculating, submitting or certifying a claim containing that item
is refused by name. The value of
a consultant quantity deduction is that same cumulative-amount
movement, never quantity x rate alone.)

## الإعداد والتشغيل — Setup and running

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock
.venv/bin/python -m claimward
```

على ويندوز (Windows):

```bat
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.lock
.venv\Scripts\python -m claimward
```

ثم افتح <http://127.0.0.1:8762>. المنفذ يتغيّر بـ`CLAIMWARD_PORT`،
وواجهة الربط بـ`CLAIMWARD_HOST`، ومكان قاعدة البيانات (SQLite)
بـ`CLAIMWARD_DB` (الافتراضي `claimward.db` في مجلد التشغيل)؛
الثلاثة موثّقون في `.env.example`. قيمة `CLAIMWARD_PORT` الغلط
(نص أو رقم بره 0–65535) بتترفض بالاسم قبل ما أي حاجة تشتغل
ومفيش قاعدة بتتخلق، ولو `CLAIMWARD_HOST` غلط أو المنفذ مستخدم
أصلًا (نسخة تانية شغالة) الرفض بيبقى بالاسم برضه قبل فتح القاعدة. المكتبتان خارج مكتبة بايثون
القياسية هما openpyxl لقراءة `.xlsx` وstructlog لسجل JSON منظم
(بدء التشغيل وكل طلب بطريقته ومساره وحالته، من غير محتويات
الفورمات ولا أسماء السجلات)، بإصدارين مقفولين في
`requirements.lock` ومن PyPI. فحص الصحة للمسؤول أو الحاوية:
`GET /healthz` يرد `{"status": "ok", "database": "ok"}`.
و`GET /metrics` يعرض عدّادات التشغيل بصيغة Prometheus (طلبات
بالطريقة والحالة، مدة، قاعدة شغالة وإصدار مخططها، وأخطاء غير
متوقعة بنوع الاستثناء بس): تتبّع الأخطاء محلي جوه العملية (آخر
50: وقت وطريقة ومسار بأرقام السجلات مخفية ونوع)، من غير خدمة
خارجية ومن غير رسالة الاستثناء ولا محتويات فورم ولا اسم سجل.
الخطأ غير المتوقع يرد 500 مسمّى بدل ما الاتصال يقع.
وفيه `Dockerfile` (اعتماديات مقفولة، مستخدم غير root،
healthcheck على `/healthz`، والقاعدة على volume ‏`/data`).
ألوان الشاشة بتباين WCAG 2.1 AA: النص 4.5:1 على الأقل وحدود
الحقول والتنبيهات 3:1 على الأقل
(<https://www.w3.org/TR/WCAG21/#contrast-minimum>). والنسخة المطبوعة
تحتفظ بخلفية سطر العناوين وصناديق التنبيه وحدود جداول واضحة،
والروابط تُطبع بلون النص لا أزرق المتصفح.

Then open <http://127.0.0.1:8762>. Override the port with
`CLAIMWARD_PORT`, the bind interface with `CLAIMWARD_HOST`, and the
SQLite database path with `CLAIMWARD_DB` (default `claimward.db`);
all three are documented in `.env.example`. A bad `CLAIMWARD_PORT`
(text, or a number outside 0–65535) is refused by name before
anything starts and no database is created, and a bad
`CLAIMWARD_HOST` or a port already in use (a second instance) is
likewise refused by name before the database is opened. The non-stdlib
dependencies are openpyxl for reading `.xlsx` and structlog for
structured JSON logs (startup and each request's method, path and
status; never form contents or record names), pinned in
`requirements.lock` from PyPI. Operator/container healthcheck:
`GET /healthz` answers `{"status": "ok", "database": "ok"}`.
`GET /metrics` renders operator counters in Prometheus text format
(requests by method/status, duration, database up and schema
version, unexpected errors by exception type only): error tracking
is local to the process (the last 50: time, method, path with
record ids redacted, type), with no external service and no
exception message, form contents, or record name. An unexpected
error answers a named 500 instead of dropping the connection.
A `Dockerfile` is included (locked dependencies, non-root user,
healthcheck on `/healthz`, database on the `/data` volume).
Screen colours meet WCAG 2.1 AA contrast: text at least 4.5:1
and form-control and alert borders at least 3:1
(<https://www.w3.org/TR/WCAG21/#contrast-minimum>). The printed copy
keeps the header-row and alert-box fills and clear table gridlines,
and links print in the body text colour, not browser blue.

نسختان من البرنامج على نفس ملف القاعدة تنتظران بعضهما؛ وإن ظلّت
القاعدة مقفولة في نسخة أخرى رُفض الحفظ بالاسم ولم يُحفظ شيء،
فتعيد المحاولة من الشاشة. Two copies on one database file wait for
each other; if the database stays locked in the other copy the save
is refused by name, nothing is saved, and you retry from the screen.

### المتطلبات وأول أمر — Requirements and first command

يلزم Python 3.10 أو أحدث (الفحص الآلي على 3.10 و3.11 و3.12).
أول ما مستخدم جديد يكتبه من مجلد البرنامج هو الثلاثة أسطر
اللي فوق: إنشاء `.venv`، تثبيت الاعتماديات المقفولة من
`requirements.lock`، ثم `.venv/bin/python -m claimward`
(وعلى ويندوز `.venv\Scripts\python -m claimward`) وفتح
<http://127.0.0.1:8762>. قاعدة البيانات SQLite بتتخلق لوحدها
أول تشغيل في المكان اللي `CLAIMWARD_DB` بيقوله. ولو الحزمة
اتثبّتت كحزمة، أول أمر `claimward --help` بيطبع الاستخدام
و`claimward --version` بيطبع النسخة، من غير ما يشغّلوا الخادم.

Python 3.10 or newer is required (CI checks 3.10, 3.11 and
3.12). The first thing a new user types, from the program
folder, is the three lines above: create `.venv`, install the
locked dependencies from `requirements.lock`, then
`.venv/bin/python -m claimward` (on Windows,
`.venv\Scripts\python -m claimward`) and open
<http://127.0.0.1:8762>. The SQLite database is created on
first run at the path `CLAIMWARD_DB` names. Installed as a
package, the first command `claimward --help` prints usage and
`claimward --version` prints the version, starting nothing.

### بدائل التشغيل — Other ways to run it

- **Docker Compose**: `docker compose up --build` ثم افتح
  <http://127.0.0.1:8762>. القاعدة على volume اسمه
  `claimward-data` فبتفضل بعد إعادة بناء الحاوية.
  (`docker compose up --build`, then open the same address;
  the database is on the `claimward-data` volume and survives
  rebuilds.)
- **Devcontainer**: افتح المجلد في محرر بيدعم devcontainers؛
  ملف `.devcontainer/devcontainer.json` بيجهّز Python 3.12
  ويثبّت `requirements.lock` و`requirements-dev.lock` في
  `.venv` وبيمرّر المنفذ 8762. (Open the folder in an editor
  with devcontainer support; `.devcontainer/devcontainer.json`
  provides Python 3.12, installs both lock files into `.venv`,
  and forwards port 8762.)
- **للتطوير والاختبار**: بيئة الاختبار الكاملة بتتثبت بالقفلين مع
  بعض `.venv/bin/pip install -r requirements.lock -r requirements-dev.lock`
  وبعدين شغّل الاختبارات زي قسم «الاختبارات» تحت؛ وقفل التطوير لوحده
  كمان مكتمل لأنه شايل دبابيس التشغيل (`openpyxl` و`et-xmlfile`
  و`structlog`) بنفس إصدارات قفل التشغيل، لأن الاختبارات بتستوردها.
  (For development, the full-test environment installs both locks
  together: `.venv/bin/pip install -r requirements.lock -r requirements-dev.lock`,
  then run the tests as in the Tests section below; the dev lock
  alone is also self-contained because it carries the runtime pins
  `openpyxl`, `et-xmlfile` and `structlog` at the same versions as
  the runtime lock, since the tests import them.)

المتغيرات الثلاثة بس هي اللي البرنامج بيقراها
(`CLAIMWARD_HOST` و`CLAIMWARD_PORT` و`CLAIMWARD_DB`)،
وموثّقة بقيمها الافتراضية في `.env.example`؛ مفيش متغير
رابع مخفي. (Those three variables are the only ones the
program reads; they are documented with their defaults in
`.env.example`, and there is no hidden fourth one.)

### الاعتماديات وتدقيقها وتحديثها — Dependencies, audit and updates

الاعتماديتان الوحيدتان وقت التشغيل مقفولتان في `pyproject.toml`
بإصدارين بالضبط: `openpyxl==3.1.5` و`structlog==26.1.0`، وكل
الاعتماديات (تشغيل وتطوير) من PyPI بس وبتتثبت في `.venv` الخاصة
بالبرنامج، من غير sudo. ملفات القفل ثلاثة: `requirements.lock`
لوقت التشغيل (ومعاه `et-xmlfile` التابعة لـopenpyxl)،
و`requirements-dev.lock` لأدوات التطوير (ruff وmypy وpip-audit
وcoverage وpylint وتوابعها، ومعاها دبابيس التشغيل بنفس الإصدارات
عشان بيئة الاختبار الكاملة تبقى مكتملة من القفلين أو من قفل
التطوير لوحده)، و`uv.lock` لنفس الإصدارات بصيغة uv.
الفحص الآلي في كل تغيير بيشغّل `uv lock --check` عشان يتأكد إن
`uv.lock` مطابق لـ`pyproject.toml`، و`pip-audit -r requirements.lock`
عشان يدقّق اعتماديات التشغيل المقفولة ضد الثغرات المعروفة، ولو
طلعت ثغرة أو القفل مش مطابق الفحص بيقع. وDependabot مهيأ أسبوعيًا
لـpip ولـgithub-actions في `.github/dependabot.yml`؛ مقترحاته
لا تُطبَّق تلقائيًا، بتتراجع وتعدّي الفحص الآلي الأول. تحديث
اعتمادية بإيد المسؤول يعني: غيّر الإصدار المقفول في
`pyproject.toml`، حدّث ملفات القفل الثلاثة لنفس الإصدارات، شغّل
`pip-audit -r requirements.lock` والاختبارات، وبعدين ادمج.

The only runtime dependencies are pinned exactly in
`pyproject.toml`: `openpyxl==3.1.5` and `structlog==26.1.0`. Every
dependency (runtime and development) comes from PyPI only and is
installed into the program's own `.venv`, without sudo. There are
three lock files: `requirements.lock` for runtime (including
`et-xmlfile`, which openpyxl needs), `requirements-dev.lock` for
the development tools (ruff, mypy, pip-audit, coverage, pylint and
their transitive dependencies, plus the runtime pins at the same
versions so the full-test environment is self-contained from both
locks together or the dev lock alone), and `uv.lock` carrying the same
versions in uv's format. CI runs `uv lock --check` to prove
`uv.lock` matches `pyproject.toml`, and
`pip-audit -r requirements.lock` to audit the locked runtime
dependencies against known vulnerabilities; a vulnerability or a
stale lock fails the build. Dependabot is configured weekly for
pip and for github-actions in `.github/dependabot.yml`; its
proposals are not applied automatically — they are reviewed and
must pass CI first. Updating a dependency by hand means: change
the pinned version in `pyproject.toml`, bring all three lock files
to the same versions, run `pip-audit -r requirements.lock` and
the tests, then merge.

## المعمارية والمراقبة — Architecture and observability

البرنامج عملية واحدة محلية على جهاز المكتب الفني، وطبقاته:
`claimward/web.py` وروتس `claimward/routes/` بيستقبلوا الطلب
ويوزّعوه، وصفحات `claimward/pages/` بترسم الشاشات والفورمات،
وموديولات `claimward/store*.py` هي اللي بتكتب وتقرا قاعدة
SQLite (ملف واحد، والمخطط بيترقّى خطوات مرقّمة عند الفتح).
كل شاشة مستند عربي واحد من اليمين لليسار (`lang='ar'
dir='rtl'`)، والأرقام جواها معزولة من الشمال لليمين
(`direction:ltr` مع `unicode-bidi:isolate`) عشان النص العربي
اللي حواليها ما يعيدش ترتيب رقم — خصوصًا السالب.
و`claimward/domain.py` بيحسب المستخلص. الفلوس `Decimal` من
أولها لآخرها وبتتخزن TEXT في القاعدة، فمفيش float بيلمس مبلغ.
مفيش خادم خارجي ولا حساب سحابي: البيانات على الجهاز، والنسخ
الاحتياطي ملف القاعدة نفسه.

للمسؤول عن التشغيل ثلاث إشارات، وكلها من نفس العملية:

- **الصحة**: `GET /healthz` يرد
  `{"status": "ok", "database": "ok"}` لما القاعدة ترد.
- **المقاييس**: `GET /metrics` يعرض عدّادات بصيغة Prometheus
  النصية: `claimward_http_requests_total` بالطريقة والحالة،
  ومدة الطلبات، و`claimward_database_up` وإصدار مخطط القاعدة،
  و`claimward_process_uptime_seconds`، والأخطاء غير المتوقعة
  `claimward_unexpected_errors_by_type_total` بنوع الاستثناء بس.
- **تتبّع الأخطاء محلي**: آخر 50 خطأ غير متوقع بيتحفظوا جوه
  العملية (وقت وطريقة ومسار بأرقام السجلات مخفية ونوع
  الاستثناء)، وبيتكتبوا في سجل JSON منظم (structlog) مع بدء
  التشغيل وكل طلب بطريقته ومساره وحالته. من غير خدمة خارجية،
  ومن غير رسالة الاستثناء ولا محتويات فورم ولا اسم سجل، فمفيش
  بيانات مقاول بتطلع من الجهاز. العدّادات وآخر الأخطاء في
  الذاكرة وبيتصفّروا مع إعادة تشغيل العملية؛ سجل JSON هو
  اللي بيبقى لو اتحفظ بره. الخطأ غير المتوقع يرد 500 مسمّى
  بدل ما الاتصال يقع، والمسؤول يشوفه في العدّاد والسجل.

Claimward is one local process on the technical-office machine.
Its layers: `claimward/web.py` and the `claimward/routes/`
modules receive and dispatch requests, the `claimward/pages/`
modules render screens and forms, the `claimward/store*.py`
modules read and write the SQLite database (one file, schema
upgraded in numbered steps on open), and `claimward/domain.py`
computes the claim. Every screen is one Arabic right-to-left
document (`lang='ar' dir='rtl'`), and figures inside it are
left-to-right isolated (`direction:ltr` with
`unicode-bidi:isolate`) so the surrounding Arabic cannot reorder
a number, a negative one above all. Money is `Decimal` end to end and stored as
TEXT, so no float ever touches an amount. There is no external
server or cloud account: the data stays on the machine, and the
backup is the database file itself.

The operator gets three signals, all from the same process:

- **Health**: `GET /healthz` answers
  `{"status": "ok", "database": "ok"}` when the database answers.
- **Metrics**: `GET /metrics` renders Prometheus text counters:
  `claimward_http_requests_total` by method and status, request
  duration, `claimward_database_up` and the database schema
  version, `claimward_process_uptime_seconds`, and unexpected
  errors as `claimward_unexpected_errors_by_type_total` by
  exception type only.
- **Local error tracking**: the last 50 unexpected errors are
  kept in the process (time, method, path with record ids
  redacted, exception type) and written to the structured JSON
  log (structlog) alongside startup and each request's method,
  path and status — with no external service, and no exception
  message, form contents, or record name, so no contractor data
  leaves the machine. Counters and recent errors live in memory
  and reset when the process restarts; the JSON log is what
  survives if it is kept. An unexpected error answers a named
  500 instead of dropping the connection, and the operator sees
  it in the counter and the log.

## شهر المهندس — The engineer's month

1. **إعداد العقد مرة واحدة**: الاسم والمالك والاستشاري والعملة ونظام
   العقد وقيمته ونسبة المحتجز وطريقة صرفه و**فترة ضمان العيوب**
   و**استحقاق الدفع بعد الشهادة بالأيام** والدفعة المقدمة وطريقة
   استردادها وغرامة التأخير وحدّها وتاريخ الإتمام و**قاعدة إعادة
   التسعير بحدّيها** (حد اختلاف الكمية % وحد قيمة التغيير % من قيمة
   العقد الأولية، أو لا إعادة تسعير في العقد) وقاعدة التقريب و**شهر
   بداية السنة المالية** واسم مهندس المكتب الفني الحالي — كلها
   من العقد الموقّع، والبرنامج لا يقترح قيمة ولا يخفي قيمة افتراضية:
   ما لم تختره يُطلب منك، وصفحة العقد تعرض كل الإعدادات كما أدخلتها.
   فترة ضمان العيوب بتتكتب **بالأيام بالضبط** كما هي في الشروط
   الخاصة PCC لبند GCC 38.1 («فترة ضمان العيوب: [عدد] يوم»)، وتاريخ
   انتهائها = تاريخ شهادة الإتمام + الأيام دي يوم بيوم؛ العقد المسجل
   قبل كده بالشهور الكاملة بيبقى كما هو ومش بيتحوّل لأيام من
   البرنامج، وتقدر تصحّحه من شاشة الإعدادات لرقم PCC بالأيام.
   واحدة من الاتنين بس: الاتنين مع بعض أو ولا واحدة بيترفضوا
   بالاسم ومفيش حاجة تتحفظ. المصدر:
   <https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>
   والقيم المستحيلة عمليًا (استحقاق دفع فوق 3650 يوم، ضمان عيوب فوق
   18250 يوم أو 600 شهر، نسبة فوق 100%، غرامة غير صفرية أصغر من أن
   تؤثر) تُرفض باسم الحقل وحدّه ولا يُحفظ شيء، وتصحّحها من نفس
   الشاشة.
   (Contract setup once, including the defects liability period in
   exact PCC days for GCC 38.1 — the PCC template states it as a
   number of days, and the period end is the completion certificate
   date plus those days; a contract recorded earlier in whole months
   keeps that recorded value, never converted by the program, and can
   be corrected to the PCC day count on the settings screen. Exactly
   one of days/months: both or neither is refused by name. Payment
   due days and the re-rating rule with both thresholds likewise;
   every number from the signed contract, nothing assumed, all shown
   back.)
   ولو الدفعة المقدمة على أقساط، كل قسط بيتسجل من صفحة العقد
   بمرجعه ومبلغه وتاريخه ويتصحّح أو يتلغي ويرجع بسبب مكتوب؛
   الاسترداد في أي مستخلص على الأقساط المستحقة لحد نهاية فترته
   بس، واللي لسه ما جاش بيظهر «مجدول لاحقًا» ومش بيتخصم بدري،
   والأقساط المسجلة مش بتتجمع مع إعداد الدفعة الواحدة.
   (Staged advance instalments recorded by reference/amount/date;
   recovery only from instalments due by the claim period end, later
   ones shown scheduled, never double-counted with the single
   advance setting.)
   والدفعة بتتصرف مقابل ضمان بنكي غير مشروط بمبلغها (GCC 53.1):
   كل ضمان بيتسجل من نفس الصفحة بمرجعه وبنكه ومبلغه وتاريخي
   إصداره وانتهائه ويتصحّح ويتلغي ويرجع بسبب مكتوب، والصفحة
   بتحسب الضمان المطلوب لسه = إجمالي الدفعة − المسترد المعتمد
   تراكميًا، وبتسمّي أي نقص تغطية أو مبلغ قابل للتخفيض، والضمان
   المنتهي بتاريخ تختاره بيظهر منتهيًا بالمبلغ غير المغطى؛ ولما
   الدفعة تتسدد بالكامل الصفحة بتقول إن الضمان يقدر يتحرر.
   (The advance guarantee GCC 53.1 is recorded by
   reference/bank/amount/issue/expiry; required still to cover =
   advance total − certified recovered cumulative, with any
   shortfall, reducible excess or expiry at a chosen as-of date
   named; fully repaid means the guarantee can be released.)
2. **استيراد المقايسة** من `.xlsx` أو `.csv` بأعمدة عربية أو إنجليزية
   (`item_code, description_ar, description_en, unit, boq_quantity,
   rate`). ترى معاينة وكل الأخطاء مرة واحدة برقم السطر قبل حفظ أي
   شيء؛ ملف فيه خطأ يستورد **0** بند ويقول ذلك صراحة. ملف مناقصة حقيقي
   بعناوين فوق الهيدر وأقسام بين البنود وسطر إجمالي وهيدر مكرر
   وعناوين مثل `Description of Work` و`Est Qty` و`Rate ($) (GST Ex)`:
   كل سطر من دول قرار مسمّى برقمه تؤكده بنفسك، والإجمالي المعلن في
   الملف يطابق مجموع الكمية × الفئة أو يُرفض برقم السطر
   (`fixtures/published/README.md`). كود بند أو وحدة فوق 300 حرف
   أو وصف فوق 50,000 حرف يُرفض برقم السطر والطول الفعلي ولا
   يُستورد شيء من السطر. (An item code or unit over 300
   characters, or a description over 50,000, is refused naming the
   row and the actual length, and nothing from that row is
   imported.) صفحة العقد بتسمّي فرق إجمالي
   المقايسة عن قيمة العقد الأصلية بالمبلغ والنسبة ومقامها، أو
   المطابقة بالضبط، وقبل الاستيراد بتقول إن الفرق مش محسوب — والبرنامج
   مش بيغيّر أي رقم منهم. (The contract page names the BOQ-total vs
   original-contract-amount difference with its percentage denominator,
   or the exact match; before import the difference is not computed,
   and neither figure is changed for you.) (BOQ import with preview; all
   errors at once with row numbers; a dirty file imports 0.  A real
   tender file's title rows, section rows, total row and repeated
   header are named decisions you confirm, and its stated total must
   equal the sum of quantity × rate.  A column the importer does not
   know is likewise a named decision in the preview, never dropped
   silently with its values; two columns claiming the same field
   (`code` twice, or `qty` beside `quantity`) are refused naming
   both, because either value could be the one that counts.  The
   same rule covers the screen forms themselves: every field is
   single-valued, so a form field sent more than once with
   different values — a quantity, a payment amount, a final flag —
   is refused naming the field and its conflicting values, and
   nothing is saved, because either value could be the one that
   counts; a repeat with the identical value is unambiguous.  The
   same holds for a page address: a query parameter sent more than
   once with different values (`as_of` naming two dates, `fy` two
   years) is refused naming the parameter and both values, never
   quietly read as the first, because the numbers shown would be
   for a date or year the address itself also contradicts.  A
   record id in a page address beyond the range a record id can
   carry is likewise a named not-found (404) on every page and
   action, never a server error, and nothing is saved.  Once a claim
   stands submitted or certified, a further BOQ file is refused by
   name with 0 imported: new items are new scope, and scope enters
   the money only through an approved variation order with its
   number, approval date and reference — never through a re-import
   with none of those.  The contract page shows its BOQ items one
   named page at a time (200 items, "showing items X–Y of Z"),
   with previous/next links, so a BOQ of tens of thousands of
   lines stays a usable page and every item — and its delete
   form — remains reachable from the screen; totals always cover
   every item, not just the page shown.  A typed number likewise means what it says:
   proper thousands grouping (`1,250`, `1,250,000.75`), a decimal
   comma (`1,25`) and Arabic-Indic digits with their thousands and
   decimal separators (`٦٠٬٠٠٠`, `١٫٥`) are read as written on every
   screen alike, while malformed grouping
   (`1,2,3`), exponent form (`3e5`) and underscores (`3_000`) are
   refused naming the field and the typed text, because silently
   reinterpreting them would store a value different from the one
   on screen.)
3. **حصر الشهر**: كمية حالية أو تراكمية لكل بند (البرنامج يحسب
   الأخرى)، من الشاشة أو من ملف حصر، مع كشوف حصر (مكان/محور، أبعاد،
   عدد، كمية، تاريخ، حاصر، ملاحظات). ملف الحصر يمكن **فحصه من صفحة
   العقد قبل إنشاء أي مستخلص**: كل الأخطاء تظهر مرة واحدة برقم السطر
   و**0 imported** — الفحص لا يسجّل كمية ولا ينشئ مستخلصًا، والاستيراد
   الفعلي داخل مسودة المستخلص. البند المتجاوز كمية المقايسة يُعلَّم
   عليه ولا يُوقف ولا يُقصّ عند كمية المقايسة. (Measured quantities,
   current or cumulative; a measurement file can be checked from the
   contract page before any claim exists — all errors at once, 0
   imported, nothing recorded; over-BOQ flagged, never capped.
   Importing applies quantities, sheets and the file record in one
   transaction — a failure or kill mid-import leaves none of it, so the
   same file can be imported again without doubling sheets. A corrected
   measurement file replaces the quantity and the imported or carried
   sheets of every item it names, so the sheet evidence totals the
   corrected quantity instead of adding the wrong file's sheets to it;
   sheets entered by hand on the draft stay.)
4. **أوامر التغيير**: تُسجَّل برقمها واعتمادها؛ المعتمد فقط يدخل
   الفلوس، وغير المعتمد يبقى خارج الحساب حتى يُسجَّل اعتماده.
   (Only approved variation orders enter the money. The imported BOQ
   total is the total as imported and never changes when a variation
   order changes an item's quantity or rate — that change lives in
   the revised contract value, where a forward rate change keeps the
   quantity certified before it at the old rate and prices only the
   rest at the new rate; upgrading an older file repairs that value
   from the certified record (all quantity certified before the
   change, claimed figures never), and when the certified record is
   not enough to know it, the stored value stays and the contract
   page warns naming the VO instead of guessing. A VO whose value,
   or the revised contract sum it produces, exceeds 10x the original
   contract amount needs explicit confirm_sanity before it enters
   the money — recording it approved, approving a draft, amending an
   approved VO and importing an approved VO file all refuse by name
   without it, so one unchecked VO cannot inflate the revised value
   past the claim gross sanity guard; a draft VO needs no confirm
   until approval. A VO line naming an existing item at a different
   rate reprices the item's whole quantity, not only the delta, so
   recording it approved or approving a draft needs the named
   vo_resolution decision — additional quantity at the BOQ rate, or
   an approved rate change for the whole item — and refuses by name
   without it; the VO file import asks the same decision. A
   measurement sheet count must be a whole number
   of pieces up to 1,000,000, and a sheet with empty location and
   empty dimensions is refused by name as no evidence. A VO number or
   item code differing only in letter case, space spelling or
   invisible format characters is the same VO/item — recording
   it again is refused by name, and a VO line lands on the existing item instead of
   splitting it. Once a submitted or certified claim stands on a VO's
   lines — cumulative quantity on an item the VO introduced, on an
   item it repriced, or beyond the quantity before the VO — amending
   that VO's quantity or rate is refused by name, like withdrawing
   it, because the claim's cumulative gross is frozen and the
   difference would never be clawed back; the correction is a new
   variation order. Title/approval corrections with unchanged
   figures, and amends while only draft claims exist, stay possible. Contract names over 300 characters and VO titles /
   sheet notes over 50,000 are refused naming the actual length,
   recording or amending alike; a VO number, approval reference or
   line item code/unit over 300 characters, or a line description
   over 50,000, is likewise refused naming the field and actual
   length, all at once — in a VO file with its row number — on
   recording, approving or amending, and nothing is recorded or
   changed; a VO withdrawal reason over 50,000
   characters is likewise refused naming the actual length, and
   nothing is withdrawn. The
   same 300-character name limit covers the contract's owner,
   consultant, engineer, project, contractor and contact fields, a
   claim's prepared_by/consultant_name, subcontractor code/names and
   payment references — over it, refused naming the field and the
   actual length, nothing saved; a payment allocating to another
   contract's claim names that other contract. A
   contract name differing from an existing one only in case,
   space spelling or invisible format characters is the same
   visible name — creating or renaming onto it is refused naming the existing contract. A claim
   quantity field naming an item that is not on the contract (or
   subcontract) is refused by name instead of vanishing, deduction
   and price-adjustment reasons over 50,000 characters are refused
   naming the actual length, and delay days over 36,500
   (100 years) are refused naming the bound. The same identity rule
   covers a consultant deduction's written reason and a
   subcontractor payment/deduction reference: differing only in
   case, space spelling or invisible format characters is the
   same document and recording it again is refused instead of
   deducting or paying twice. A final-checklist evidence reference over 50,000
   characters is refused naming the actual length, a payment
   allocation field naming a claim that does not exist is refused
   by name, and a garbage as_of date on portfolio/workload is
   refused naming the field. A noncanonical spelling of a numbered
   quantity, allocation, subcontractor or variation-line field
   (current_01, cum_01, alloc_01, qty_01, sheet_01, line_qty_01,
   line_rate_01, Arabic-Indic digits as in current_١, or a numeric
   character that is not a digit, as in current_一, cum_Ⅻ or
   alloc_½, or no id at all, as in current_) is refused naming
   the field and value, because only
   the canonical field is read and the typed figure would otherwise
   vanish unnamed; a blank such field entered nothing and stays
   harmless. Superseding
   a certified claim that already has a corrected version refuses
   by name pointing at that version instead of failing. A variation
   order that was never applied never entered the money, so it
   stays withdrawable even after other claims certify.)
5. **الحساب**: سابق معتمد / حالي / تراكمي لكل بند، ثم المحتجز
   واسترداد الدفعة وغرامة التأخير والصافي المستحق، وكل نسبة مطبوعة
   بجوار سطرها. (Previous certified / current / cumulative, retention,
   advance recovery, damages, net payable.)
6. **المستخلص وكشوف الحصر**: صفحة طباعة وتصدير CSV بنفس الأرقام
   وموسومة **مطلوب CLAIMED** أو **معتمد CERTIFIED**، فيها الإعدادات
   المستخدمة وكشوف تسوية المحتجز والدفعة والغرامة والحجوزات (افتتاحي ← هذا
   المستخلص ← ختامي) وملخص أوامر التغيير وخصومات الاستشاري وكشوف
   الحصر بملاحظاتها. أرقام المستخلص المقدَّم والمعتمد مجمّدة —
   والنسخة المطلوبة كما قُدّمت تبقى مسترجعة من الشاشة بعد الاعتماد
   (رابط «النسخة المطلوبة» وclaimed CSV) فلا يمحوها الاعتماد، وإعادة
   طباعة المعتمد بعد مستخلصات لاحقة تُخرج أرقام اعتماده كما كانت.
   (Printable claim + labelled CSV export with settings, statements,
   VO summary, deductions and sheet notes; the claimed version stays
   retrievable after certification; certified figures frozen.)
   طباعة أي شاشة بتخرج السجلات والإجماليات بس: فورمات الإدخال
   والاستيراد والتصحيح والإلغاء ما بتتطبعش، وبتفضل على الشاشة،
   ولينكات التنقل والتصدير ما بتتطبعش، وكارت السجل أو صف الجدول
   ما بيتقسمش بين صفحتين.
   (Printing any screen outputs records and totals only: entry,
   import, correction and cancel/restore forms never print, and
   stay on screen. Navigation and export links do not print
   either, and a record card or table row never splits across
   two printed pages, so a record found in a long register
   prints whole with its totals.) سطر عناوين الجدول بيتكرر على كل
   صفحة مطبوعة، فالجدول الطويل ما يبقاش أرقام من غير اسم عمود في
   الصفحة التانية. (A table's header row repeats on every printed
   page, so a long table never becomes figures with no named column
   on page two.) وكل خلية عنوان بتسمّي نطاقها: عنوان العمود
   للعمود وعنوان السطر لسطره، فقارئ الشاشة ينطق الرقم بعموده أو
   سطره. (Every header cell names its scope, column headers for
   their column and row labels for their row, so a screen reader
   announces a figure with its column or row.) وخلايا الإجماليات
   مميزة بخط تقيل وخلفية، فالإجمالي ما يتقراش كأنه رقم مدخل.
   (Total cells are marked bold on a shaded ground, so a total
   never reads as just another entered figure.) الورقة المطبوعة عليها تاريخ
   الطباعة، والسطر ده ما بيظهرش على الشاشة. (The printed sheet
   carries its print date; that line never shows on screen.)
   سطر الطباعة والعنوان اللي بيبقى اسم ملف PDF بيقولوا الشاشة
   بالعربي والإنجليزي واسم العقد زي ما اتكتب، فمطبوع عقدين
   ما يتلخبطش. (The print line and the title that becomes the
   PDF file name name the screen in Arabic and English and the
   contract as entered, so two contracts' sheets never mix.)
   اسم ملف PDF فيه تاريخ الطباعة ومافيهوش حرف ممنوع في أسماء
   الملفات، فإعادة الطباعة بعد تصحيح في يوم تاني ما تكتبش فوق
   الورقة القديمة. (The PDF file name carries the print date and
   no character forbidden in file names, so a reprint after a
   correction on another day never overwrites the earlier sheet.)
   اسم ملف CSV المتصدّر من الشاشات الخمسة بيقول الشاشة ورقم
   العقد ويوم التصدير، فتصدير عقد تاني أو إعادة تصدير بعد تصحيح
   في يوم تاني ما تقعش على اسم الملف القديم. (The CSV file name
   exported from the five screens names the screen, the contract
   number and the export day, so another contract's export, or a
   re-export after a correction on another day, never lands on
   the earlier file's name.) ملفات CSV الخمسة تبدأ بعلامة
   UTF-8 (BOM) فإكسيل على ويندوز يقرا العربي زي ما اتكتب
   ومايبوّظوش، وملف UTF-8 اللي إكسيل حفظه بنفس العلامة بيرجع
   يستورد لما تختار utf-8. (All five CSV files start with the
   UTF-8 byte order mark, so Excel on Windows reads the Arabic
   as entered instead of mangling it, and a UTF-8 file Excel
   saved with that same mark imports back when you choose
   utf-8.) ملف مرفوع من متصفح ويندوز بمساره الكامل
   (C:\Users\...\file.csv) البرنامج بياخد اسم الملف بس، فالرفض
   والسجل مايشيلوش فولدرات المستخدم. (An upload whose Windows
   browser sends its full path keeps only the file name, so
   refusals and the import record never carry the user's
   folders.) ولو اخترت Windows-1256 لملف بيبدأ بعلامة UTF-8
   يترفض باسمه ويقول اختر UTF-8 ومايدخلش حاجة، بدل ما
   العلامة تلزق في أول عمود وتطلع غلطة هيدر مضللة. (Choosing
   Windows-1256 for a file that starts with the UTF-8 mark is
   refused by name, telling you to choose UTF-8 with 0 imported,
   instead of the mark gluing itself to the first column and
   surfacing as a misleading header error.) وملف UTF-16 اللي
   إكسيل بيحفظه Unicode Text يترفض باسمه أيًا كان الترميز
   المختار ويقول احفظه CSV UTF-8 أو Windows-1256 ومايدخلش
   حاجة. (A UTF-16 file Excel saved as Unicode Text is refused
   by name whichever encoding was chosen, telling you to save
   it as CSV UTF-8 or Windows-1256 with 0 imported.) وملف عربي
   UTF-8 من غير علامة لو اخترت له Windows-1256 بالغلط يترفض
   باسمه ويقول اختر UTF-8 ومايدخلش حاجة، بدل ما الأسماء
   العربية تدخل مشوّهة في صمت، والملف الـWindows-1256 الحقيقي
   بيستورد عربي سليم زي ما هو. (A UTF-8 Arabic file without
   the mark chosen as Windows-1256 by mistake is refused by
   name, telling you to choose UTF-8 with 0 imported, instead
   of the Arabic names landing garbled in silence, and a
   genuine Windows-1256 file still imports its Arabic intact.)
   وملف UTF-16 من غير علامة يترفض باسمه أيًا كان الترميز
   المختار ويقول احفظه CSV UTF-8 أو Windows-1256 ومايدخلش
   حاجة، بدل غلطة هيدر مضللة. (A UTF-16 file without the mark
   is refused by name whichever encoding was chosen, telling
   you to save it as CSV UTF-8 or Windows-1256 with 0 imported,
   instead of a misleading header error.) وكتاب إكسيل نفسه
   (.xlsx أو .xls) لو اتختار في استيراد CSV يترفض باسمه أيًا
   كان الترميز ويقول احفظ الشيت CSV ومايدخلش حاجة، بدل ما
   يتقال شكله UTF-16. (An Excel workbook itself (.xlsx or
   .xls) picked in a CSV import is refused by name whichever
   encoding was chosen, telling you to save the sheet as CSV
   with 0 imported, instead of being called UTF-16.) ومستند
   PDF لو اتختار في استيراد CSV يترفض باسمه أيًا كان الترميز
   ويقول صدّر الشيت CSV ومايدخلش حاجة، بدل ما يتقال شكله
   UTF-16. (A PDF document picked in a CSV import is refused
   by name whichever encoding was chosen, telling you to
   export the sheet as CSV with 0 imported, instead of being
   called UTF-16.) وصورة (JPEG أو PNG) لو اتختارت في استيراد
   CSV تترفض باسمها أيًا كان الترميز وتقول اكتب الصفوف أو
   صدّرها CSV ومايدخلش حاجة، بدل ما يتقال شكلها UTF-16. (An
   image (JPEG or PNG) picked in a CSV import is refused by
   name whichever encoding was chosen, telling you to type or
   export the rows as CSV with 0 imported, instead of being
   called UTF-16.)
   وملف إكسيل اللي بيبدأ بسطر توجيه sep=; وفاصله فاصلة منقوطة
   بيستورد زي ما إكسيل كتبه، ولو التوجيه بيقول فاصل والعناوين
   بتستخدم غيره يترفض باسمه ومايدخلش حاجة، ونهايات أسطر CR
   بس بتتقري زي CRLF. (An Excel file starting with a sep=;
   directive line and semicolon delimiter imports as Excel wrote
   it; a directive naming a separator its header does not use is
   refused by name with 0 imported, and CR-only line endings read
   like CRLF.) وتواريخ إكسيل على ويندوز بصيغة DD/MM/YYYY بتتقري
   في استيراد اليومية زي المواد والسجل وبتتخزن ISO، فاليوم نفسه
   بالصيغتين تاريخ واحد مكرر يترفض، والتاريخ المستحيل يترفض
   باسمه ومايدخلش حاجة. (Excel-on-Windows DD/MM/YYYY dates read
   in the site-diary import as in materials and the register and
   are stored as ISO, so the same day in either writing is one
   date twice and refused, and an impossible date is refused by
   name with 0 imported.) وصف فيه خانة زيادة عن العناوين في أي
   استيراد من الخمسة يترفض برقم السطر ومايدخلش حاجة، بدل ما
   الخانة الزيادة تضيع في صمت. (A row carrying a field more
   than the header in any import of the five is refused by line
   with 0 imported, instead of the extra field being silently
   dropped.) وعمود فاضي في آخر ملف إكسيل (خلايا
   متناسقة بعد البيانات) بيتحسب حشو ويستورد عادي في استيرادات
   الخمسة، وقيمة قاعدة في عمود مالوش عنوان تترفض باسمها
   ومايدخلش حاجة بدل ما تضيع في صمت. (A trailing empty column
   in an Excel file, from formatted cells beyond the data, is
   padding and imports normally in the five imports, and a value
   sitting in a column with no header is refused by name with
   0 imported instead of being dropped silently.)
   dropped.) وغلطة الاستيراد بتتقال برقم السطر الفعلي في
   الملف، فخانة وصف على سطرين (Alt+Enter) أو سطر فاضي أو
   سطر توجيه sep= مايزحزحوش رقم الصف الغلط. (An import error
   names the physical line in the file, so a description cell
   spanning two lines (Alt+Enter), a blank line or a sep=
   directive line never shifts the bad row's number.)
   وصفوف فاضية متناسقة تحت البيانات في ملف إكسيل (فواصل بس)
   بتتحسب حشو وتستورد عادي في استيرادات الخمسة، وصف فيه قيمة
   واحدة وباقيه فاضي يترفض برقم سطره الحقيقي ومايدخلش حاجة.
   (Formatted empty rows below the data in an Excel file,
   delimiters only, are padding and import normally in the five
   imports, and a row with one value and the rest empty is
   refused by its true line with 0 imported.)
 ملف CSV المتصدّر من المواد أو اليومية
   أو السجل يرجع يستورد زي ما هو في عقد فاضي: الملغي يفضل ملغي
   ومايدخلش الإجماليات، وقرار السجل وتاريخه يفضلوا، وأي عمود
   زيادة غريب أو حالة غلط تترفض برقم السطر ومايدخلش حاجة.
   (A CSV exported from materials, the site diary or the register
   imports back unchanged into a fresh contract: cancelled stays
   cancelled and out of the totals, the register decision and its
   date survive, and an unknown extra column or a bad status is
   refused by line with 0 imported.)
   على شاشة موبايل ضيقة الصفحة بتتظبط على عرض الجهاز: الجداول
   العريضة بتتحرك بالجنب بدل ما تنضغط، وخانات الإدخال بعرض
   الشاشة، والفورمات والإجماليات زي ما هي.
   (On a narrow phone screen pages lay out at device width: wide
   tables scroll sideways instead of squeezing, inputs take the
   full width, and forms and totals stay as they are.)
   الشاشات بتشتغل بلوحة المفاتيح: التركيز باين بإطار واضح، وكل
   خانة مربوطة بعنوانها فاسمها يتقال لقارئ الشاشة. أول Tab بعد
   الإرسال بيقدّم تخطي للمحتوى الرئيسي، وهدف التخطي نفسه متسمّي
   بعنوان الشاشة وتركيزه باين بإطار واضح، والغلطات بتتقال كتنبيه.
   وشاشات الخمسة المتفق عليها فيها معلم تنقل متسمي باسم الشاشة
   شايل لينك الرجوع للعقد ولينكات الأربع شاشات التانية بترتيبهم
   المتفق عليه (ولينك تصدير CSV آخر حاجة في المواد واليومية
   وRFI وتكلفة الإتمام، قبل البحث وقبل أي فورم إلغاء، فترتيب
   Tab واحد في الخمسة؛ وكشف مطابقة الشراء لكل أمر لوحده
   ويفضل جوه بلوك أمره)،
   والشاشة اللي انت عليها متسمّية في مكانها ومتعلّمة
   aria-current وبخط عريض ومش لينك، فترتيب Tab مايقفش على
   لينك يعيد تحميل نفس الشاشة ويضيّع تاريخ as-of أو بحث
   دخلته، وقارئ الشاشة يقدر يقفز للمعلم زي ما بيقفز للمحتوى
   الرئيسي ويعرف انت فين وتنتقل بين الخمسة من غير ما ترجع
   لصفحة العقد كل مرة. وإغلاق التبويب أو الخروج من الصفحة
   وفيه إدخال لسه ما اتبعتش بيحذّرك الأول؛ الفورم اللي ما
   اتلمسش أو اللي اتبعت بيقفل من غير تحذير، وفورم البحث
   مش محروس لأنه مايضيّعش حاجة. وخانات الأرقام في الخمسة
   بتفتح كيبورد أرقام على الموبايل، وخانات المرجع والكود
   فيها مابتتصححش ولا تتكبّر تلقائيًا على الموبايل فالمرجع
   يفضل زي الورق بالحرف.
   وخانات استيراد CSV في الخمسة بتفتح منتقي الملفات على
   ملفات CSV بس.
   وخانات الأرقام والتواريخ والمرجع والكود في الخمسة بتتقرا
   من الشمال لليمين على الصفحة العربي، فالمرجع والتاريخ يفضلوا
   زي الورق، والنص الحر بيضل باتجاه الصفحة.
   (Screens work by keyboard: focus is visibly outlined and every
   field is associated with its label. The first Tab after a submit
   offers a skip to the main content, whose target is named by the
   screen title and visibly outlined when focused, and errors are
   announced as an alert. Numeric fields on the five open a
   numeric keyboard on a phone, and their reference and code
   fields are never auto-capitalised or auto-corrected on a
   phone, so a reference stays exactly as on paper.
   Their CSV import file pickers offer CSV files only. Their
   numeric, date and reference/code fields read left to right on
   the Arabic page, so a reference or date stays as on paper,
   while free text keeps the page direction. Each of
   the agreed five screens also has
   a navigation landmark named for that screen, holding the
   back-to-contract link and links to the other four screens in
   their agreed order (and the CSV export link last on materials,
   site diary, RFI and cost to complete, before search and before
   any cancel form, so Tab order is one order on all five; the
   purchase match statement is per order and stays in its order
   block), with the screen you are on named in place,
   marked aria-current and bold, and not a link, so Tab never
   stops on a link that reloads the same screen and drops an
   as-of date or search you entered; a screen reader can jump to
   the landmark just as it jumps to the main content, say where
   you are, and move between the five without returning to the
   contract page each time. Closing the tab or leaving the page
   with entry not yet submitted warns first; an untouched or
   submitted form closes without a warning, and the search form
   is not guarded because it loses nothing. لو إرسال اترفض عشان
   خانة غلط، صفحة الخطأ بترجع اللي كتبته في فورم لنفس الشاشة
   تصلّح وتبعت من غير إعادة كتابة، والملف المرفوع تختاره تاني
   باسمه، وإعادة تأكيد استيراد اتطبّق قبل كده بتتسمّى ومابتتعرضش
   لها إعادة إرسال، وفورم فضل مفتوح والبرنامج اتقفل واتفتح
   تاني بيترفض باسمه ويرجع اللي كتبته تبعته تاني من نفس
   الشاشة، وخانة وصلت أكتر من مرة بقيم مختلفة بتترفض باسمها
   ويرجع اللي كتبته والقيم المتعارضة اختيار مفيش منه حاجة
   مختارة، أما إرسال من موقع تاني فبيترفض من غير ما يرجع حاجة.
   (A refused entry returns what you typed in a
   form to the same screen, so you fix the named field and send
   again without retyping; an uploaded file is chosen again, by
   name, and resending an import confirmation that already applied
   is named as such with no send-again form. A form left open
   while the program was closed and reopened is refused by name
   and hands your entry back to send again from the same screen,
   and a field sent more than once with different values is
   refused by name with your entry handed back and the
   conflicting values as a choice with none preselected, while a
   send from another site is refused with nothing handed back.)
   مع تكبير خط المتصفح خانات الإدخال بنفس حجم خط الصفحة،
   والمراجع الطويلة بتلف جوه خليتها بدل ما توسّع الجدول.
   (At large browser text, entry fields match the page text size
   and long references wrap inside their cell instead of widening
   the table.) مع تكبير الشاشة 200% الجداول العريضة بتتحرك
   بالجنب بدل ما تنضغط، والأرقام مابتتقسمش في نصها، وسطر
   العناوين بيفضل باين وانت بتقلّب، وأول عمود (المرجع/الاسم)
   بيفضل ثابت وانت بتتحرك بالجنب فالرقم مايتقراش على سطر
   تاني، والطباعة بترجع الجدول لعرض الورقة من غير قص.
   (At 200% zoom wide tables scroll sideways instead of
   squeezing, figures never split mid-number, the header row
   stays visible while scrolling, the first column
   (reference/name) stays pinned while scrolling sideways so a
   figure is never read against the wrong row, and print lays
   the table out on the page with nothing clipped.)
7. **خصم الاستشاري**: كمية و/أو مبلغ وسبب مكتوب، من الشاشة أو من
   ملف. من لحظة الاعتماد «السابق» يعني المعتمد؛ الكمية المرفوضة لا
   تعود بصمت، بل تُعاد بعد إصلاحها كعمل حالي مع ذكر الإصلاح.
   (Consultant deduction with written reason; previous = certified.)
   و**حجز مبلغ لالتزام غير منفذ** سطر لوحده على المستخلص المقدّم:
   مبلغ مقدّر يدخله المستخدم (مفيش افتراضي)، ونوع الالتزام يختاره
   صراحة — GCC 44.7 التزامات بيئية واجتماعية، 44.8 بيان منهجية
   العمالة المحلية، 44.9 أمن سيبراني كما تحدد الشروط الخاصة، أو
   التزام آخر مسمى باسمه — وسبب مكتوب و**شرط إفراج** مكتوب. المبلغ
   بيتحجز من صافي شهادة المستخلص ويفضل محتجَزًا ومتتبعًا في الموقف
   المعتمد وكشف الحجوزات وCSV، مش خصم نهائي؛ ولما الالتزام يتنفذ
   يُفرج عنه بفعل مسمى ومرجع دليل وتاريخ مسجل في مستخلص لاحق فيرجع
   لصافيه مرة واحدة، وتاريخ الإفراج ما ينفعش يكون قبل تاريخ شهادة
   المستخلص المحجوز منه (يرفض مسمى بالتاريخين ومفيش حاجة بتتغير).
   الحجز يتلغي قبل اعتماد مستخلصه، والإفراج
   يتلغي قبل اعتماد مستخلص الإفراج، وبعد الاعتماد مفيش حذف صامت.
   (Withholding line: assessed amount entered, obligation kind
   chosen — GCC 44.7/44.8/44.9 or a named other — written reason and
   release condition; held from that certificate, tracked as held,
   released once by a named act in a later claim.)
8. **المستخلص المرتجع**: لو الاستشاري رجّع مستخلصًا مقدّمًا، سجّل
   تاريخ الإرجاع وسببه مكتوبًا؛ النسخة المقدّمة تفضل محفوظة زي ما هي
   وقابلة للقراءة، والتصليح في **نسخة معادة** بنفس الرقم تُقدَّم
   وتُعتمد، والمستخلص التالي يبدأ من المعتمد منها. إرجاع اتسجل
   بالغلط يتلغي من الشاشة ما دام مفيش نسخة معادة واقفة عليه.
   تاريخ التقديم وتاريخ الشهادة بيتسجلوا بإيدك، واستحقاق الدفع
   بيتحسب من تاريخ الشهادة المسجل مش من ضغط الزرار. اسم مهندس
   المكتب الفني والاستشاري ظاهرين على نموذج المستخلص وقابلين
   للتعديل، وبيتحفظوا على المستخلص وقت تقديمه؛ تغيير أسماء العقد
   بعدين مش بيغيّر مستخلصات امبارح. (Returned claim: date and
   written reason recorded — a return reason over 50,000 characters
   is refused naming the actual length, nothing changed — submitted
   version preserved, reworked version resubmitted and certified;
   submission and certificate
   dates are recorded by you and payment due counts from the
   certificate date; engineer and consultant names are shown on the
   claim form and frozen on that claim at submission.)
9. **تقرير ربع سنوي / سنوي** من الصفحة الرئيسية: اختر السنة المالية
   والفترة، فيظهر لكل عقد مطلوب/معتمد/مخصوم/صافي مدفوع، وكل إجمالي
   هو مجموع المستخلصات المعتمدة المذكورة تحته بالاسم، مع المحتجز
   المحتجَز ورصيد الدفعة وغرامة التأخير لحد دلوقتي. المستخلص
   بيتحسب في الربع اللي فيه تاريخ نهاية فترته حسب شهر بداية السنة
   المالية المسجل لكل عقد، والعملات المختلفة بتتعرض جنب بعض
   ومش بتتجمع أبدًا. (Quarterly/annual report: every total is the
   sum of the certified claims listed under it, by each contract's
   recorded fiscal-year start month; currencies side by side, never
   added.)
10. **المستخلص الختامي**: آخر الكميات مع **تاريخ شهادة الإتمام**
   (مطلوب في الختامي ويظهر على المستخلص مقابل تاريخ الإتمام
   التعاقدي)، وأيام التأخير تُحسب من الشهادة إن تركت خانة الأيام
   فارغة — وتصحيحها برقم مختلف يحتاج سببًا مكتوبًا (مدّ معتمد
   مثلًا) — وصرف المحتجز حسب إعداد العقد، وتسوية الدفعة المقدمة
   بالرصيد المتبقي بالضبط، وغرامة التأخير بأيامها وحدّها.
   وقرارات مدّ تاريخ الإتمام (GCC 31) أو التعجيل المقبول (GCC 32)
   بتتسجل بمرجعها من شاشة المدّ، فأيام التأخير/المبكر بتتحسب على
   آخر تاريخ معدّل واقف والتاريخ الأصلي محفوظ. ولو الإتمام بدري، مكافأة الإنهاء المبكر (GCC 52.1) بتتحسب من
   إعداد صريح في العقد: المعدل (مبلغ/يوم أو % من سعر العقد النهائي
   عن كل يوم تقويمي بدري) والحد الأقصى وأساس النسبة، أو اختيار
   صريح إن مفيش مكافأة؛ الخانة الفاضية معناها مش مسجلة، والختامي
   البدري بيترفض مسمى لحد ما تتسجل، ومش بتتنسخ من غرامة التأخير.
   أيام التعجيل المدفوعة خانة صريحة في الختامي (اكتب 0 لو مفيش)
   وبتتخصم من الأيام البدري؛ المكافأة هدف تراكمي منفصل عن الإجمالي
   فلا محتجز ولا استرداد دفعة عليها، ولا تُدفع مرتين، وتصحيح
   التاريخ/الإعداد اللي يقللها يحتاج سببًا مكتوبًا. كشفها في
   المستخلص وCSV: بدري − تعجيل = مستحق × معدل، بحدّها وتراكميها.
   (Final claim records the completion certificate date, derives
   delay days from it — correction needs a written reason — and
   settles retention, advance, damages. Early completion bonus
   GCC 52.1 is an explicit contract setting, never copied from
   damages; blank means not recorded and blocks an early final
   claim by name. Paid acceleration days are entered explicitly
   (0 if none) and deducted from early calendar days; the bonus is
   a cumulative target separate from gross, never paid twice. A delay-days reason or a
   quantity-correction reason over 50,000 characters is refused
   naming the actual length, on creating or editing a draft alike,
   and nothing is saved; an edit that leaves a stored reason alone
   does not re-judge it.)

## القواعد ومصادرها — Rules and their sources

كل قاعدة بجوار مصدرها. النسب والمعدلات والحدود والعملة وقاعدة
التقريب **لا** تؤخذ من المصادر: تأتي من عقد المستخدم (في مصطلحات
البنك الدولي: الشروط الخاصة PCC). التفاصيل الكاملة بندًا بندًا في
[`docs/sources.md`](docs/sources.md)، ويوم المستخدم في
[`docs/user-day.md`](docs/user-day.md)، ومشروع تجريبي محسوب بالإيد في
[`fixtures/README.md`](fixtures/README.md).

- **نسخة البنك الدولي المستخدمة**: وُجدت نسخة أحدث من ديسمبر 2019
  (سلسلة المراجعات: ديسمبر 2019 ← مارس 2021 ← يوليو 2023 ← مارس 2025
  ← سبتمبر 2025)، فالمستخدم هو **SPD Small Works سبتمبر 2025**:
  <https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>
  (The September 2025 SPD Small Works is used; it is newer than the
  December 2019 version, per its own revisions page.)
  **غير مُتحقق منه صراحةً:** نص ديسمبر 2019 نفسه لم يُقرأ بندًا بندًا،
  فلا يُدَّعى تطابق صياغته مع نسخة 2025؛ وعدم وجود نسخة أحدث من
  سبتمبر 2025 غير مُثبت (لم يُوجد عند الفحص). Unverified: the
  December 2019 text was not re-read clause by clause, and that no
  version newer than September 2025 exists is not proven.
- **القياس والدفع بالكمية المنفذة × فئة المقايسة** — GCC 40.1، نفس
  المصدر أعلاه. (Paid for quantity accomplished at the BOQ rate.)
- **تجاوز الكمية وإعادة التسعير** — GCC 41.1: تُعدَّل الفئة فقط إذا
  اختلفت الكمية النهائية عن المقايسة بأكثر من 25% **و** تجاوز
  التغيير 1% من قيمة العقد الأولية؛ البرنامج يُعلّم ولا يعيد
  التسعير تلقائيًا، والفئة المعدّلة يدخلها المستخدم باعتمادها. نفس
  المصدر. (Overrun re-rating thresholds; never automatic.)
- **أوامر التغيير وتقييمها** — GCC 42 (فئة المقايسة إن طابق العمل
  بندًا، وإلا فئات جديدة من عرض المقاول المعتمد). نفس المصدر.
- **المستخلص الشهري والاعتماد** — GCC 44.1: بيان شهري بقيمة العمل
  المنفذ ناقص التراكمي المعتمد سابقًا؛ و44.6 يجيز تخفيض بند سبق
  اعتماده بمعلومات لاحقة — ولهذا «السابق» أرقام معتمدة قابلة
  للتصحيح بسبب مكتوب. نفس المصدر. (Monthly statement less cumulative
  previously certified.)
- **حجز مبلغ لالتزام غير منفذ** — GCC 44.7: مبلغ مقدّر يُحجز لحد
  تنفيذ أو تصحيح التزامات ES؛ و44.8: لحد الالتزام الجوهري ببيان
  منهجية العمالة المحلية؛ و44.9: لحد تنفيذ التزامات الأمن
  السيبراني كما تحددها الشروط الخاصة PCC. نفس المصدر أعلاه. عشان
  كده كل سطر حجز شايل مبلغه ونوع التزامه وسببه وشرط إفراجه،
  والمبلغ المقدّر يدخله المستخدم من الشهادة — البرنامج ما بيخمّنوش
  ولا بيختار النوع. (Withholding under GCC 44.7–44.9 until the
  obligation is performed or rectified; amount and kind are entered,
  never defaulted.)
- **الدفع والخصومات** — GCC 45.1: تُعدَّل المدفوعات بخصم الدفعة
  المقدمة والمحتجز، وتُدفع خلال 28 يومًا من الشهادة في هذا النظام؛
  و45.4: بند بلا فئة لا يُدفع — ولهذا الفئة الناقصة خطأ استيراد
  يوقف الملف. نفس المصدر.
- **المحتجز** — GCC 50.1: النسبة المذكورة في PCC تُحتجز من كل دفعة
  حتى الإتمام؛ 50.2: نصف المحتجز عند شهادة الإتمام ونصفه بعد فترة
  ضمان العيوب مع إصلاح كل العيوب المُبلَّغة؛ و38: الإخطار وميعاد
  الإصلاح وامتداد الفترة طول ما العيب واقف، و39.1: تكلفة العيب
  غير المصلّح المقيّمة سطر خصم مسمى. إرشاد PCC بين قوسين
  (عادة قرب 5% وبحد أقصى 10%) إرشاد وليس قيمة افتراضية. نفس المصدر.
  (Retention proportion from the contract; half/half release.)
- **غرامة التأخير** — GCC 51.1: معدل اليوم والحد الأقصى من PCC،
  وتُخصم من المستحقات؛ و51.2: مدّ تاريخ الإتمام لاحقًا يُصحَّح في
  الشهادة التالية لا بتعديل التاريخ. نفس المصدر. (Liquidated
  damages rate/cap from the contract; never deducted twice.)
  أيام التأخير تراكمية والسابق المعتمد ظاهر على نموذج المستخلص
  الجديد وعلى المستخلص نفسه؛ أي نقص عن السابق المعتمد تصحيح
  بيرجّع غرامة اتخصمت، فلا يُقبل من غير سبب مكتوب (مدّ معتمد
  EOT مثلًا) يظهر على المستخلص وCSV، والأصل المعتمد يفضل زي ما هو.
  (Cumulative delay days: the previous certified figure is shown on
  the form and the pack; dropping below it refunds deducted damages,
  so it is refused without a written correction reason.)
- **مكافأة الإنهاء المبكر** — GCC 52.1: تُدفع بالمعدل المذكور في
  PCC عن كل يوم تقويمي يسبق فيه الإتمام تاريخ الإتمام التعاقدي،
  ناقص أيام التعجيل المدفوعة، ومدير المشروع يشهد بالإتمام ولو قبل
  ميعاده؛ وPCC 52.1: المعدل نسبة من سعر العقد النهائي عن كل يوم
  وحد أقصى نسبة منه، والبند يُحذف لو الإنهاء المبكر مالوش فايدة
  للمالك، و«عادة تساوي الغرامة» إرشاد مش قيمة افتراضية. نفس
  المصدر أعلاه. (Bonus per PCC rate for each early calendar day,
  less paid acceleration days; rate/cap/basis entered, never
  defaulted or copied from liquidated damages.)
- **مدّ تاريخ الإتمام** — GCC 31.1/31.2: مدير المشروع يمد تاريخ
  الإتمام التعاقدي لو حدث تعويض أو أمر تغيير خلّى الإتمام في ميعاده
  مستحيل من غير تعجيل بتكلفة زيادة، ويقرر المد خلال 21 يوم من طلب
  المقاول بمستنداته؛ والتعجيل المقبول GCC 32.1 بيقدّم التاريخ باتفاق
  الطرفين. كل قرار بيتسجل من شاشة «مدّ تاريخ الإتمام» بمرجعه وتاريخ
  قراره وسببه المختار صراحة وسبب مكتوب، والتاريخ الأصلي ما بيتغيّرش؛
  أيام التأخير والإنهاء المبكر في الختامي بتتحسب على آخر قرار واقف،
  والقرار يتلغي ويرجع بسبب مكتوب والتاريخ بيتحفظ. نفس المرجع
  المكرر بصيغة حالة/مسافات/غير مرئي بيترفض مسمى، ومدّ مش بعد
  التاريخ الحالي (أو تعجيل مش قبله) بيترفض مسمى ومفيش حاجة بتتسجل.
  القرار ممكن يتربط برقم حدث تأخير مسجل ويحمل أيام المطالبة
  والتقييم والمنح زي ما المستخدم كتبها — مفيش أيام مفترضة،
  والمنوح لازم يطابق فرق التاريخين وإلا اترفض مسمى، وحدث تأخير
  مش مسجل بيترفض باسمه. الشاشة بتجمع أيام القرارات الواقفة
  وتصدّر CSV.
  نفس المصدر أعلاه. (Extension decisions GCC 31 and accepted
  acceleration GCC 32 are recorded by reference/decision date/cause;
  the original date is preserved and delay/early days derive from
  the last standing decision; cancel/restore with a written reason.)
- **شهادة الإتمام** — GCC 57: المقاول يطلب شهادة الإتمام ومدير
  المشروع يصدرها عند اكتمال الأعمال؛ تاريخها المسجل هو ما يوقف
  غرامة التأخير ويبدأ صرف نصف المحتجز. نفس المصدر. (Completion
  certificate stops delay damages and starts retention release.)
- **الدفعة المقدمة واستردادها** — GCC 53.1: الشروط الخاصة PCC
  بتحدد مبلغ/مبالغ الدفعة وتاريخ/تواريخ صرفها، فالأقساط المرحلية
  بتتسجل كل قسط بمرجعه ومبلغه وتاريخه؛ و53.3: تُسترد بخصومات
  متناسبة من المدفوعات، والاسترداد ما يمشيش على قسط لسه ما جاش
  تاريخه لحد نهاية فترة المستخلص. نفس المصدر أعلاه.
  (Advance amount(s) and date(s) from the PCC, GCC 53.1; repaid by
  proportionate deduction, GCC 53.3, never recovered before its
  instalment date.)
- **ضمان حسن التنفيذ** — GCC 54.1: بيتقدم لصاحب العمل في موعد
  أقصاه التاريخ المحدد في خطاب القبول، بالمبلغ المحدد في الشروط
  الخاصة PCC، من بنك أو ضامن مقبول عند صاحب العمل وبعملات سعر
  العقد؛ ولو الشروط الخاصة طلبت ضمان أداء بيئي واجتماعي بيتسجل
  كنوع صريح. خطاب الضمان البنكي يفضل ساري لحد 28 يوم من شهادة
  الإتمام، وسند الأداء لحد سنة منها، والصفحة بتحسب السريان
  المطلوب من تاريخ الشهادة المسجل على المستخلص الختامي المعتمد
  وبتسمّي أي انتهاء قبله بالأيام، والتقديم بعد ميعاد خطاب القبول
  بيتسمّى متأخر بالأيام. نفس المصدر أعلاه
  (<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
  (Performance security, and ES performance security where the PCC
  specifies one, provided by the Letter of Acceptance date in the
  PCC amount; bank guarantee valid 28 days past the completion
  certificate, performance bond one year, GCC 54.1.)
- **الحساب الختامي** — GCC 59 (خارج النطاق الأصلي أيضًا): حساب
  تفصيلي قبل نهاية فترة ضمان العيوب، وشهادة واعتماد خلال 56 يومًا.
  نفس المصدر.
- **نظام FAR الأمريكي** (نظام عقد منفصل بالاسم، لا يُخلط بنظام
  البنك الدولي لأن قواعدهما في المحتجز متعارضة):
  52.232-5 (مايو 2014) دفعات تقدم شهرية على تقديرات معتمدة،
  والمحتجز بحد أقصى 10% فقط عند عدم كفاية التقدم، والدفع الكامل
  عند كفايته — <https://www.acquisition.gov/far/52.232-5>؛
  و52.232-27 (يناير 2017) مواعيد الدفع (14 يومًا لدفعة التقدم،
  والختامي لاحق 30/30 يومًا) —
  <https://www.acquisition.gov/far/52.232-27>.
- **إرجاع مستخلص معيب** — في نظام FAR: 52.232-27 يجيز إرجاع
  الفاتورة المعيبة خلال 7 أيام — <https://www.acquisition.gov/far/52.232-27>؛
  وفي نظام البنك الدولي الإرجاع واقعة مسجلة بتاريخ وسبب، والبرنامج
  مش بيخترع أثرًا تعاقديًا المصدر ما قالوش. (Defective submission
  returned: FAR 52.232-27; under SPD the return is a recorded fact
  with date and reason, no invented contractual consequence.)
- **العملة** إعداد باسم المستخدم لكل عقد. تغييرها بعد تقديم أو
  اعتماد مستخلص أو تسجيل دفعة لا يمرّ في السر: الأرقام المجمّدة
  اتسجلت بالعملة القديمة (والـCSV المعتمد بيحتفظ بيها)، فالتغيير
  يحتاج تأكيدًا صريحًا مسمّيًا العملتين وعدد المستخلصات والدفعات
  في شاشة الإعدادات، ويتسجل في التدقيق بالعملة القديمة والجديدة؛
  من غير التأكيد لا يُحفظ شيء. قبل أي تاريخ، التصحيح عادي.
  (Currency is the user's named setting; changing it after
  submitted/certified claims or recorded payments needs the
  explicit confirm_currency_change decision naming both
  currencies, audited old -> new; otherwise nothing is saved.)
- **إعدادات العقد المالية** (قيمة العقد، تاريخ الإتمام، المحتجز،
  الدفعة المقدمة واستردادها، غرامة التأخير وحدها، فترة العيوب،
  استحقاق الدفع، التقريب، شهر بداية السنة المالية، نظام العقد،
  قاعدة إعادة التسعير وحدّاها) هي اللي اتحسبت بيها أرقام المستخلصات
  المقدّمة والمعتمدة والدفعات المسجلة أو بتتقرأ تحتها: شهر السنة
  المالية بيجمّع المعتمد في سنوات تقارير، ونظام العقد بيسمّي مصدر
  الأرقام المعتمدة، وحدّا إعادة التسعير بيقرروا إعادة التسعير،
  وقيمة العقد بتتطبع كقيمة
  أصلية في المحفظة. تغيير أي واحدة منها بعد وجود تاريخ كده
  لا يمرّ في السر: يحتاج تأكيدًا صريحًا مسمّيًا كل حقل اتغيّر
  بالقديم والجديد وعدد المستخلصات والدفعات، ويتسجل في التدقيق
  قديم -> جديد؛ من غير التأكيد لا يُحفظ شيء. الأرقام المعتمدة
  نفسها مجمّدة في الحالتين، وقبل أي تاريخ التصحيح عادي.
  (Money-bearing contract settings computed the frozen
  submitted/certified and paid figures or are read over them: the
  fiscal-year start month groups certified claims into report
  years, the rule set names the source of the certified figures,
  the rerate thresholds decide repricing, and the contract amount
  prints as the original value in the portfolio; changing one
  after such history needs the explicit
  confirm_settings_history_change decision naming every changed
  field old -> new, audited; otherwise nothing is saved.)
- **البلد** لا مصدر تعاقدي له: إعداد باسم المستخدم لكل عقد، مطلوب
  صراحةً عند الإنشاء وقابل للتصحيح من الإعدادات، ولا يُفترض ولا
  يُستنتج من العملة أو نظام العقد. (Country is the user's required
  named setting per contract, correctable in settings, never assumed
  or inferred from currency or rule set.)
- **حدود الربع والسنة المالية** لا مصدر تعاقدي لها: شهر بداية
  السنة المالية إعداد باسم المستخدم لكل عقد، لا يُفترض يناير.
  (Fiscal-year start month is the user's named setting per contract,
  never assumed to be January.)
- **التقريب**: لا مصدر أعلاه يحدد قاعدة تقريب، فهي إعداد مكتوب
  يختاره المستخدم لكل عقد من خيارات مسماة (مثلًا: كل بند نصف لأعلى
  لخانتين والإجمالي مجموع البنود المقرّبة)، وتُطبع على كل مستخلص.
  الفلوس `Decimal` من أولها لآخرها، لا `float` أبدًا. (Rounding is a
  named user-chosen rule printed on every claim; money is Decimal end
  to end.)

## الاستيراد بأمان — Import safety

- **الترميز باختيارك صراحة**: UTF-8 أو Windows-1256 (CSV العربي من
  إكسيل على ويندوز)، وفكّ الترميز صارم — ملف غير صالح بالترميز
  المختار يُرفض برسالة واضحة، ولا حرف يضيع أو يُستبدل بصمت.
  (Explicit encoding choice, strict decoding, no character lost.)
- **نفس الملف مرتين يُرفض**: بصمة محتوى الملف (SHA-256) محفوظة
  وفريدة في قاعدة البيانات لكل عقد ونوع ملف؛ التكرار يُرفض
  والإجماليات لا تتغير، فلا يُحاسَب العميل مرتين. وكذلك رقم أمر
  التغيير ورقم المستخلص لا يتكرران. وكود البند ومرجع الدفعة
  هويتهما تتجاهل حالة الحروف وصيغة المسافات وحروف التنسيق غير المرئية:
  `A1` و`a1` و`A<ZWSP>1` بند واحد لا بندين، ومرجع دفعة بصيغة مختلفة
  ظاهريًا هو نفس الدفعة ويُرفض مسمّيًا المرجع المسجل.
  (Duplicate file/document rejected; totals unchanged. Item-code
  and payment-reference identity ignores case, space spelling and
  invisible format characters.)
- **الخلية الفاضية خطأ برقم السطر**، لا تُملأ بقيمة من البرنامج —
  في الملفات وفي النماذج. (Empty required cell = row-numbered error.)
- **حماية النماذج**: كل نموذج POST يحمل رمز CSRF يتحقق منه الخادم،
  ونموذج GET لا يحمله أبدًا عشان ما يظهرش في عنوان الصفحة وسجل
  المتصفح بعد البحث،
  وطلبات POST من Origin أو Host غريب تُرفض، وGET بـHost غريب
  يُرفض مهما كانت حالة أحرف اسم الهيدر (`Host`/`HOST`/`host`
  هيدر واحد)، وHost مشوّه بيبدأ باسم محلي غريب مش محلي،
  وHost مكرر في نفس الطلب يُرفض 400 مسمّيًا القيمتين ولو
  الاتنين محليين، وطلب من غير Host أو بـHost فاضي أو بورت
  مستحيل يُرفض 400 مسمّيًا، وسلطة (authority) جوه عنوان الطلب نفسه
  مختلفة عن Host تُرفض 400 مسمّيًا، وOrigin أو Referer مكرر بقيم مختلفة يُرفض
  مسمّيًا القيم،
  و`Content-Length` غير صالح يُرفض 400 مسمّيًا
  القيمة بدل قطع الاتصال، وجسم طلب مُعلن أكبر من 20 ميجابايت
  (20971520 بايت) يُرفض 413 مسمّيًا الحد قبل قراءة أي بايت،
  وجسم وصل ناقص عن طوله المعلن يُرفض 400 مسمّيًا النقص ولا
  يُحفظ منه شيء، وانقطاع العميل في نص الطلب يتسجل سطرًا واحدًا
  هادئًا عند الخادم بدل traceback.
  (CSRF token in every POST form and in no GET form, so it never
  shows in the page address or browser history after a search; foreign
  Origin/Host POSTs and foreign-Host GETs rejected whatever the
  header-name case, and a malformed Host that merely starts with
  a loopback name is foreign, not local; a Host sent twice in
  one request is a named 400 even when both values are local,
  a request with no Host, an empty Host, or an impossible port
  is a named 400, an authority inside the request target itself
  that differs from the Host is a named 400, and an Origin or Referer repeated with different values is
  refused naming them; a malformed
  Content-Length is a named 400,
  never a dropped connection, a declared request body over
  20 MB (20971520 bytes) is a named 413 before any byte is read,
  a body that arrives incomplete is refused by name (400) with
  nothing saved, and a client disconnect mid-request is noted in
  one quiet line on the server instead of an error traceback.)
- **ملف كله خطأ يقول «0 imported»** صراحة، ولا يقول نجاحًا أبدًا
  وهو لم يُدخل شيئًا. (All-invalid file reports 0 imported.)
- **الفاصل يُكتشف ويُعرض**: فاصلة أو فاصلة منقوطة؛ ملف بفاصلة
  منقوطة يُستورد صحيحًا مع عرض الفاصل في المعاينة.
  (Semicolon CSV imports with the delimiter shown.)
- الأرقام في الملفات عشرية ASCII صريحة؛ الأرقام العربية المشرقية
  وفواصل الآلاف ونص مثل `TBD` تُبلَّغ أخطاءً برقم السطر ولا تُخمَّن.
  التواريخ بصيغتين فقط: `YYYY-MM-DD` و`DD/MM/YYYY`. تاريخ كشف
  الحصر لازم يكون جوه فترة المستخلص: التاريخ برّه الفترة يُرفض
  مسمّيًا التاريخ والفترة ولا يُحفظ شيء (في الاستيراد: كل السطور
  المخالفة مرة واحدة و0 imported)، ويُصحَّح التاريخ أو فترة
  المستخلص من الشاشة. (A measurement-sheet date must fall inside
  the claim period; an outside date is refused naming the date and
  the period, nothing is saved — on import every offending row is
  named at once and 0 is imported.)
- كشف الحصر نفسه له فحص سلامة: الكمية لازم موجبة (التصحيح السالب
  بيروح لكميات المستخلص بسبب مكتوب، GCC 44.6)، والعدد المكتوب
  لازم عدد صحيح موجب لحد 1000000، والمكان/الأبعاد/الحاصر حدّهم 300 حرف،
  وكشف الشاشة لازم فيه حقل دليل واحد على الأقل (مكان/أبعاد/عدد/تاريخ
  حصر/حاصر) وإلا الكمية لوحدها مش كشف، والأبعاد
  الرقمية (2x3x4) لازم تساوي الكمية لوحدها أو × العدد وإلا الرفض بيسمّي
  الرقمين — وتأكيد صريح `confirm_sanity` بيعدّي فرقًا له سبب حقيقي
  زي تحويل الوحدات. نفس الفحص على سطور ملف الحصر برقم السطر.
  وكشوف بند في مستخلص لازم مجموعها يساوي كمية البند الحالية في
  المستخلص، وإلا التقديم والاعتماد بيترفضوا مسمّيين البند ومجموع
  الكشوف والكمية الحالية لحد ما المستخدم يؤكد الفرق صراحة
  (`confirm_sheet_mismatch`) — جزء بس اتحصر، أو اتقاس أكتر من
  المطلوب. بند من غير كشوف زي ما هو: الدليل اختياري.
  (A measurement sheet is sanity-checked: positive quantity, a
  whole written count up to 1000000, 300-character short fields, at
  least one evidence field on a screen sheet, and numeric
  dimensions equal to the quantity alone or x count unless explicitly
  confirmed; the same checks name imported rows. The sheets attached
  to a claim for an item must total that item's current quantity in
  the claim, or submitting and certifying refuse by name -- item,
  sheet total, claimed current quantity -- until the difference is
  confirmed explicitly with confirm_sheet_mismatch; an item with no
  sheets is untouched, evidence stays optional.)

## كل إجراء له عكس أو تصحيح — Undo and correction

كل ما يُعمل من الشاشة يُعكس أو يُصحَّح من الشاشة، بلا لمس قاعدة
البيانات: عكس استيراد المقايسة (قبل بناء مستخلصات عليها)، تصحيح
كميات الحصر وحذف كشف حصر، تعديل أمر تغيير وسحبه بعكس أثره، حذف
خصم استشاري وتصحيحه قبل الاعتماد، إلغاء حجز مبلغ قبل اعتماد
مستخلصه وإلغاء إفراج عنه قبل اعتماد مستخلص الإفراج، إلغاء مسودة، إلغاء إرجاع اتسجل
بالغلط (قبل إنشاء نسخة معادة) وإلغاء مسودة النسخة المعادة، إصدار **نسخة
مصححة** من مستخلص معتمد مع حفظ الأصل موسومًا كمستبدَل وإعادة حساب
نقطة بداية المستخلص التالي من المعتمد المصحح — وتخصيصات الدفعات
السارية على الأصل بتنتقل للنسخة المصححة لحظة اعتمادها فالمبلغ
المدفوع ما يتدفعش مرتين، ولو الصافي المصحح أقل من المدفوع
الاعتماد بيطلب تأكيدًا صريحًا بالفرق المستحق الرد — وتصحيح إعدادات
العقد مع عرض أثرها على المسودات (المقدّم والمعتمد مجمّدان لا يتغيران).

Everything done from the screen can be undone or corrected from the
screen: reverse a BOQ import, correct quantities and measurement
sheets, amend/withdraw a variation order, correct a deduction before
certification, withdraw a withholding before its claim certifies and
undo its release before the releasing claim certifies, cancel a draft,
supersede a certified claim with a
corrected version (original preserved; active payment allocations
move to the corrected version when it certifies so no amount is paid
twice, and certifying below what was already paid needs an explicit
confirmation naming the overpaid difference), and correct contract
settings with the effect on drafts shown. The written reason for
reversing a payment, correcting its allocation, or archiving or
unarchiving a contract is refused past 50,000 characters naming
the actual length, with nothing changed. Archiving an already
archived contract, or unarchiving one that is not archived, is
refused naming the current state; archiving and restoring change no
recorded count, and writes resume after a restore. A correction form
resent after it already applied — materials, site diary, or purchase
payment terms stating exactly what already stands — is refused by
name as the same correction twice, so history never records a
correction that changed nothing.

## مقاولين الباطن — Subcontractors

من صفحة العقد: **مقاولين الباطن**. كل تعاقد باطن بإعداداته المسماة من
التعاقد الموقّع (عملة، محتجز، دفعة مقدمة واستردادها، قاعدة استحقاق،
تقريب، فائدة/غرامة/استقطاع صراحة حتى لو «لا شيء»، وقاعدة الصافي
السالب يختارها صاحب الشغل: ترحيل الزيادة أو صافي سالب أو رفض
الاعتماد — مفيش افتراضي). البنود مربوطة ببنود المقايسة الرئيسية،
والمستخلص الشهري: كميات مقاسة بكشف حصر، خصم اعتماد بكمية ومبلغ
يتطابقوا وسبب وإخطار وإجراء تصحيحي، وخصم مستحقات منفصل بمرجع فريد
(نفس المرجع مرتين يترفض ومايتخصمش مرتين). **سقف التخصيص**: لو مجموع
المعتمد لمقاولين الباطن على بند رئيسي هيزيد عن المعتمد تراكميًا
في المستخلص الرئيسي، الصفحة تحذّر بالكميتين (الباطن والمالك)
بالعربي والإنجليزي، والاعتماد ما يمشيش غير بتعليم تأكيد التجاوز
وسبب مكتوب يتحفظ ويظهر في صفحة المستخلص وفي سجل العقد؛ من غيرهم
الاعتماد يترفض بالبند والكميتين ومفيش حاجة تتحفظ. الدفعات جزئية بمرجع فريد، والزيادة عن الصافي تترفض،
والعكس بسبب مكتوب. الإجماليات بتاريخ يختاره المستخدم: معتمد، صافي،
مدفوع، باقي، متأخر؛ واللي تاريخ استحقاقه مش قابل للحساب (واقعة
استلام دفعة الرئيسي مش مسجلة أو بعد تاريخ العرض) يتقال كده.
قيمة البند الرئيسي المعتمدة وقيمة الباطن ما يتجمعوش أبدًا.
**كشف دفع الباطن**: من صفحة مستخلص الباطن المعتمد، الرصيد المستحق
وتاريخ الاستحقاق (قاعدة الاستحقاق المسماة + الأيام اللي صاحب الشغل
كتبها في التعاقد؛ ولو تاريخ الأساس مش مسجل يتقال إنه مش قابل
للحساب لسه) وتصدير CSV بنفس الأرقام: بنود وخصم اعتماد وخصم
مستحقات بمرجعها وسببها (المسحوب متسمّي ومستبعد)، محتجز بالنسبة
المكتوبة في التعاقد، استرداد دفعة، صافي مستحق، دفعات، مدفوع،
ورصيد مستحق (والمدفوع زيادة متسمّي مستحق الرد). الكشف من لقطة
الاعتماد المجمدة، وتصدير مستخلص مش معتمد يترفض ويسمّي حالته.
تصحيح مستخلص لأقل من المدفوع: «مدفوع زيادة Overpaid — recoverable»
يتسمّى بالمبلغ، وقاعدة صاحب الشغل المسماة عند إنشاء التعاقد
(خصم من المستخلص الجاي / مبلغ مستحق الرد لوحده / رفض الاعتماد
أقل من المدفوع) هي اللي تحكم — واللي ما اختارش الاعتماد يترفض
وبيسمّي الاختيار الناقص، مفيش افتراضي. المتأخر يتحسب لكل مقاول
باطن لوحده فما يزيدش عن الباقي أبدًا. خصم بنفس النوع والبند
والمبلغ على نفس المستخلص يترفض ويسمّي الخصم الموجود، والحفظ
بتأكيد وملحوظة مستند مختلف بس. سحب الخصم بسبب ويفضل ظاهر
ومستبعد من الإجماليات، وإعادة دفع مرجع معكوس سطر جديد مربوط
بالقديم والتاريخ ما يتكتبش فوقه.
النصوص المكتوبة في الباطن لها نفس حدود البرنامج: النطاق ووصف
البند والإجراء التصحيحي وملحوظة المستند المختلف وأسباب سحب الخصم
وعكس الدفعة وتصحيح المستخلص فوق 50,000 حرف تُرفض باسم الحقل
وطوله الفعلي ومفيش حاجة تتسجل أو تتغير، وكود البند ووحدته ومرجع
كشف الحصر ومرجع الخصم فوق 300 حرف تُرفض بنفس الطريقة؛ وعند الحد
نفسه التسجيل شغال. (Subcontractor written text carries the same
limits: scope, item descriptions, remedial action, duplicate note
and the withdraw/reverse/correction reasons over 50,000 characters
are refused naming the field and its actual length with nothing
saved or changed, and item code/unit, sheet reference and deduction
reference over 300 likewise; at the limit the entry records.)

القواعد ومصادرها: FAR 52.232-27(c)-(h) دفع الباطن خلال 7 أيام من
دفعة الحكومة وخصم بإخطار مكتوب وردّه خلال 7 أيام من التصحيح
(<https://www.acquisition.gov/far/52.232-27>)، وFAR 52.232-5(b)-(c)
إثبات واعتماد دفع الباطن
(<https://www.acquisition.gov/far/52.232-5>) — على عقود FAR بس.
غرامة تأخير الباطن بتتكتب في مستخلص شهر التأخير بس وبتبدأ بصفر، وكل مبلغ داخل في صافي مستخلص المالك أو الباطن له سطر مطبوع في الصفحة والطباعة وCSV مجموعهم الصافي.
عقد البنك الدولي Small Works ساكت عن شروط الباطن، فالشروط إعدادات
باسم صاحبها من التعاقد الموقّع ومفيش قانون مصري مُدّعى. التفاصيل
والأرقام المحسوبة بالإيد: `docs/subcontractors-design.md` و
`fixtures/subcontractors/` (معتمد 780,500.00، صافي 686,410.00،
باقي 334,665.00، متأخر 22,500.00 حتى 2027-04-15).

## كل العقود وحمل الشغل — Portfolio and workload

من الشاشة الرئيسية: **كل العقود** و**حمل الشغل**، بتاريخ عرض تختاره
انت (الخانة فاضية ومفيش «النهارده» مفترض). كل عملة في كتلة لوحدها
بإجماليها الفرعي، ومفيش إجمالي عبر العملات أبدًا. كل عقد: الأصلي
والمعدّل والمعتمد ونسبته من المعدّل (المقام مطبوع)، والمطالب غير
المعتمد لوحده (ما يدخلش المستحق ولا المتأخر)، والمحتجز والدفعة
الباقية والغرامة والصافي والمدفوع والباقي والمتأخر ومش المستحق،
وتحت كل عقد شرائحه: مستخلص وتاريخ شهادته واستحقاقه (الشهادة +
أيام دفع العقد نفسه) وصافيه والمخصص والباقي وأيام التأخير — يوم
الاستحقاق نفسه مش متأخر. خلايا النص في CSV كل العقود محمية من
صيغ الجداول زي CSV المستخلص: أي خلية تبدأ بـ`-` أو `=` أو `+`
أو `@` تتكتب بعلامة اقتباس قبلها فما تتحسبش صيغة. دفعات المالك من صفحة العقد بمرجع فريد
وتخصيص صريح على مستخلصات معتمدة يجمع مبلغ الدفعة بالظبط (مفيش
FIFO تلقائي)؛ نفس المرجع مرتين يترفض والإجماليات ما تتغيرش،
والعكس وتصحيح التخصيص بسبب مكتوب والتاريخ محفوظ. أرشفة العقد
وإلغاؤها بسبب، وحالة الفلتر مطبوعة على الشاشة والـCSV؛ والعقد
المؤرشف ما يقبلش أي شغل جديد ولا تعديل على شغل موجود — مستخلص
أو دفعة أو أمر تغيير أو استيراد مقايسة أو مقاول باطن أو حدث
مطالبة أو تغيير إعدادات أو تعديل كميات أو تقديم أو اعتماد —
(رفض مسمّى بسبب الأرشفة ومفيش حاجة بتتسجل) لحد ما تلغي أرشفته
من صفحة العقد، عشان الشغل ما يقعش مخفي برّه كل العقود. القراءة
والتقارير والنسخة الاحتياطية وإلغاء الأرشفة نفسها شغالين. حمل الشغل:
لكل مهندس واستشاري عقوده ومسوداته والمنتظر اعتماد وأقدم انتظار
والشرائح المتأخرة والمواعيد في 90 يوم. الأرقام المحسوبة بالإيد:
`fixtures/multi-contract/` (EGP متأخر 223,750.00 حتى 2027-05-15،
وUSD لوحده) والتصميم `docs/multi-contract-design.md`. مصدر قاعدة
الدفع: إعداد أيام الدفع من عقدك (SPD GCC 45: 28 يوم في النموذج،
وFAR 52.232-27: 14 يوم — البرنامج بيستخدم الرقم اللي دخلته،
مش الرقم النموذجي).
تقادم المستحقات: المعتمد ولسه ما اتدفعش متقسم شرائح تأخير
حدودها بالأيام إنت تعلنها كل مرة (مفيش حدود افتراضية)، وميعاد
الاستحقاق تاريخ الشهادة المسجل + أيام الدفع المسجلة في العقد،
واللي مالوش ميعاد مسجل بيتمسى في شريحة لوحده ومش بيتخمن،
والمدفوع بالكامل بره الجدول ومتعد، مع تصدير CSV بنفس الحدود
المعلنة. (Receivables aging: certified but unpaid aged into
bucket edges you declare each time, due date from the recorded
certificate date plus the contract's recorded payment days; a
tranche with no due date recorded is named in its own bucket,
fully paid tranches are excluded and counted, CSV export carries
the declared edges.)
سجل شهادات الدفع: كل مستخلص بصافيه المقدّم زي ما اتجمّد وقت
التقديم قصاد صافيه المعتمد زي ما اتجمّد في الشهادة، والفرق
بالمبلغ ونسبته من المقدّم — ده خصم الاستشاري اللي محتاج سبب
(GCC 44: الدفع على المعتمد). المسودة مالها رقم مقدّم، والمقدّم
المنتظر الاعتماد بره إجمالي المعتمد ومتسمّى بمبلغه، والنسخة
المستبدلة بره الإجمالي عشان مفيش مستخلص يتحسب مرتين، وتصدير
CSV سطر لكل مستخلص. (Payment certificate register: each claim's
net as frozen at submission against its net as frozen in the
certificate, variance in money and as a percent of claimed — the
consultant's cut that needs a reason, GCC 44 payment on the
certified amount. Drafts carry no claimed figure, pending claims
stay out of the certified totals and are named with their claimed
amount, superseded versions are excluded so nothing counts twice,
CSV one row per claim. A returned version is
named returned and kept out of the pending total.)
تقادم أوامر التغيير: كل أمر تغيير له تاريخ تعليم المهندس يكتبه
عند تسجيله (الفاضي بيتمسى من غير تاريخ ومش بيتخمن)، وشاشة
التقادم بتعرض حتى تاريخ تعلنه عمر كل أمر لسه غير معتمد وقيمته
المعرضة للخطر محسوبة زي ما تطبيق بنوده هيحسبها، واللي فيه بند
جديد من غير فئة غير مسعّر وبره مجموع القيمة، والمعتمد بيبين
مدة اعتماده، والمسحوب بره الحساب ومتعد، مع تصدير CSV بيطلب
تاريخ العرض. مفيش ميعاد اعتماد مخترع: العمر بيتعرض ومابيتحكمش
عليه. (Variation instruction aging: each VO carries the
instruction date the engineer records, blank named undated; at a
declared as-of the unapproved orders age from that date with value
at risk from their lines, an unpriced new-item line is named and
kept out of the sum, approved orders show approval lag, withdrawn
are excluded and counted, CSV requires the as-of. Variations are
GCC 42 in the SPD above; no approval deadline is invented.)

## فروق الأسعار وفائدة التأخير — Price adjustment and late interest

من إعدادات العقد: **أساس فروق الأسعار** اختيار باسمك — مفيش فروق
أسعار، أو معادلة **GCC 49** في SPD سبتمبر 2025
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>):
`Pc = A + Σ B·Im/Io` على إجمالي المستخلص قبل الفروق، أو مبلغ
متفاوض عليه ببنود FAR 52.216-2/-4
(<https://www.acquisition.gov/far/52.216-2>،
<https://www.acquisition.gov/far/52.216-4>) يدخل على المستخلص
بسبب مكتوب. المعاملات والمؤشرات ومصدرها ومرجعها وفترتها من عقدك
ونشرة المؤشر اللي تدخلها — البرنامج مش بيجيب مؤشرات ولا بيخمن
خانة فاضية، وA + مجموع B لازم يساوي 1 بالظبط وإلا يترفض باسم
السطر، ومؤشر أساس قريب من الصفر أو نسبة Im/Io شاذة تترفض باسمها
قبل ما توصل للمستخلص. اسم المؤشر بالعربي والإنجليزي ومصدره ومرجعه
فوق 300 حرف تُرفض برقم السطر واسم الخانة وطولها الفعلي، كلها مرة
واحدة، ومفيش حاجة بتتسجل؛ وعند الحد بالضبط بتتسجل. (An index
name_ar, name, index_source or index_reference over 300 characters
is refused naming the line, field and actual length, all at once,
and nothing is saved; at the limit it records.) أساس المحتجز (على المعتمد بعد الفروق أو قبلها) إعداد
مسمى، وسطر الفروق وPc والأساس ظاهرين على كل مستخلص؛ لو الأساس
مش مسجل المستخلص بيقول كده ومفيش تعديل صامت. مراجعة المؤشر
(الاسم وB وIo وIm والمصدر والمرجع والفترة، مع gross_before و
price_adjustment وPc) ظاهرة على صفحة المستخلص والعقد وفي تصدير
CSV، ومجمّدة مع المستخلص عند التقديم. فترة كل مؤشر شهر `YYYY-MM`
لازم تقع جوه فترة المستخلص؛ مؤشر شهر تاني (مستخلص يونيو بمؤشر
مايو مثلًا) يترفض عند الإنشاء والتعديل والتقديم والاعتماد بذكر
الفترتين، والمسودة اللي بقت قديمة بعد تصحيح الإعدادات بيظهر
عليها تحذير صريح — مفيش تطبيق صامت لمؤشر شهر غلط. تصحيح مؤشر بعد
الاعتماد سطر تصحيح بمبلغ وسبب في المستخلص التالي، والمعتمد
الأصلي ما بيتغيرش. مبلغ فروق يدوي أكبر من قيمة العقد المعدّلة
كلها ما يتقدّمش ولا يعتمد في صمت: التقديم والاعتماد بيقفوا
بذكر المبلغ وقيمة العقد لحد تأكيد صريح `confirm_sanity` في نفس
الفورم، عشان صفر زيادة في مبلغ يدوي ما يبقاش فلوس معتمدة؛
المسودة ممكن تحمله، والمبلغ العادي ما يحتاجش تأكيد.
**فائدة تأخير الدفع**: اختيار مسمى (في فائدة
أو مفيش)، والنسبة وأساس عدّ الأيام من عقدك؛ بتتحسب على كل دفعة
مالك من تاريخ استحقاقها (الشهادة + أيام دفع العقد) لحد تاريخ
الدفع، وتظهر جنب الدفعة في دفتر دفعات العقد. ولو نسخة مصححة زوّدت
صافي مستخلص معتمد، فائدة جزء الزيادة بتتحسب من استحقاق الشهادة
الأصلية (تاريخها + أيام دفع العقد) مش من شهادة التصحيح، وبتتسمى
GCC 45.2 جنب الدفعة؛ التخصيص لحد صافي الأصل هو المبلغ الأصلي،
واللي فوقه بس هو الزيادة المدفوعة
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(An increase certified in a corrected version earns GCC 45.2
interest from the original certificate's due date, named beside the
payment.) الأرقام المحسوبة
بالإيد: `fixtures/price-claims/` (Pc=1.0775، صافي 1,947,250.00،
فائدة 5,917.81 + 3,234.90 = 9,152.71) والتصميم
`docs/price-claims-payment.md`.

## المطالبات والإطالة — Claims and prolongation

من صفحة العقد: **سجل المطالبات والإطالة**. كل مطالبة برقم ومرجع
إخطار فريدين في العقد (التكرار يترفض ويسمّي الموجود)، سبب من
قائمتك، تواريخ حدث وإخطار وميعاد إخطار بالأيام من عقدك؛ البرنامج
بيحسب الأيام المنقضية وبيقول في الميعاد ولا متأخر ومش بيقرر
الاستحقاق — المصادر: SPD GCC 46/44.5/51
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>)
وFAR 52.249-10(b) (<https://www.acquisition.gov/far/52.249-10>).
بنود تكاليف الإطالة بكمية وفئة ودليل، في عمودين ما بيندمجوش:
مطلوب ومقيّم (بكمية وفئة وأساس تقييم لكل سطر)، والفرق ظاهر؛
المعتمد بس يدخل فلوس المستخلص بسطر مسمى برقم المطالبة. القرار
(مقبولة/جزئيًا/مرفوضة) بأيام معتمدة ومرجع وتاريخ، والمطالبة
المحسومة أو المسحوبة ما تتحسمش تاني ولا يتزاد عليها بنود بصمت —
إعادة الفتح بحقيقة جديدة مكتوبة الأول، والسحب بسبب، والتاريخ
محفوظ. التواريخ (حدث وإخطار وقرار) بتتفحص على الخادم: تاريخ
مش مقروء يترفض باسمه وقيمته ومفيش حاجة تتخزن، ونهاية الحدث قبل
بدايته تترفض، والإخطار قبل الحدث يترفض إلا بقاعدة مسماة من
عقدك مكتوبة في السجل. سطر الإطالة من غير أساس تقييم أو مرجع
دليل، أو بكمية أو فئة سالبة، يترفض باسمه. المرفوضة يعني أيام
معتمدة صفر ومبلغ معتمد صفر، والمعتمد أعلى من إجمالي المقيم
يترفض إلا بسبب تجاوز مسمى مكتوب. هوية المطالبة ومرجع إخطارها
بتتجاهل حالة الحروف والمسافات والحروف صفرية العرض، وأي عدد أيام
(ميعاد إخطار أو مطلوب أو معتمد) فوق 3650 يترفض باسمه، والأيام
المعتمدة أعلى من المطلوبة تترفض إلا بسبب مسمى، وسطر إطالة قيمته
أكبر من 10 أضعاف قيمة العقد يترفض إلا بتأكيد صريح. أي نص مكتوب في السجل (عنوان المطالبة وسببها ومرجع إخطارها، وصف سطر الإطالة وأساس تقييمه ومرجع دليله، مرجع القرار وأسباب التجاوز، وسبب السحب أو إعادة الفتح) فوق 50,000 حرف يترفض باسمه وطوله الفعلي ومفيش حاجة تتخزن، زي كل سبب مكتوب في الشهر. (Written register text over 50,000 characters is refused naming the field and its actual length, nothing stored.) صافي مستخلص
معتمد سالب (خصم أكبر من المستخلص) ما يعتمدش إلا بتأكيد صريح
للصافي السالب. تاريخ القرار ظاهر على
السجل، وإعادة القرار بعد إعادة الفتح بتسيب المبلغ المعتمد
القديم في التاريخ ظاهر، وتاريخ غلط متخزن من قبل بيظهر كغلطة
مسماة على بطاقته ومش بيوقع السجل كله. مرجع أي دفعة (مالك أو مقاول باطن) فريد حتى لو البرنامج
مفتوح مرتين على نفس القاعدة: التسجيل التاني يترفض ويسمّي المرجع
والإجماليات ما تتغيرش. حدود FAR لفروق
الأسعار بتتسمى لما تضرب: 52.216-2 و52.216-4 الزيادة المجمعة
حدها 10% من سعر الوحدة الأصلي، و52.216-4 مفيش تعديل لو صافي
التغيير أقل من 3% من إجمالي قيمة العقد
(<https://www.acquisition.gov/far/52.216-2>،
<https://www.acquisition.gov/far/52.216-4>). الأرقام المحسوبة
بالإيد: `fixtures/price-claims/` (CL-01 مطلوب 48,750.75 ومقيّم/
معتمد 41,250.25) والتصميم `docs/price-claims-payment.md`.

## المواد في الموقع — Materials on site

من صفحة العقد: **المواد في الموقع**. كل سجل مادة واحدة
مربوطة ببند مقايسة: المرجع والاسم والبند والوحدة والكمية
المستلمة والكمية المركبة وقيمة الوحدة ونسبة العقد وتاريخ
التسجيل. النسبة هي اللي العقد بيقولها والمستخدم يكتبها في
كل سجل — مفيش نسبة افتراضية، وبتتكتب رقم النسبة نفسه
(75 لو العقد بيقول 75%، مش 0.75)، والنسبة الفاضية أو بره
(0،100] بتترفض بالاسم ومفيش حاجة بتتسجل. قيمة المواد في
المستخلص تراكمية: اللي في الموقع (المستلم ناقص المركب) ×
قيمة الوحدة × نسبة العقد، وبتدخل إجمالي المستخلص الحالي
بالفرق عن المستخلص المعتمد اللي قبله. وفي المستخلص نفسه
إجمالي جدول البنود هو مجموع بنوده، وبعده سطر «المواد في
الموقع» سابق وحالي وتراكمي وسطر فروق الأسعار، ومجموعهم
هو إجمالي المستخلص — في الصفحة والطباعة وCSV، وفي
المستخلصات المعتمدة قبل كده لما تتعاد طباعتها، وشهر
التركيب السطر الحالي بيبان بالسالب. وفروق الأسعار السابق
بيتقرا من المستخلصات المعتمدة نفسها مش بالباقي من الإجمالي
السابق، وأي فرق يفضل بيطبع بسطر اسمه «فرق تقريب سابق». لما المادة تتركب
قيمتها تخرج من بند المواد والشغل المقاس في بند المقايسة
هو اللي يحملها، فما تتحسبش مرتين؛ والمركب أكتر من
المستلم بيترفض بالاسم. بند مقايسة مش موجود ومرجع مكرر
بيترفضوا بالاسم. استيراد CSV بنفس الأعمدة المعلنة على
الشاشة: أي سطر غلط يعني 0 imported وكل الغلطات بأرقام
سطورها، والتصدير CSV فيه اللي في الموقع وقيمة المستخلص
لكل مادة. التصحيح والإلغاء والاسترجاع بسبب مكتوب والتاريخ
محفوظ، والسجل الملغي قيمته في المستخلص صفر على الشاشة
وفي الطباعة وفي التصدير، فمايتناقضش مع الإجمالي الواقف.
ونفس القاعدة في باقي الخمسة: ساعات اليومية الملغية
المشتقة (إجمالي/منتج) صفر، وفاتورة المورد الملغية
مفوترها ومستحقها وغير مستحقها صفر، على الشاشة وفي
التصدير، فجمع أي عمود مشتق مايحسبش سجل ملغي. مفيش قاعدة منشورة بتحدد النسبة هنا: النسبة من عقد
المستخدم نفسه وبيكتبها، والبرنامج ما بيخترعهاش.
بحث الخمس شاشات (مواد، يومية، RFI/submittals، موقف تكلفة،
أوامر شراء) بيقرا اختلافات الإملاء العربي زي بعض: ة/ه وى/ي
والهمزات والتشكيل والتطويل والأرقام العربية، والسجل بيظهر
زي ما اتكتب، والإجماليات للسجلات الواقفة بس في السجل كله
والشاشة بتقول عرض كام من كام ومنها كام ملغي مايتحسبش في
الإجماليات، وبحث تشكيل أو تطويل بس مافيهوش حروف فيعرض صفر
ويتسمّى، ومسح البحث («اعرض الكل») بيرجّع السجل كله من غير ما
يغيّر سياق الشاشة اللي المهندس دخّله، زي تاريخ الـas-of في
شاشة RFI، وأي فعل من أي شاشة من الخمسة (تسجيل أو تصحيح أو
إلغاء أو استرجاع أو قرار أو استيراد) بيرجع لنفس البحث المدخل،
وفي شاشة RFI لنفس الـas-of المدخل معاه، فالمهندس يفضل على
السجل المفلتر والحكم على التأخير مايتغيّرش في صمت لليوم،
ولينك الرجوع من أي غلطة بيحفظ البحث برضه، والبحث بيقرا تاريخ السجل الظاهر على الشاشة فسبب الإلغاء أو التصحيح اللي المهندس كتبه يتلاقى بالبحث، وفي شاشة الشراء بيقرا كمان مراجع وتواريخ أذون الاستلام وفواتير المورد الظاهرة في كتلة الأمر. (Search on the five screens folds Arabic
spelling variants — ة/ه, ى/ي, hamza forms, diacritics, tatweel,
Arabic-Indic digits — records show as written, totals count
standing records only for the whole register, the screen says
showing how many of how many and how many of those are
cancelled, and a diacritics-or-tatweel-only search has no
letters to match, shows none, and says so; clearing the search
("Show all") restores the whole register without resetting
screen context the engineer entered, such as the RFI as-of
date, and every action from any of the five screens — create,
correct, cancel, restore, decision, import — returns to that
same entered search, on the RFI screen together with the same
entered as-of, so the engineer stays on the filtered register
and overdue is never silently re-judged as of today; an error's
back link keeps the search too, and search reads the record history shown on the screen, so a cancel or correction reason the engineer typed is findable, and on the purchase screen it also reads the delivery-note and supplier-invoice references and dates shown in the order block.)
(Materials delivered but not yet installed enter the claim
cumulatively at the contract percentage the user writes on
each record — no default: on-site quantity x unit value x
percentage, current claim carrying the change from the last
certified claim. A claim carries the position at its period
end: material recorded after that date enters a later claim,
never this one, however late this claim is certified. Once
installed the value leaves the
materials position and the measured BOQ work carries it, so
it is never counted twice. Materials, purchase payable and cost
position money all round by the contract's chosen rounding rule,
and the screen shows the same figures the CSV export carries.
A cancelled record's claim figure reads zero on screen, in print
and in the export, so it never contradicts the standing total.
The same rule holds across the five: a cancelled diary day's
derived gross/productive hours and a cancelled supplier
invoice's invoiced, payable and not-payable figures read zero
on screen and in the export, so summing a derived column never
counts a cancelled record.)
رسالة الرفض في المواد ودفتر الحصر واليومية وملف الحصر ومقاول
الباطن بتقول السبب بالعربي بنفس معنى الإنجليزي وبنفس القيم
(الكود والسطر والأرقام)، مش تصنيف عام. (A refusal in materials,
the measure book, the site diary, the measurement file or
subcontractors states the reason in Arabic with the same meaning
and the same values -- code, line and numbers -- as the English,
never a generic category.)

## توقع المستخلص الجاي — Next-claim forecast

من صفحة العقد: **توقع المستخلص الجاي**. التوقع بيتبني على
المسجل فعلًا: الشغل المقاس ولسه ما اتعتمدش هو كميات أحدث
مستخلص مسودة أو مقدّم التراكمية ناقص المعتمد التراكمي بند
بند، وجزء المواد هو موقف المواد في الموقع دلوقتي ناقص
الموقف اللي اتعتمد قبل كده، فالمادة اللي اتركبت تخرج من
التوقع وما تتحسبش مرتين. نسبة الاعتماد المتوقعة المستخدم
يكتبها كل مرة — مفيش نسبة افتراضية ولا قاعدة منشورة
بتحددها، والفاضية أو بره (0،100] بتترفض بالاسم والتصدير
CSV بيرفض من غيرها. الأرقام إجمالية قبل الاحتجاز
واسترداد الدفعة المقدمة والغرامات، وده مكتوب على الشاشة.
(Next-claim forecast from recorded figures only: measured
but uncertified work is the latest draft or submitted
claim's cumulative quantities minus certified, item by item;
the materials part is the current on-site position minus the
position already certified. The expected certification
percentage is entered by the user every time — no default and
no published rule fixes it. Figures are gross, before
retention, advance recovery and damages.)

## تأجير المعدات — Plant hire

من صفحة العقد: **تأجير المعدات**. كل معدة مستأجرة بسجل:
المرجع واسم المعدة والمؤجّر وتاريخ دخول الإيجار وتاريخ
الخروج (فارغ يعني لسه في الإيجار) وتاريخ الكشف والأيام
الخاملة وسعر اليوم وسعر اليوم الخامل. الأسعار من اتفاق
الإيجار والمستخدم يكتبها في كل سجل — مفيش سعر افتراضي
ولا قاعدة منشورة بتحدد سعر تأجير هنا، فالسعر الفاضي
بيترفض بالاسم. أيام الإيجار تشمل يوم الدخول ويوم
الخروج، واللي لسه في الإيجار يتحسب لحد تاريخ الكشف
المكتوب. الأيام الخاملة المستخدم يسجلها ولازم تدخل جوه
فترة الإيجار، وأيام الشغل هي أيام الإيجار ناقص الخاملة،
والتكلفة = أيام شغل × سعر اليوم + أيام خاملة × سعر
اليوم الخامل، بالـDecimal. خروج قبل دخول وأيام خاملة
أكتر من فترة الإيجار ومرجع مكرر بيترفضوا بالاسم ومفيش
حاجة بتتسجل. كشف التكلفة CSV فيه كل معدة بأيامها
وتكلفتها وسطر إجمالي، والتصحيح والإلغاء والاسترجاع بسبب
مكتوب والتاريخ محفوظ. ساعات المعدات اليومية وخمولها
بالساعة مكانها يومية الموقع؛ السجل ده لاتفاق الإيجار
وتكلفته بالأيام.
(Plant hire: each hired machine with on/off hire dates,
idle days, and daily and idle rates written by the user
from the hire agreement — no default rate. Hire days
include both end dates; a machine still on hire is costed
to the written statement date. Cost = working days x daily
rate + idle days x idle rate, in Decimal, exported as a
cost-statement CSV with a total line.)

## دفتر الحصر — Measurement book

من صفحة العقد: **دفتر الحصر**. كل سطر حصر لبند من
المقايسة بأبعاده: الطول × العرض × العمق × العدد، والموقع
ومرجع الكروكي اللي اتقاس منه وتاريخ القياس ومين قاس،
وإضافة أو خصم باختيار صريح. الأبعاد الأربعة المستخدم
يكتبها — يكتب 1 لو البعد مش منطبق، ومفيش بعد بيُفترض
ولا كمية بتتخمّن؛ البعد الفاضي أو الصفر أو السالب وبند
مش في المقايسة ومرجع مكرر بيترفضوا بالاسم ومفيش حاجة
بتتسجل. إجمالي الدفتر لكل بند (السطور الواقفة) بيقارن
بكمية المقايسة وبآخر كمية تراكمية في المستخلصات والفرق
بيتسمّى، والدفتر اللي عدّى المقايسة بيتميّز. كشوف الحصر
بتاعة كل مستخلص زي ما هي؛ الدفتر هو الحصر بالأبعاد اللي
ورا الكميات. تصدير CSV فيه السطور وجدول الفحص، والتصحيح
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ.
(Measurement book: each line is length x width x depth x
count for a BOQ item with location, sketch reference, date
and measurer, add or deduct chosen explicitly; write 1
where a dimension does not apply. The book total per item
is checked against the BOQ quantity and the latest claim
cumulative quantity, the difference named, in Decimal.)
جنب المسودة بيقارن الدفتر بتراكمي المستخلص (السابق المعتمد + الحالي
المدخل، أو التراكمي المدخل) مش بالسابق المعتمد لوحده، وملاحظة الفرق
بتفضل على صفحة المستخلص بعد التقديم؛ الكميات بس بتتطبع بثلاث خانات
عشرية، والأيام والنسب والشهور من غير أصفار زيادة (15 يوم، 5%،
2.5%)، وقيمة تجاوز المقايسة فلوس بخانتين عشريتين. (Beside the draft
the book is compared with the claim cumulative -- previous certified
plus entered current, or the entered cumulative -- not with previous
certified alone, and the differs note remains on the claim page after
submission; only quantities print three decimals, days, percents and
months print with no extra zeros, and the over-BOQ value is money at
two decimals.)

## توقعات التدفق النقدي — Cash flow forecasts

من صفحة العقد: **توقعات التدفق النقدي**. لما البرنامج الزمني
يتحدّث، المقاول بيقدم لمدير المشروع توقع تدفق نقدي محدّث
(GCC 43.1). كل نسخة بتتسجل بمرجعها وتاريخها وعملتها مكتوبة
صراحة وسطور شهورها (`YYYY-MM = amount`)؛ مرجع مكرر ولو اختلفت
حالة الحروف أو مسافة أو حرف مخفي، أو شهر مكرر في نفس النسخة،
أو مبلغ سالب، بيترفض باسمه ومفيش حاجة بتتسجل. النسخة الواقفة
الأحدث تاريخًا هي الحالية والقديمة ظاهرة متبدلة ومش بتتمسح،
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ. الصفحة بتقارن
التوقع الحالي بصافي المستخلصات المعتمدة فعليًا مجمعًا بشهر نهاية
فترة كل مستخلص، والفرق = الفعلي − المتوقع لكل شهر وللإجمالي،
وشهر فيه فعلي من غير سطر توقع بيتمسى. ونفس الصفحة بتقارن
التوقع الحالي بالمقبوض فعليًا: الدفعات الواقفة مجمعة بشهر تاريخ
دفعها (والمعكوسة ما بتتحسبش)، والفرق = المقبوض − المتوقع لكل
شهر وتراكميًا؛ شهر توقع من غير دفعات مقبوضه صفر وفرقه سالب
بكامل التوقع، وشهر مقبوض من غير سطر توقع بيتمسى ومالوش فرق
شهري. المقارنة دي بتتصدر CSV، ولو مفيش توقع حالي التصدير
بيرفض مسمّيًا كده. توقع بعملة غير عملة
العقد بيتحول لعملة العقد بسعر صرف العقد الواقف المسجل للزوج
وبيتقارن، ولو مفيش سعر واقف مسجل بيظهر بعملته ومش بيتحول
ولا بيتقارن وبيتمسى: التحويل في GCC 43.1 بأسعار صرف العقد
ومفيش سعر بيتخترع. المصدر: SPD Small Works سبتمبر 2025 GCC 43.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Cash flow forecast versions recorded by reference/date/currency
with month lines; latest standing is current, older superseded
never deleted; compared with actual certified net by period-end
month, and with actual receipts: standing payments grouped by
the month paid, reversed payments counting nowhere, variance =
receipts - forecast monthly and cumulative, a forecast month with
no payment showing receipts 0 and its full negative variance;
exported as CSV, refused by name when no current forecast is
recorded. Another currency is converted at the standing Contract
exchange rate recorded for the pair, or shown unconverted and
named when none is recorded, never at an invented rate.)

## موقف التكلفة — Cost position

من صفحة **توقعات التدفق النقدي** نفسها: **موقف التكلفة**. المهندس
بيسجل كل موقف بمرجعه وتاريخه وعملته صراحة، والتكلفة الفعلية لحد
دلوقتي وتكلفة إتمام الشغل والالتزامات (مقاولي باطن وشراء وأخرى)
أرقام بيكتبها زي ما يعرفها — البرنامج ما بيخترعش نسبة ولا هامش
ولا سعر. التكلفة النهائية المتوقعة = الفعلية + تكلفة الإتمام،
والهامش = قيمة العقد المعدّلة − التكلفة النهائية المتوقعة، والباقي
من قيمة العقد = القيمة المعدّلة − المعتمد تراكميًا. الالتزامات
شغل متعاقد عليه أصلًا داخل تكلفة الإتمام زي ما اتكتبت، فبتتقارن
بالباقي من قيمة العقد ومساحتها = الباقي − الالتزامات، ومش بتتزود
على تكلفة الإتمام مرة تانية؛ ولو عدّت الباقي بتتمسى over-committed.
موقف بعملة غير عملة العقد بيتحول بسعر صرف العقد الواقف المسجل
للزوج (GCC 43.1)، ولو مفيش سعر واقف بيظهر بعملته ومش بيتقارن
وبيتمسى. النسخة الواقفة الأحدث تاريخًا هي الحالية، والإلغاء
والاسترجاع بسبب مكتوب والتاريخ محفوظ، وفيه تصدير CSV للموقف
الحالي. دي أرقام المقاول الداخلية لإدارة تكلفته، مش قاعدة دفع في
العقد، فمفيش مصدر قانوني ليها والبرنامج بيحسب بس من اللي اتكتب.
(Cost position on the cash-flow page: actual cost, cost to
complete and commitments entered as known, Decimal throughout;
forecast final cost and margin against the revised contract value;
commitments compared with the remaining contract value and never
added to cost to complete twice; another currency converted only
at the standing Contract exchange rate, else named unconverted.)

## أسعار صرف العقد — Contract exchange rates

من صفحة العقد: **أسعار صرف العقد**. توقع التدفق النقدي
المحدّث بيضم عملات العقد المختلفة محولة بأسعار صرف العقد
(GCC 43.1). كل سجل سعر صرف واحد مكتوب في العقد: العملتين
مكتوبين صراحة ومختلفتين، والسعر موجب، واتجاهه مختار صراحة
من غير تخمين، ومرجع مصدره في العقد وتاريخه. سعر واقف واحد
لكل زوج عملات ولو معكوس، والتاني بيترفض باسمه؛ والمرجع
المكرر ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي بيترفض.
التصحيح والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ. دي
أسعار العقد لتحويل التوقعات، مش أسعار العطاء في GCC 48.1.
المصدر: SPD Small Works سبتمبر 2025 GCC 43.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(One standing Contract exchange rate per currency pair, direction
chosen explicitly, source reference and date recorded; used to
convert forecast currencies under GCC 43.1, distinct from the
GCC 48.1 bid rates.)

## رسومات as-built وكتيبات التشغيل والصيانة — As-built drawings & O&M manuals

من صفحة العقد: **رسومات as-built وكتيبات التشغيل والصيانة**. لو
الرسومات و/أو الكتيبات مطلوبة، المقاول بيسلمها في المواعيد
المكتوبة في PCC (GCC 60.1)؛ ولو ما اتسلمتش في مواعيدها أو ما
خدتش اعتماد مدير المشروع، مدير المشروع بيحجز المبلغ المكتوب في
PCC من المستحقات (GCC 60.2). كل مستند مطلوب بيتسجل بمرجعه ونوعه
المختار صراحة (رسومات as-built، كتيبات تشغيل وصيانة، أو نوع تاني
مسمى) وميعاد PCC ومبلغ الحجز وعملته مكتوبين صراحة (اكتب 0 لو
PCC مش كاتب مبلغ)؛ مرجع مكرر ولو اختلفت حالة الحروف أو مسافة أو
حرف مخفي، أو خانة فاضية، بيترفض باسمه ومفيش حاجة بتتسجل.
التسليم واعتماد مدير المشروع حقائق مسجلة بتواريخها، والاعتماد
قبل التسليم بيترفض، وتصحيح أو سحب التسليم أو الاعتماد والإلغاء
والاسترجاع بسبب مكتوب والتاريخ محفوظ. التأخير بيتحكم عليه عند
تاريخ عرض تختاره بس: المسلم متأخر بيتمسى متأخر بكام يوم، وغير
المسلم بعد ميعاده متأخر، والمسلم من غير اعتماد مستني اعتماد
مدير المشروع، والمعتمد متحرر من الحجز. مبلغ حجز GCC 60.2
الواقف عند تاريخ العرض هو مجموع مبالغ PCC للمستندات الواقفة
المتأخرة من غير تسليم أو المسلمة من غير اعتماد، كل عملة لوحدها
من غير تحويل، ونفس العملة مكتوبة بحالة حروف أو مسافة مختلفة سطر
واحد باسمها زي ما اتسجلت أول مرة. المصدر: SPD Small Works سبتمبر 2025 GCC 60.1-60.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Required as-built drawings and O&M manuals recorded with PCC due
date and withholding amount/currency; supply and PM approval as
recorded facts; lateness and GCC 60.2 withholding exposure judged
only at a chosen as-of date, per currency, never converted.)
## يومية الموقع — Site diary

من صفحة العقد: **يومية الموقع**. كل يوم سجل واحد: الطقس زي ما
اتكتب، ساعات توقف الشغل، الشغل اللي اتعمل، والعمالة (حرفة، عدد،
ساعات كل واحد، ساعات خاملة) والمعدات (اسم، عدد، ساعات، خامل)
بسطور `kind|name|count|hours_each|idle_hours`. اليوم بيتربط
بكشوف الحصر اللي بتثبت الكميات وبسجلات التأخير — حدث مطالبة أو
تأخير بأمر — اللي بيدعمها، وفك الربط بسبب مكتوب. مفيش حد طقس
ولا طول يوم قياسي ولا معدل إنتاجية مخترع: البرنامج بيضرب العدد
في الساعات ويطرح الخامل بس، والخامل إجمالي السطر كله
مش لكل واحد، والإجماليات (إجمالي/منتج/خامل
للعمالة والمعدات وساعات التوقف) للأيام الواقفة بس. نفس التاريخ
مرتين بيترفض بالتاريخ، والخامل أكبر من العدد × الساعات بيترفض
باسمه، والخانة الفاضية بتترفض باسمها ومفيش حاجة بتتسجل.
التصحيح والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ.
استيراد CSV: سطر لكل بند وحقول اليوم بتتكرر ولازم تتفق،
الأعمدة `diary_date,weather,stopped_hours,work_done,resource_kind,resource_name,count,hours_each,idle_hours`،
الترميز بيختاره المستخدم (UTF-8 أو Windows-1256) والفاصل `,` أو
`;` بيتقرا وبيتسمّى، وكل غلطة برقم سطرها وأي غلطة تعني
0 imported، وتاريخ متسجل قبل كده بيترفض فالملف نفسه مرتين ما
بيضاعفش اليومية. التصدير CSV سطر لكل بند بالإجمالي والمنتج
وكشوف وتأخيرات اليوم المرتبطة. السجلات والتفتيش من شغل العقد
(GCC 22.1 وتقارير التقدم GCC 30)، وأحداث التعويض GCC 46
والتأخير بأمر GCC 33. المصدر: SPD Small Works سبتمبر 2025
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(One diary entry per day: weather as written, stopped hours, work
done, labor and equipment lines with idle hours; days link to
measurement sheets and delay records. Totals are count x hours
minus idle, standing days only; no weather threshold, standard
day or productivity rate is invented. CSV import names its
delimiter and every bad line, and imports 0 on any error.)

## اليوميات — Dayworks

من صفحة العقد: **اليوميات**. فئات اليوميات بتتستخدم بس لما مدير
المشروع يدي تعليمات مكتوبة مقدمًا لشغل إضافي يتدفع بالطريقة دي
(GCC 55.1)، والشغل بيتسجل على نماذج معتمدة كل نموذج منها بيتراجع
ويتوقّع من مدير المشروع خلال يومين من تنفيذ الشغل (GCC 55.2)،
والدفع مشروط بنماذج موقّعة (GCC 55.3). التعليمات بتتسجل بمرجعها
وتاريخها ووصفها وعملتها مكتوبة صراحة، والنموذج بمرجعه وتاريخ
الشغل وسطور موارده (`category | resource | unit | quantity | rate`)،
والتصنيف عمالة أو معدات أو مواد (labour/plant/material) والكمية
ساعات للعمالة والمعدات والفئة اللي المستخدم يكتبها؛ مجموع كل
تصنيف والمجموع قبل النسبة باينين، وإجمالي النموذج = المجموع ×
(1 + النسبة ÷ 100) والنسبة المستخدم بيكتبها من العقد في كل نموذج
— مفيش نسبة مفترضة، والفاضية بتترفض باسمها واكتب 0 لو مفيش
نسبة. تصدير CSV سطر لكل مورد بالمجموع والنسبة وقيمة النسبة
والإجمالي وحالة الدفع. مرجع مكرر ولو اختلفت حالة الحروف
أو مسافة أو حرف مخفي، أو خانة فاضية، أو تصنيف مش من التلاتة،
أو كمية أو فئة مش فوق الصفر، أو نسبة سالبة، بيترفض باسمه ورقم
سطره ومفيش حاجة بتتسجل. التوقيع
بيتسجل بتاريخه والموقّع، وسحبه أو إلغاء النموذج أو التعليمات
واسترجاعهم بسبب مكتوب والتاريخ محفوظ. النموذج القابل للدفع هو
الواقف تحت تعليمات واقفة وشغله مش قبل تاريخ التعليمات وموقّع؛
غير الموقّع، والشغل قبل التعليمات، بيظهروا مش قابلين للدفع
بسببهم مسمّى، والتوقيع بعد يومين من الشغل بيظهر متأخر بعدد
الأيام ولسه قابل للدفع. الإجماليات لكل عملة لوحدها والعملات مش
بتتخلط ولا بتتحول. المصدر: SPD Small Works سبتمبر 2025
GCC 55.1-55.3
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Dayworks only on prior written instruction; each form verified
and signed within two days of the work; payment subject to signed
forms. Payable, signed-late and not-payable totals per currency,
every blocked form named with its reason.)
## التأمين — Insurance

من صفحة العقد: **التأمين**. التأمين بأسماء مشتركة للمالك
والمقاول من تاريخ البدء لنهاية فترة ضمان العيوب، بالمبالغ
والتحملات اللي في الشروط الخاصة PCC، لأحداث GCC 13.1 الأربعة:
(أ) فقد أو تلف الأعمال والمعدات الثابتة والمواد، (ب) المعدات،
(ج) ممتلكات أخرى، (د) إصابة شخصية أو وفاة؛ والبواليص والشهادات
تتسلم لمدير المشروع لاعتمادها قبل تاريخ البدء، وتعديل شروط
التأمين من غير اعتماده ممنوع (GCC 13.3). كل بوليصة بتتسجل كما
صدرت: مرجعها وحدثها المختار صراحة (أو حدث آخر مسمى) وشركتها
وهل هي بأسماء مشتركة مختار صراحة ومبلغها وتحملها مكتوب صراحة
(اكتب 0 لو مفيش تحمل؛ الفاضي بيترفض ومش بيتخمّن) وعملتها
ومدة تغطيتها وتاريخي التسليم والاعتماد وتاريخ البدء. مرجع مكرر
ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي بيترفض باسمه ومفيش
حاجة بتتسجل. التسليم أو الاعتماد في تاريخ البدء أو بعده واقعة
مسجلة بتتسمى «مش قبل تاريخ البدء»، مش بتترفض ولا بتتأرخ لورا،
والبوليصة اللي لسه مش معتمدة بتتسمى كده. الصفحة بتسمّي أي حدث
من الأربعة مالوش بوليصة واقفة، وبتجمع الواقف لكل حدث وعملة من
غير خلط عملات، وبتقارن نهاية كل تغطية بنهاية فترة ضمان العيوب
(تاريخ شهادة الإتمام على الختامي المعتمد + فترة الضمان المسجلة)
وبتسمّي النقص بالأيام؛ لو الشهادة مش مسجلة بتقول كده ومش
بتخمّن. التصحيح والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 13.1-13.4
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Insurance policies recorded as issued: explicit event, joint
names, amount, deductible written explicitly, currency, cover,
delivery and PM approval against the Start Date; missing GCC 13.1
events named, standing totals by event and currency, cover end
against the defects period end with any shortfall in days named.)

على نفس الصفحة قسم **مطالبات التأمين**: كل مطالبة بتتسجل على
بوليصة واقفة مسجلة بمرجعها، بعملة البوليصة، بتاريخ الحادث
وتاريخ الإخطار (الإخطار قبل الحادث بيترفض باسمه) ووصف ومبلغ
مطالبة مكتوب صراحة؛ والمسترد من شركة التأمين بيتسجل على دفعات
كما وصل بتاريخ كل دفعة، والمتبقي = المطالبة − المسترد،
والمطالبة مفتوحة لحد ما المتبقي يبقى صفر فتتسمى مستردة
بالكامل. مفيش ميعاد إخطار ولا تطبيق تحمل ولا قاعدة تسوية
مخترعة: مبلغ البوليصة والتحمل باينين جنب المطالبة، واللي
الشركة تدفعه بيتسجل كما وصل. استرداد فوق المتبقي بيترفض
باسمه ومفيش حاجة بتتسجل عشان الفلوس ما تتحسبش مرتين، وتصحيح
مبلغ المطالبة تحت المسترد المسجل بيترفض باسمه، ومرجع مطالبة
مكرر بيترفض، ومطالبة على بوليصة مش مسجلة أو ملغية بتترفض
باسمها. الإجمالي لكل عملة: مطالبة ومسترد ومتبقي والمفتوحة
بمراجعها، وتصدير CSV بنفس الأرقام، والتصحيح والإلغاء
والاسترجاع بسبب مكتوب والتاريخ محفوظ.
(Insurance claims on the same page: a claim notified under a
standing recorded policy, in the policy currency, incident and
notified dates, description and claimed amount written explicitly;
recoveries recorded in parts as they arrive; outstanding is claimed
minus recovered and a claim is open until outstanding is zero.  No
notification deadline, deductible application, or settlement rule
is invented; the policy amount and deductible stand beside the
claim.  A recovery above the outstanding amount and a correction
below the recovered amount are refused by name, so money is never
counted twice.)

## تأمين صاحب العمل واسترداد القسط — Employer-effected insurance

من صفحة العقد: **تأمين صاحب العمل واسترداد القسط**. لو المقاول
ما سلّمش أي بوليصة أو شهادة مطلوبة، صاحب العمل يقدر يعمل
التأمين اللي كان على المقاول ويسترد الأقساط اللي دفعها من
دفعات مستحقة للمقاول، ولو مفيش دفعة مستحقة يبقى القسط دين
مستحق (GCC 13.2). كل سجل بيقول اللي ما اتسلمش مختار صراحة
(بوليصة / شهادة / الاتنين)، والحدث المؤمّن، وشركة التأمين
ومرجع البوليصة اللي صاحب العمل عملها وتاريخها، والقسط اللي
دفعه Decimal بعملة مسماة وتاريخ دفعه، وحالة الاسترداد مختارة
صراحة (من دفعات مستحقة / دين مستحق / اتسترد بمرجعه وتاريخه)
ومفيش حالة بتتخمّن. اللي لسه بره واللي اتسترد بيتجمعوا لكل
عملة لوحدها من غير خلط، والتصحيح والإلغاء والاسترجاع بسبب
مكتوب والتاريخ محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 13.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Employer-effected insurance when the Contractor does not
provide a required policy or certificate: explicit missing
kind, insured event, insurer and policy, Decimal premium in a
named currency, and explicit recovery state — from payments
otherwise due, debt due if no payment is due, or recovered
with reference and date; outstanding and recovered money
totalled per currency, never mixed.)

## الالتزام بشروط التأمين — Insurance conditions compliance

من صفحة العقد: **الالتزام بشروط التأمين**. الطرفين لازم
يلتزموا بأي شروط في بوالص التأمين (GCC 13.4). كل سجل شرط واحد
في بوليصة واحدة لطرف واحد: البوليصة والشرط بيتكتبوا زي ما هما،
والطرف بيتختار صراحة صاحب عمل أو مقاول من غير افتراضي. حالة
الالتزام صريحة من غير افتراضي: ملتزم بتاريخ الفحص والدليل زي
ما اتكتب، أو عدم التزام بتاريخ اكتشافه وتفصيله وبيتمسّى ضد
GCC 13.4، أو لسه ما اتفحصش من غير تاريخ ولا دليل وبيتمسّى
مستني فحص الالتزام ضد البند، والبند مافيهوش مدة للفحص ومفيش
مدة بتتخترع. التصحيح والإلغاء والاسترجاع بسبب مكتوب والتاريخ
محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 13.4
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Both parties shall comply with any conditions of the insurance
policies, GCC 13.4: one condition of one policy for one party,
party and compliance state chosen explicitly, complied with
checked date and evidence, non-compliance with date found and
details named against the clause, or not yet checked carrying
neither; no check period is invented.)

## العمالة المحلية — Local labor allocation

من صفحة العقد: **العمالة المحلية**. زي ما هو منصوص في PCC،
المقاول يخصص مش أقل من 30% من تكلفة العمالة الكلية في العقد
لتشغيل أفراد محليين (عمالة محلية) بمهارات وخبرة مناسبة
(GCC 9.4.1). كل سجل فترة ببداية ونهاية، وتكلفة عمالة كلية
ومحلية Decimal بعملة مسماة، ونسبة PCC المطلوبة بتتكتب من PCC
ومفيش قيمة افتراضية (أقل من 30 بتترفض مسماة بالبند)، وأعداد
المحليين مهرة ونصف مهرة وغير مهرة مكتوبة صراحة (اكتب 0 لو
مفيش). النسبة المحلية وتحقيقها من عدمه ومبلغ العجز بيتحسبوا
ومبيتكتبوش، والإجمالي التراكمي لكل عملة لوحدها من غير خلط،
وفترة واقفة متداخلة في نفس العملة بتترفض مسماة عشان نفس
تكلفة العمالة ماتتحسبش مرتين. التصحيح والإلغاء والاسترجاع
بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض الإجراءات.
المصدر: SPD Small Works سبتمبر 2025 GCC 9.4.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Local labor allocation: as stated in the PCC, not less than
30% of the total labor cost to local Contractor's Personnel.
Each period records total and local labor cost as Decimal in a
named currency, the PCC percent typed from the PCC with no
default, and explicit skilled/semi-skilled/unskilled local
headcounts; the local share, meeting or below, and the
shortfall amount are derived, cumulative totals are per
currency, and an overlapping standing period in one currency
is refused so labor cost is never counted twice.)

## تدريب أفراد المقاول — Training of Contractor's Personnel

من صفحة العقد: **تدريب أفراد المقاول**. المقاول يقدّم تدريب
مناسب للأفراد المعنيين على الجوانب البيئية والاجتماعية للعقد،
شامل توعية مناسبة بحظر SEA وSH، وتدريب الصحة والسلامة المشار
إليه في GCC 18.2؛ وزي ما هو منصوص في المواصفات أو بتعليمات
مدير المشروع يتيح فرص للأفراد المعنيين يتدربوا على الجوانب
البيئية والاجتماعية بواسطة أفراد صاحب العمل؛ ويقدّم تدريب على
SEA وSH شامل منعها لأي فرد له دور إشراف على أفراد تانيين
(GCC 9.4.20). كل سجل نوعه وجمهوره مختارين صراحة من غير
افتراضي، وموضوع ومدرّب وتاريخ مجدول مكتوبين؛ تدريب SEA/SH
لجمهور مش مشرف بيترفض مسمى بالبند، وتدريب أفراد صاحب العمل
أساسه (مواصفات/تعليمات مدير المشروع) ومرجعه مطلوبين وبيترفضوا
لغيره. تاريخ التقديم وعدد الحاضرين مع بعض أو الاتنين غايبين
(awaiting provision — البند مفيهوش مهلة ومفيش مهلة مخترعة)،
والتقديم قبل المجدول بيترفض. التصحيح والإلغاء والاسترجاع بسبب
مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض الإجراءات، والمرجع
المكرر بصيغة حالة/مسافات/غير مرئي بيترفض.
المصدر: SPD Small Works سبتمبر 2025 GCC 9.4.20
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Training of Contractor's Personnel: ES aspects training
including SEA/SH prohibition sensitization and GCC 18.2 health
and safety training for relevant personnel; ES training by the
Employer's Personnel as stated in the Specification or
instructed by the Project Manager; SEA/SH training including
prevention for personnel who supervise others. Kind and
audience are chosen explicitly, the employer-personnel basis
and its reference are required only for that kind, and provided
date and attendees count come together or not at all.)
## شروط العمالة — Conditions of labor

من صفحة العقد: **شروط العمالة**. المقاول يبلّغ أفراده: (أ) أي
خصم من دفعهم وشروط الخصم طبقًا للقوانين المعمول بها أو زي ما
هو منصوص في المواصفات، و(ب) مسؤوليتهم عن ضريبة الدخل
الشخصية. وحيثما القوانين أو المواصفات تطلب، يدي إشعار كتابي
بإنهاء الشغل وتفاصيل مدفوعات نهاية الخدمة في وقت مناسب،
ويدفع كل الأجور والمستحقات في أو قبل نهاية الشغل
(GCC 9.4.2). كل سجل مجموعة أفراد بمرجع واسم وتاريخ تبليغ،
وحالة الخصومات مختارة صراحة (فيه خصومات بأساس قانون/مواصفات
وشروط مكتوبة، أو مفيش)، وحالة الضريبة (اتبلّغوا بتاريخ أو
لسه)، وحالة الشغل (شغال أو انتهى بتاريخ)، وحالة إشعار
الإنهاء (مش مطلوب، أو اتدى بتاريخ ونهاية خدمة Decimal، أو
مطلوب ولسه) — وخانات حالة تانية بتترفض مسماة. الأجور
المستحقة والمدفوع Decimal بعملة مسماة وتاريخ الدفع مطلوب
بالضبط لما المدفوع فوق صفر. غير المدفوع والتسوية والدفع بعد
نهاية الشغل (متأخر) والضريبة اللي لسه والإشعار الناقص
بيتحسبوا وبيتمسّوا ومبيتكتبوش، والإجمالي لكل عملة لوحدها من
غير خلط. التصحيح والإلغاء والاسترجاع بسبب مكتوب والتاريخ
محفوظ، والعقد المؤرشف بيرفض الإجراءات.
المصدر: SPD Small Works سبتمبر 2025 GCC 9.4.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Conditions of labor: the Contractor informs personnel about
any deduction and its conditions under the applicable laws or
the Specification and about their personal income tax
liability, gives written termination notice with severance
details where required, and pays all due wages and entitlements
on or before the end of the engagement. Every state is chosen
explicitly with cross-state fields refused, money is Decimal in
a named currency, unpaid/settled/late/tax-not-yet/notice-missing
are derived, and totals are per currency.)

## مرافق العمال — Facilities for staff and labor

من صفحة العقد: **مرافق العمال**. إلا لو المواصفات قالت غير
كده، المقاول يوفّر ويصون كل مرافق الإقامة والرفاهية اللازمة
لأفراد المقاول؛ ولو المواصفات نصّت، يدي وصول أو يوفّر خدمات
تراعي الاحتياجات البدنية والاجتماعية والثقافية لأفراد المقاول،
ويوفّر مرافق مماثلة لأفراد صاحب العمل لو المواصفات نصّت
(GCC 9.4.6). كل سجل نوعه (إقامة/رفاهية/خدمة احتياجات)
ومستفيده وأساسه مختارين صراحة من غير افتراضي، ووصف ومكان
وسعة مكتوبين؛ مرافق أفراد صاحب العمل وخدمات الاحتياجات
محتاجة أساس المواصفات ومرجعه وبيترفضوا من غيره مسميين
بالبند، ونوع الاحتياج مطلوب لخدمة الاحتياجات وبيترفض
لغيرها. تاريخ التوفير غيابه يعني awaiting provision (البند
مفيهوش تاريخ ومفيش تاريخ مخترع)، وآخر فحص صيانة محتاج تاريخ
توفير ومش قبله. التصحيح والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض الإجراءات، والمرجع
المكرر بصيغة حالة/مسافات/غير مرئي بيترفض.
المصدر: SPD Small Works سبتمبر 2025 GCC 9.4.6
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Facilities for staff and labor: necessary accommodation and
welfare facilities for the Contractor's Personnel provided and
maintained, except as otherwise stated in the Specification;
services accommodating physical, social and cultural needs,
and similar facilities for the Employer's Personnel, if stated
in the Specification. Kind, beneficiary and basis are chosen
explicitly; employer-personnel facilities and needs services
require the Specification basis and reference.)

## الإنذار المبكر — Early warning

من صفحة العقد «الإنذار المبكر»: كل إنذار بمرجع وأثر متوقع مختار
صراحة (جودة الشغل / زيادة سعر العقد / تأخير الأعمال / أثر آخر مسمى
في الوصف — مفيش افتراضي) وتاريخ الإنذار ووصف مكتوب. طلب التقدير
وتاريخه بيتسجلوا لو مدير المشروع طلبه، والتقدير نفسه بأثره السعري
في عملة مسماة وتأخيره بالأيام الكاملة (اكتب 0 لو مفيش أثر متوقع؛
الفاضي بيترفض). الإنذار المستني تقدير مطلوب بيتمسى ومدة انتظاره
تتحسب عند تاريخ عرض تختاره، والتعرض المقدر الواقف بيتجمع لكل عملة
لوحدها من غير خلط أو تحويل. تعليمات مدير المشروع الناتجة بتتسجل
بمرجعها وتاريخها. التصحيح وسحب التقدير أو التعليمات والإلغاء
والاسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض كل
الإجراءات دي بالاسم. المرجع المكرر بصيغة حالة/مسافات/غير مرئي
بيترفض مسمى ومفيش حاجة بتتسجل.

Early warning register: each warning with an explicitly chosen
expected effect (quality / Contract Price increase / delay / other
named — never defaulted), the date warned and a written description.
An estimate request and the estimate itself (price effect in a named
currency, delay in whole days, write 0 for none) are recorded when
they happen; a warning awaiting a requested estimate is named with
its wait at a chosen as-of date, and standing estimated exposure is
totalled per currency, never mixed or converted. The resulting
Project Manager instruction is recorded by reference and date.
Correction, withdrawal, cancel and restore keep history with a
written reason. Source: SPD Small Works Sep 2025 GCC 35.1–35.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
## اختبارات كشف العيوب — Defect tests

من صفحة العقد: **اختبارات كشف العيوب**. لو مدير المشروع طلب
اختبار مش منصوص عليه في المواصفات عشان يتأكد إن شغل فيه عيب،
والاختبار بيّن إن فيه عيب، المقاول يدفع تكلفة الاختبار
والعينات؛ ولو مفيش عيب، الاختبار يبقى حدث تعويض Compensation
Event. كل تعليمات بتتسجل بمرجعها وتاريخها والشغل المطلوب فحصه
وعملتها المكتوبة صراحة، والنتيجة بتتسجل بتاريخها وتكلفة
الاختبار والعينات مكتوبة صراحة (اكتب 0 لو مفيش عينات؛ الفاضي
بيترفض ومش بيتخمّن) ونتيجتها مختارة صراحة: عيب موجود أو مفيش
عيب. مرجع مكرر ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي
بيترفض باسمه ومفيش حاجة بتتسجل، ونتيجة بتاريخ قبل التعليمات
بتترفض. مين يتحمل التكلفة بيتبع النتيجة المسجلة، والاختبار
اللي لسه مالوش نتيجة بيظهر pending وتكلفته مش متوزعة،
والإجماليات لكل عملة لوحدها من غير تحويل. سحب النتيجة
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ. المصدر: SPD
Small Works سبتمبر 2025 GCC 37.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Defect-test instructions recorded as issued; result and test and
samples costs written explicitly; defect found means the
contractor bears the cost, no defect means a Compensation Event,
and a test without a result is named pending.)

## اختبارات الجودة — QC tests (cubes & materials)

من صفحة العقد: **اختبارات الجودة**. المهندس بيسجل اختبارات الجودة
الروتينية (مكعبات خرسانة، هبوط، حديد، طوب) مربوطة ببند المقايسة
اللي الشغل بتاعها، والقيمة المطلوبة ووحدتها بيكتبهم من المواصفات
بنفسه — البرنامج ما بيخترعش مقاومة ولا حد، والخانة الفاضية بتترفض
باسمها ومفيش حاجة بتتسجل. المقارنة بتتختار صراحة من غير اختيار
جاهز: على الأقل لحد أدنى زي مقاومة المكعبات، أو على الأكثر لحد
أقصى زي الهبوط. المقاس الفاضي يعني النتيجة لسه ما جتش والاختبار
pending؛ ولما تتسجل بتاريخها الحكم ناجح/راسب والفرق عن المطلوب
ونسبته بيتحسبوا من القيم المكتوبة، والراسب الواقف بيتمسّى بمرجعه
وعدد الراسب حسب البند باين. مرجع مكرر وبند مش في المقايسة ومقاس
سالب وتاريخ اختبار قبل العينة بيترفضوا بالاسم. تصحيح المقاس
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ، وتصدير CSV سطر لكل
اختبار بحكمه. دي اختبارات جودة روتينية بيعملها المقاول، مش تعليمات
كشف العيوب GCC 37.1 اللي مدير المشروع بيصدرها لما يشك في عيب —
ديك سجلها لوحده فوق. مفيش مصدر منشور لقيمة مطلوبة بعينها: الرقم
من مواصفات العقد والمستخدم بيكتبه.
(Routine QC tests linked to a BOQ item; required value and unit
written from the specification, comparison chosen explicitly, blank
measured value pending, pass/fail and margin from the written
values, failed tests named, CSV export. Distinct from GCC 37.1
defect-test instructions.)

## تسوية هالك المواد — Material wastage reconciliation

من صفحة العقد: **هالك المواد**. المهندس بيقارن استهلاك المادة
النظري — من الشغل المقاس ومعدل الاستهلاك أو الخلطة — بالفعلي اللي
اتصرف أو اتركّب، لكل بند مقايسة وفترة. نسبة الهالك المسموح وسعر
الوحدة بيكتبهم بنفسه من التقدير: البرنامج ما بيخترعش نسبة ولا
سعر، والخانة الفاضية بتترفض باسمها ومفيش حاجة بتتسجل. المسموح =
النظري × (1 + النسبة)، والفعلي فوق المسموح زيادة هالك بتتمسّى
بمرجعها وتتقيم بسعر الوحدة المكتوب بـDecimal؛ والفعلي عند المسموح
أو تحته داخل الهالك. الفرق عن النظري ونسبته باينين، وعدد الفوق
المسموح حسب البند باين. مرجع مكرر وبند مش في المقايسة ونظري صفر
وفعلي سالب وفترة مقلوبة بيترفضوا بالاسم. تصحيح الفعلي والإلغاء
والاسترجاع بسبب مكتوب والتاريخ محفوظ، وتصدير CSV سطر لكل تسوية
بحكمها وقيمة الزيادة. مفيش مصدر منشور لنسبة هالك بعينها: النسبة
من تقدير المقاول والمستخدم بيكتبها.
(Theoretical vs actual material usage per BOQ item and period;
allowance percent and unit price written by the user, allowed is
theoretical times one plus the allowance, actual beyond that is
excess wastage named and valued at the written price, CSV export.)
## فرق سعر المقايسة عن التكلفة الفعلية — Rate variance

من صفحة العقد: **فرق سعر المقايسة**. المهندس بيسجل التكلفة
الفعلية لكل وحدة من بند المقايسة من سجلات التكلفة بتاعته
وبتاريخها، والبرنامج ما بيخترعش تكلفة: الخانة الفاضية بتترفض
باسمها، والبند اللي لسه مالوش تكلفة مسجلة بيتمسّى not recorded
ومش بيتحسب صفر. الفرق لكل وحدة = سعر المقايسة ناقص التكلفة
الفعلية، ونسبة الهامش من سعر المقايسة، والكمية المحصورة هي آخر
كمية تراكمية في المستخلصات، وقيمة المقايسة والتكلفة الفعلية
والهامش على المحصور بيتحسبوا منها، والبند اللي تكلفته فوق سعره
بيتمسّى خسران باسمه. سجل واقف تاني لنفس البند بيترفض،
والتصحيح والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ، وتصدير
CSV سطر لكل بند. مفيش مصدر منشور لتكلفة فعلية بعينها: الرقم من
سجلات تكلفة المقاول والمستخدم بيكتبه.
(Tender rate against the actual unit cost the engineer writes from
his cost records, as of a date he writes; variance and margin
percent per unit, measured quantity from the latest claim,
tender/actual/margin on measured work, losing items named,
unrecorded items never zero, CSV export.)

## البنود التمهيدية — Preliminaries

من صفحة العقد: **البنود التمهيدية**. بنود التمهيديات نوعين: ثابت
(تجهيز الموقع، التأمينات) بيُستحق كله مرة واحدة، ومرتبط بالزمن
(طاقم الموقع، الكرفانات، الونش) بيُستحق بنسبة المدة المنقضية من
المدة اللي سعره مغطيها: المستحق = المبلغ × المنقضي ÷ مدة التسعير
بـDecimal. النوع والمبلغ والمدتين بيكتبهم المهندس من تسعير العقد:
البرنامج ما بيخترعش نوع ولا مبلغ ولا مدة، والخانة الفاضية بتترفض
باسمها ومفيش حاجة بتتسجل، والبند الثابت مالوش مدة فخاناتها تتساب
فاضية وكتابتها بتترفض. لو المنقضي عدّى مدة التسعير المستحق بيقف
عند المبلغ كله ويتمسّى فوق المدة، ومابيتحسبش مرتين. مرجع مكرر
ومبلغ صفر أو سالب ومدة تسعير صفر ومنقضي سالب بيترفضوا بالاسم.
تصحيح المنقضي والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ،
وتصدير CSV سطر لكل بند بمستحقه وباقيه. مفيش مصدر منشور بيقسم
التمهيديات أو يحدد مددها: التقسيم والمدد من عقد المقاول وتسعيره
والمستخدم بيكتبهم.
(Fixed preliminaries are earned in full; time-related ones earn
amount times elapsed over total days, capped at the full amount and
named over-period. Kind, amount and both day counts are written by
the user; CSV export.)
## القيمة المكتسبة — Earned value

من صفحة العقد: **القيمة المكتسبة**. القيمة المكتسبة (Earned Value
Management) مفهوم من PMI: المهندس بيكتب لكل شهر القيم التراكمية
بنفسه — المخطط PV من البرنامج، والمكتسب EV من الشغل المنفذ مقيمًا
بأسعار المقايسة، والتكلفة الفعلية AC من سجلات التكلفة. البرنامج
ما بيخترعش قيمة ولا ميزانية: الخانة الفاضية بتترفض باسمها ومفيش
حاجة بتتسجل. فرق التكلفة CV = EV − AC وفرق الجدول SV = EV − PV،
ومؤشر التكلفة CPI = EV/AC ومؤشر الجدول SPI = EV/PV بـDecimal
لأربع خانات؛ والمقام صفر يخلي المؤشر undefined مسمّى، عمره ما صفر
ولا لا نهائي. شهر واقف مكرر بيترفض، والتصحيح والإلغاء والاسترجاع
بسبب مكتوب والتاريخ محفوظ، وتصدير CSV سطر لكل شهر بمؤشراته.
(Earned value by month: the engineer writes cumulative PV, EV and
AC; CV is EV minus AC, SV is EV minus PV, CPI is EV over AC and
SPI is EV over PV, a zero denominator named undefined, CSV export.
The concept is PMI Earned Value Management; the numbers are the
user's own.)
## مقارنة عروض مقاولين الباطن — Subcontractor tender comparison

من صفحة العقد: **مقارنة عروض الباطن**. المهندس بيسجل العروض اللي
وصلت لكل حزمة شغل زي ما اتقدمت: المقاول والمبلغ والعملة،
والمطابقة بيعلنها بنفسه صراحة (مطابق/غير مطابق) من غير اختيار
جاهز — البرنامج ما بيحكمش على مطابقة عرض ولا بيفرض قاعدة ترسية،
والخانة الفاضية بتترفض باسمها ومفيش حاجة بتتسجل. لكل حزمة وعملة،
الأقل عمومًا والأقل المطابق بيتميزوا من العروض الواقفة، وكل عرض
بيبين فرقه عن الأقل المطابق بالفلوس والنسبة. الترسية بيعلنها
المهندس بسبب مكتوب، وترسية واقفة واحدة بس لكل حزمة؛ التانية
بتترفض باسم اللي اترسى عليه لحد ما الترسية تتسحب بسبب. نفس
المقاول مرتين في نفس الحزمة بيترفض باسمه، واسم الحزمة أو العملة
بحالة حروف مختلفة هو نفس الحزمة في المقارنة، وتصحيح المبلغ أو
المطابقة والإلغاء والاسترجاع بسبب والتاريخ محفوظ، وتصدير CSV سطر
لكل عرض بعلمات الأقل والفرق. مفيش مصدر منشور لمبلغ عرض أو حكم
مطابقة أو قاعدة ترسية: كلها من العروض المقدمة وقرار المهندس
والمستخدم بيكتبها.
(Subcontractor bids per work package as submitted; compliance and
award are leader-declared, the second with a reason and one standing
award per package; lowest and lowest compliant flagged per package
and currency, difference from the lowest compliant in money and
percent, CSV export.)

## توقع صرف المحتجز — Retention release forecast

من صفحة العقد: **توقع صرف المحتجز**. المحتجز بيتصرف على نصين في
GCC 50: نص عند الإتمام ونص بعد فترة الضمان (GCC 50.2)، لكن تاريخ
ومبلغ كل دفعة متوقعة المهندس بيكتبهم بنفسه من توقعه: مرجع ووصف
بكلماته وتاريخ متوقع ومبلغ بـDecimal. البرنامج ما بيخترعش تاريخ
ولا مبلغ، والخانة الفاضية والتاريخ الغلط والمبلغ الصفر أو السالب
ومرجع مكرر بيترفضوا بالاسم ومفيش حاجة بتتسجل. المحتجز الحالي هو
محتجز آخر مستخلص معتمد (نفس رقم صفحة كل العقود)، ولو لسه مفيش
مستخلص معتمد بيتمسّى والمحتجز المسجل صفر. المخطط مجموع الدفعات
الواقفة، وغير المخطط هو المحتجز ناقص المخطط، والمخطط فوق
المحتجز الحالي بيتمسّى بزيادته (ممكن يغطي محتجز لسه ما اتخصمش)
وما بيترفضش ولا بيتدفن. المتأخر بيتحكم عليه بس بتاريخ عرض
المهندس يكتبه على الشاشة، ومن غيره مفيش حكم، وتصدير CSV بيطلب
التاريخ ده وبيرفض من غيره بالاسم، سطر لكل دفعة وبشهر التوقع.
تصحيح التاريخ/المبلغ والإلغاء والاسترجاع بسبب مكتوب والتاريخ
محفوظ، وفلوس المستخلص ما بتتغيرش بالسجل ده.
(Held now from the latest certified claim; each expected release
date and amount is written by the user, planned above held is
named over-planned, overdue is judged only against an as-of date
the user writes, CSV export by expected month.)

## تعرّض غرامات التأخير المتوقع — Delay damages exposure forecast

من صفحة العقد: **تعرّض غرامات التأخير**. المهندس بيسجل سيناريوهات
إتمام متوقع — مرجع وتاريخ إتمام متوقع بيكتبه بنفسه وأساس التوقع —
والبرنامج بيحسب التعرّض لغرامات التأخير قبل ما تتخصم: أيام
التأخير بعد تاريخ الإتمام المعدّل (من سجل مدّ الإتمام، وإلا تاريخ
الإتمام التعاقدي) في معدل الغرامة اليومي المسجل في إعدادات العقد،
وبحد أقصى سقف الغرامة المسجل فيها، وغرامات التأخير نفسها في
GCC 51 زي ما العقد بيقول. البرنامج ما بيخترعش توقع ولا معدل ولا
سقف: المرجع أو التاريخ الفارغ بيترفض باسمه ومفيش حاجة بتتسجل،
ونفس المرجع مرتين واقف بيترفض، والتوقع البدري بيتمسّى بدري
وتعرّضه صفر، ولو مفيش تاريخ إتمام مسجل التعرّض بيتمسّى مش مسجل
ومش بيتحسب صفر، والسيناريو اللي وصل السقف بيتمسّى وباقي السقف
باين. التصحيح والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ،
وتصدير CSV سطر لكل سيناريو بتعرّضه.
(Delay damages exposure forecast: the engineer records forecast
completion scenarios with their basis; exposure is delay days past
the revised completion date at the contract's recorded
delay-damages rate, capped at the recorded cap, with cap headroom
and the worst standing scenario named; CSV export.)

## تقويم المستخلص الشهري — Monthly claim calendar

من صفحة العقد: **تقويم المستخلص**. المستخلص الشهري واعتماده ودفعه
هي سلسلة GCC 44/45 في عقد الأشغال الصغيرة للبنك الدولي المذكور
أعلاه، وعدد أيام كل خطوة مكتوب في العقد فالمهندس بيكتبه لكل شهر
بنفسه: التقديم مستحق بعد نهاية الفترة بأيام التقديم، والاعتماد
بعد ميعاد التقديم بأيام الاعتماد، والدفع بعد ميعاد الاعتماد بأيام
الدفع. البرنامج ما بيخترعش مدة ومفيش حاجة مختارة سلفًا، والخانة
الفاضية بتترفض باسمها ومفيش حاجة بتتسجل. التواريخ الفعلية بتتسجل
زي ما حصلت والفاضي معناه لسه ما حصلش، وكل خطوة بتبين تأخيرها أو
تبكيرها بالأيام، والتأخير المستحق بيتحكم بس عند تاريخ as-of يكتبه
المستخدم وأول خطوة واقفة في كل شهر هي اللي بتتسمى. شهر واقف مكرر
بيترفض، والتصحيح والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ،
وتصدير CSV سطر لكل شهر بمواعيده وفعلياته.
(Monthly claim calendar: the engineer writes the submission,
certification and payment day counts from the contract for every
month — GCC 44/45 chain, no invented period; due dates chain from
the period end, actual dates recorded as they happen, overdue judged
only at a user-entered as-of date, CSV export.)
## توقع استرداد الدفعة المقدمة — Advance recovery forecast

من صفحة العقد: **توقع استرداد الدفعة المقدمة**. الدفعة المقدمة في
GCC 53 وطريقة استردادها زي ما العقد بيقول ومسجلة في إعدادات العقد
(نسبة من إجمالي المستخلص، أو بنفس نسبة الدفعة، أو أقساط متساوية
على عدد مستخلصات المستخدم بيحدده، أو مبلغ يدوي في كل مستخلص)، لكن
إجمالي كل مستخلص جاي المهندس بيكتبه بنفسه من توقعه: مرجع ووصف
بكلماته ونهاية فترة متوقعة وإجمالي متوقع بـDecimal. البرنامج ما
بيخترعش إجمالي، والخانة الفاضية والتاريخ الغلط والإجمالي الصفر أو
السالب ومرجع مكرر بيترفضوا بالاسم ومفيش حاجة بتتسجل. رصيد الدفعة
الحالي هو رصيد آخر مستخلص معتمد (ومعه أي قسط دفعة مجدول لسه)، ولو
لسه مفيش مستخلص معتمد بيتمسّى والرصيد هو الدفعة المسجلة في
إعدادات العقد كلها. الاسترداد في كل مستخلص جاي بيتحسب بطريقة
العقد المسجلة وبتقريب العقد، ومقفول عند الرصيد الباقي فالدفعة ما
بتستردش مرتين، والمستخلص اللي بيكمل الاسترداد بيتمسّى واللي بعده
استرداده صفر. لو طريقة العقد يدوية، مبلغ الاسترداد اليدوي لكل
مستخلص جاي مطلوب وبيترفض فاضي، وكتابته مع طريقة تانية بتترفض بدل
ما تتجاهل في صمت. تصدير CSV سطر لكل مستخلص جاي بالاسترداد والرصيد
بعده. تصحيح التاريخ/الإجمالي والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ، وفلوس المستخلص ما بتتغيرش بالسجل ده.
(Balance now from the latest certified claim; each future gross is
written by the user; recovery follows the contract's recorded method
and rounding, capped at the outstanding balance, and the claim that
fully recovers the advance is named.)
## سجل الترانسميتالز — Document transmittals

من صفحة العقد: **سجل الترانسميتالز**. المهندس بيسجل كل ترانسميتال
زي ما اتبعتت: المرجع والموضوع والمستلم وتاريخ الإرسال، وبيكتب
بنفسه مدة تأكيد الاستلام بالأيام في كل ترانسميتال — البرنامج ما
بيخترعش مدة ولا بيختارها سلفًا، والخانة الفاضية بتترفض باسمها
ومفيش حاجة بتتسجل. ميعاد التأكيد = تاريخ الإرسال + الأيام
المكتوبة. تأكيد الاستلام بيتسجل بتاريخه ومين أكّده، والتأكيد قبل
تاريخ الإرسال أو تأكيد تاني فوق تأكيد واقف بيترفض بالاسم لحد ما
الأول يتسحب بسبب. التأخير بيتحكم عليه بس عند تاريخ عرض المستخدم
يكتبه (مفيش ساعة مخفية)، والترانسميتال اللي ميعادها عدّى من غير
تأكيد بتتمسّى متأخرة بأيامها، والتأكيد بعد ميعاده بيتمسّى متأخر
بأيامه. نفس المرجع واقف مرتين (حتى بحالة حروف مختلفة) بيترفض
باسمه، واسترجاع ملغية فوق مرجع واقف بيترفض عشان ما تتحسبش
مرتين. تصحيح تاريخ الإرسال أو الأيام والإلغاء والاسترجاع وسحب
التأكيد بسبب مكتوب والتاريخ محفوظ، وتصدير CSV سطر لكل ترانسميتال
بميعادها وحالتها عند تاريخ العرض المعلن، وبيرفض من غيره بالاسم.
مفيش مصدر منشور لمدة تأكيد استلام بعينها: المدة من اتفاق المشروع
والمستخدم بيكتبها.
(Every transmittal as sent — reference, subject, recipient, sent
date — with the acknowledgement period in days written by the
engineer on each one, never invented or preselected; due date is the
sent date plus the written days. Acknowledgement is recorded with
its date and by whom, an acknowledgement before the sent date or a
second one is refused by name, overdue is judged only at a declared
as-of date with late acknowledgements named by their days, duplicate
standing references refused, CSV export requiring the as-of date.)
## أكواد التكلفة — Cost codes: budget vs actual vs committed

من صفحة العقد: **أكواد التكلفة**. المهندس بيسجل كل كود تكلفة من
سجلات تكلفة المقاول: الكود ووصفه والميزانية والتكلفة الفعلية لحد
دلوقتي والالتزامات المفتوحة (متعاقد عليها ولسه ما بقتش فعلية)،
بعملة العقد المسجلة. التكلفة النهائية المتوقعة = الفعلي +
الالتزامات المفتوحة، فالالتزام بيتحسب مرة واحدة: لما يبقى فعلي
بيتنقل من الالتزامات للفعلي والمتوقع مابيتحركش. الفرق =
الميزانية − المتوقع، ونسبة المتوقع من الميزانية باينة (وميزانية
صفر نسبتها مش معرفة ومش صفر، ونسبة متطرفة من ميزانية ضئيلة
بتتعرض كاملة من غير ما توقع القائمة)، والكود اللي متوقعه عدّى ميزانيته
بيتمسّى فوق الميزانية باسمه في الإجمالي. البرنامج ما بيخترعش
ميزانية ولا فعلي ولا التزام: الخانة الفاضية والسالب بيترفضوا
بالاسم ومفيش حاجة بتتسجل، والصفر الصريح معناه مفيش. مفيش مصدر
منشور لتقسيم أكواد تكلفة مقاول بعينه ولا مبالغها؛ دي من سجلات
المقاول وبيكتبها المستخدم. نفس الكود مرتين واقف بيترفض،
والتصحيح والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ، وتصدير
CSV سطر لكل كود بميزانيته وفعليه والتزاماته ومتوقعه وفرقه.
(Cost codes: the engineer records each code's budget, actual cost
and open commitments from the contractor's cost records; forecast =
actual + open committed so a commitment counts once, variance =
budget − forecast, percent of budget shown with a zero budget
undefined, over-budget codes named; CSV export.)

## المشتريات طويلة الأجل — Long-lead procurement

من صفحة العقد: **المشتريات طويلة الأجل**. المعدات والمواد اللي
تصنيعها أو شحنها بياخد أسابيع لازم تتطلب قبل ما تتحتاج في الموقع
بمدة التوريد. لكل بند المهندس بيكتب مرجعه ووصفه ومورده وتاريخ
احتياجه في الموقع ومدة التوريد بالأسابيع من عرض المورد بنفسه:
البرنامج ما بيخترعش مدة توريد ولا تاريخ احتياج، والخانة الفاضية
ومدة التوريد اللي مش عدد صحيح ومرجع مكرر واقف وتسليم من غير طلب
أو قبل تاريخ الطلب بيترفضوا بالاسم ومفيش حاجة بتتسجل. آخر ميعاد
للطلب هو تاريخ الاحتياج ناقص مدة التوريد، وبعد تسجيل تاريخ الطلب
الوصول المتوقع هو تاريخ الطلب زائد مدة التوريد، والهامش هو تاريخ
الاحتياج ناقص الوصول المتوقع فالهامش السالب وصول متأخر مسمّى
بمرجعه. البند اللي لسه ما اتطلبش بيتحكم على تأخير طلبه بس عند
تاريخ as-of يكتبه المستخدم، والتسليم الفاضي معناه لسه ما اتسلّمش
والتسليم الفعلي بيبين تأخيره أو تبكيره عن تاريخ الاحتياج. تصدير
CSV سطر لكل بند بآخر ميعاد طلب والوصول المتوقع والهامش. تصحيح
وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ، وفلوس المستخلص ما
بتتغيرش بالسجل ده. مفيش مصدر منشور لمدة توريد بند بعينه؛ المدة
والتواريخ من عرض المورد وبرنامج المقاول.
(Long-lead procurement: the engineer writes the required-on-site
date and the lead time in weeks from the supplier's quotation for
every item; latest order is required minus lead, expected arrival
is order plus lead, float is required minus arrival with a negative
float named as a late arrival, and overdue-to-order is judged only
at a user-entered as-of date.)

## البرنامج وتقارير التقدم — Program & progress reports

من صفحة العقد: **البرنامج وتقارير التقدم**. في المدة المكتوبة في
PCC بعد خطاب القبول، المقاول بيقدم برنامج الأعمال (الطرق والترتيب
والتوقيت وخطة تشغيل العمالة المحلية) لاعتماد مدير المشروع، ويقدر
يعدّله في أي وقت والتعديل بيبين أثر أوامر التغيير وأحداث التعويض
(GCC 30.1)؛ التحديث بيبين التقدم الفعلي وأثره على توقيت الشغل
الباقي (GCC 30.2). تقارير التقدم والبرنامج المحدّث بيتقدموا
بفواصل مش أطول من مدة PCC، ولو البرنامج المحدّث ما اتقدمش في
مدته مدير المشروع يقدر يحجز مبلغ PCC من المستخلص الجاي ويكمل
حجزه لحد المستخلص اللي بعد تقديم المتأخر (GCC 30.3). كل تسليم
بيتسجل بمرجعه ونوعه المختار صراحة (برنامج أول/معدّل/تقرير تقدم)
وتاريخ تقديمه وتاريخ بياناته ونسب المخطط والفعلي والإتمام المتوقع
وميعاد التسليم الجاي ومبلغ حجز PCC وعملته، كله مكتوب صراحة
(اكتب 0 لو مفيش نسبة أو مبلغ؛ الخانة الفاضية بتترفض). مرجع مكرر
ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي، أو نسبة بره 0-100،
أو بيانات بعد التقديم، أو ميعاد جاي مش بعد التقديم، بيترفض
باسمه ومفيش حاجة بتتسجل. التسليم الواقف الأحدث هو الحالي، وفرقه
(فعلي − مخطط) بيظهر بالنقط ومتأخر/متقدم عن الخطة، واعتماد مدير
المشروع بيتسجل ويتسحب ويتصحح، والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ. التأخير بيتحكم عليه عند تاريخ عرض تختاره بس،
ومبلغ الحجز المستحق هو مبلغ PCC بتاع التسليم الحالي مرة واحدة،
مش مجموع على التاريخ، وكل عملة لوحدها من غير تحويل. المصدر:
SPD Small Works سبتمبر 2025 GCC 30.1-30.3
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Program for PM approval within the PCC time, revised as needed
showing Variation and Compensation Event effects; progress reports
with updated Program at PCC intervals; while an update is overdue
the PCC amount may be withheld. Current standing submission, its
planned/actual variance, and one-time withholding exposure at a
chosen as-of date.)

على نفس الشاشة جدول التقدم الشهري: اكتب نسبة الإنجاز المخططة
التراكمية لكل شهر (YYYY-MM) زي ما البرنامج المعتمد بيقولها —
مفيش منحنى مفترض ومفيش نسبة افتراضية، والخانة الفاضية أو نسبة
بره 0-100 أو شهر واقف متسجل قبل كده بيترفض باسمه. الفعلي
مابيتكتبش: بيتحسب من المعتمد بس، إجمالي المعتمد التراكمي لآخر
مستخلص معتمد فترته خلصت بنهاية الشهر على قيمة العقد المعدّلة
(الأصلي + أوامر التغيير المعتمدة المطبقة) في 100، والفرق بيظهر
بالنقط (فعلي − مخطط) وبالقيمة (معتمد − قيمة مخططة) ومتأخر أو
متقدم عن الخطة. شهر لسه مفيش مستخلص معتمد لحد نهايته معتمده
صفر ومتسمي كده، مش نسبة متخمنة. تصحيح نسبة الشهر وإلغاؤه
واسترجاعه من الشاشة بسبب مكتوب والتاريخ محفوظ، واسترجاع شهر
وفيه شهر واقف بنفس الشهر بيترفض عشان الشهر مايتحسبش مرتين،
والجدول بيتصدر CSV بنفس الأرقام. المصدر: SPD Small Works
سبتمبر 2025 GCC 30.1-30.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Monthly planned vs actual on the same screen: write each month's
cumulative planned percent from the approved program; actual is
derived from cumulative certified gross at month end over the
revised contract value, variance in points and value, CSV export.)

## اجتماعات الإدارة — Management meetings

من صفحة العقد «اجتماعات الإدارة»: كل اجتماع بمرجع ومين طلبه مختار
صراحة (مدير المشروع / المقاول — مفيش افتراضي) وتاريخه وشغله:
مراجعة خطط الشغل اللي فاضل والأمور المثارة بإجراء الإنذار المبكر.
تاريخ تسليم نسخة السجل للحاضرين والمالك بيتسجل لما يحصل، والاجتماع
المستني نسخته بيتمسى ومدة انتظاره تتحسب عند تاريخ عرض تختاره.
الأفعال اللي مسؤوليتها قررها مدير المشروع كتابة بتتسجل بمرجعها
والمسؤول عنها مختار صراحة وتاريخ القرار والميعاد، والصفحة بتعد
المفتوح واللي اتعمل والمتأخر عند تاريخ العرض. كل فعل له مالك مسمى
بالاسم يكتبه المستخدم (الفاضي بيترفض بالاسم ومفيش مالك افتراضي)،
ويمكن ربطه ببند مقايسة واحد من بنود العقد: الكود اللي مش موجود
بيترفض بالاسم ومفيش حاجة بتتسجل، والفاضي معناه مش مربوط وبيتمسى
كده. الصفحة بتعد المفتوح واللي اتعمل والمتأخر لكل مالك عند تاريخ
العرض، وتصحيح المالك أو البند أو الميعاد بسبب مكتوب والقديم ->
الجديد محفوظ. تصدير CSV سطر لكل فعل وبيطلب تاريخ العرض as_of
وبيرفض من غيره بالاسم، وخلايا الصيغ مهربة. تصحيح الشغل وسحب
التسليم أو الإتمام والإلغاء والاسترجاع للاجتماع والفعل بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض كل الإجراءات دي بالاسم.
المرجع المكرر بصيغة حالة/مسافات/غير مرئي بيترفض مسمى ومفيش حاجة
بتتسجل.

Management meeting register: each meeting with who required it
chosen explicitly (Project Manager / Contractor — never defaulted),
its date and its business of reviewing plans for remaining work and
early warning matters. The date the record copy was provided to
those attending and to the Employer is recorded when it happens; a
meeting awaiting its record copy is named with its wait at a chosen
as-of date. Actions whose responsibility the Project Manager decided
in writing carry the responsible party chosen explicitly, the
decided date and the due date, and the page counts open, done and
overdue at the chosen date. Each action names its owner, the person
who has to do it, written by the user (blank refused by name, never
defaulted), and may link to one BOQ item of the contract: an unknown
code is refused by name and nothing is stored, a blank link is named
not linked. The page counts open, done and overdue per owner at the
chosen date; correcting owner, BOQ link or due date keeps old -> new
with a written reason. The CSV export is one row per action, refuses
without the as_of date by name, and escapes formula cells.
Correction, withdrawal, cancel and
restore keep history with a written reason. Source: SPD Small Works
Sep 2025 GCC 34.1–34.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
## فحص العيوب والبحث عنها — Defect checks

من صفحة العقد: **فحص العيوب والبحث عنها**. مدير المشروع بيفحص
شغل المقاول ويخطره بأي عيوب يلاقيها، والفحص مش بيغيّر
مسؤولية المقاول عن شغله؛ ومدير المشروع يقدر يطلب من المقاول
يبحث عن عيب ويكشف ويختبر أي شغل شايف إنه ممكن يكون فيه عيب.
كل فحص وإخطار وكل تعليمات بحث وكشف بتتسجل بمرجعها ونوعها
المختار صراحة (فحص وإخطار أو تعليمات بحث — مفيش نوع افتراضي)
وتاريخها والشغل المفحوص، والنتيجة بتتسجل بتاريخها ومختارة
صراحة: عيب موجود أو مفيش عيب. مرجع مكرر ولو اختلفت حالة
الحروف أو مسافة أو حرف مخفي بيترفض باسمه ومفيش حاجة
بتتسجل، ونتيجة بتاريخ قبل الفحص بتترفض، ونتيجة تانية فوق
مسجلة بتترفض لحد ما تتسحب بسبب مكتوب. اللي لسه مالوش نتيجة
بيظهر awaiting outcome، والإجماليات عدّات للفحوص الواقفة.
سحب النتيجة والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 36.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(PM checks and defect notifications and search-and-uncover
instructions recorded as issued, kind and outcome chosen
explicitly; checking does not affect the Contractor's
responsibilities; an entry without an outcome is named
awaiting outcome.)
## التأخير بأمر مدير المشروع — Delays ordered by the Project Manager

من صفحة العقد: **التأخير بأمر مدير المشروع**. مدير المشروع يقدر
يأمر المقاول يأخر بدء أو تقدم أي نشاط في الأعمال (GCC 33.1).
كل تعليمات بتتسجل بمرجعها وتاريخها ونوعها المختار صراحة (تأخير
بدء ولا تأخير تقدم — مفيش نوع مفترض) والنشاط وتاريخ بدء
التأخير، وبعدين تعليمات الاستئناف بمرجعها وتاريخها لما الشغل
يرجع. أيام التأخير بأمر هي الفرق بين تاريخ بدء التأخير وتاريخ
الاستئناف، والإجمالي بيجمع التعليمات الواقفة المستأنفة بس.
اللي لسه ما استؤنفش بيظهر ongoing وأيامه لحد دلوقتي بتتحسب
عند تاريخ عرض تختاره بس، ومن غيره مفيش حكم بعدد الأيام. مرجع
مكرر ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي، أو بدء تأخير
قبل تاريخ التعليمات، أو استئناف قبل بدء التأخير، بيترفض باسمه
ومفيش حاجة بتتسجل. سحب الاستئناف والإلغاء والاسترجاع بسبب
مكتوب والتاريخ محفوظ. المصدر: SPD Small Works سبتمبر 2025
GCC 33.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Project Manager may instruct the Contractor to delay the
start or progress of any activity within the Works; each
instruction and its resume are recorded as issued, ordered-delay
days are the calendar difference, and an unresumed instruction is
named ongoing with days counted only at a chosen as-of date.)

## تسليم الموقع — Possession of the site

من صفحة العقد «تسليم الموقع»: كل جزء من الموقع بمرجعه واسمه زي ما
هو في العقد وتاريخ التسليم المذكور في الشروط الخاصة PCC — التاريخ
يتقري من العقد ويتكتب زي ما هو، مفيش تاريخ افتراضي. تاريخ التسليم
الفعلي بيتسجل لما يحصل: اللي اتسلّم بعد تاريخ الـPCC بيتمسى متأخر
بعدد أيامه وهو حدث تعويض Compensation Event، والجزء اللي لسه ما
اتسلّمش بيتحكم عليه قدام تاريخ الـPCC بس عند تاريخ عرض تختاره.
سحب التسليم وتصحيح اسم الجزء والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض كل الإجراءات دي بالاسم.
المرجع المكرر بصيغة حالة/مسافات/غير مرئي بيترفض مسمى ومفيش حاجة
بتتسجل.

Possession of the site register: each part of the Site with its
reference, the part as named in the contract and the PCC date read
from the contract and written as it stands — never defaulted. The
date possession was actually given is recorded when it happens:
given after the PCC date is named late by its days and is a
Compensation Event; a part still not given is judged against its
PCC date only at a chosen as-of date. Withdrawal, correction,
cancel and restore keep history with a written reason. Source: SPD
Small Works Sep 2025 GCC 20.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

## اعتماد الأعمال المؤقتة والرسومات — Temporary works & drawings approval

من صفحة العقد: **اعتماد الأعمال المؤقتة والرسومات**. المقاول
بيقدم المواصفات والرسومات اللي بتوضح الأعمال المؤقتة المقترحة
لمدير المشروع للاعتماد، وبيجيب اعتماد طرف تالت لتصميم الأعمال
المؤقتة لو مطلوب، وأي رسم المقاول بيجهزه لتنفيذ الأعمال
المؤقتة أو الدائمة لازم اعتماد مدير المشروع قبل استخدامه.
كل تقديم بيتسجل بمرجعه ونوعه المختار صراحة (أعمال مؤقتة أو
رسم مقاول — مفيش نوع افتراضي) وتاريخ تقديمه ووصفه واختيار
صريح لاعتماد الطرف التالت (مطلوب أو مش مطلوب — مفيش اختيار
افتراضي)، وقرار مدير المشروع بيتسجل بتاريخه ومختار صراحة:
اعتماد أو رفض. مرجع مكرر ولو اختلفت حالة الحروف أو مسافة أو
حرف مخفي بيترفض باسمه ومفيش حاجة بتتسجل، وقرار أو اعتماد
طرف تالت بتاريخ قبل التقديم بيترفض، وقرار تاني فوق مسجل
بيترفض لحد ما يتسحب بسبب مكتوب، واعتماد طرف تالت لتقديم
مش مطلوب له بيترفض باسمه. اللي لسه مالوش قرار بيظهر
awaiting PM approval وماينفعش يستخدم لسه، والمعتمد من مدير
المشروع ولسه مستني طرف تالت بيظهر awaiting third-party
approval، والإجماليات عدّات للتقديمات الواقفة. اعتماد مدير
المشروع مش بيغيّر مسؤولية المقاول عن تصميم الأعمال المؤقتة.
سحب القرار أو اعتماد الطرف التالت والإلغاء والاسترجاع بسبب
مكتوب والتاريخ محفوظ. المصدر: SPD Small Works سبتمبر 2025
GCC 17.1-17.5
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Temporary Works submittals and Contractor Drawings recorded
with kind and third-party requirement chosen explicitly; no
drawing is used before prior PM approval; approval does not
alter the Contractor's design responsibility.)
نفس السجل بيكمل بـRFI وsubmittals ومراجعات رسومات: كل واحد
بمرجعه ونوعه وتاريخ تقديمه وتاريخ استحقاق يكتبه المهندس
(مفيش مهلة مفترضة من البرنامج) ومراجعته وبنود المقايسة اللي
واقفة عليه، وبند مش موجود في العقد بيترفض باسمه ومفيش حاجة
بتتسجل. اللي عدى تاريخ استحقاقه ولسه مالوش قرار بيظهر
overdue، وبنود المقايسة الواقفة بتتجمع على الشاشة وبتفضى
لما القرار يتسجل. الاستيراد CSV بأعمدة معلنة وأي غلطة في أي
سطر يعني 0 imported، والتصدير CSV بنفس الأعمدة وحالة القرار.
(RFIs, submittals and drawing revisions share this register;
due dates are engineer-entered, blocked BOQ items are validated
against the contract, overdue entries and blocked items are
named on screen, and CSV import is all-or-nothing.)
## الاكتشافات الأثرية والجيولوجية — Archaeological & geological findings

من صفحة العقد: **الاكتشافات الأثرية والجيولوجية**. الحفريات
والعملات والآثار والمنشآت وأي بقايا أو عناصر ذات أهمية جيولوجية
أو أثرية أو حفرية-قديمة أو تاريخية أو معمارية أو دينية تتلاقى في
الموقع بتتحط في رعاية وعهدة المالك؛ المقاول ياخد احتياطات معقولة
ومنها تسوير منطقة الاكتشاف، ويدرّب العمال المعنيين، وينفذ
متطلبات المواصفات والقوانين، ويخطر مدير المشروع بأسرع ما يمكن
بعد الاكتشاف وينفذ تعليماته (GCC 19.1). كل اكتشاف بيتسجل بمرجعه
وتاريخ اكتشافه ونوعه المختار صراحة (حفرية، عملة أو أثر، منشأ،
بقايا أخرى ذات أهمية — مفيش نوع مفترض) ووصفه ومكانه وهل المنطقة
مسوّرة مختار صراحة (مفيش افتراضي)، وبعدين إخطار مدير المشروع
وتعليماته بمرجعها وعهدة المالك بمرجعها لما يحصلوا. اللي لسه ما
أُخطرش بيظهر awaiting PM notification وأيام انتظاره بتتحسب عند
تاريخ عرض تختاره بس، ومن غيره مفيش حكم بعدد الأيام؛ واللي أُخطر
ولسه مفيش تعليمات awaiting PM instructions، واللي اتعليم ولسه
مش في العهدة awaiting Employer custody. مرجع مكرر ولو اختلفت
حالة الحروف أو مسافة أو حرف مخفي، أو إخطار أو تعليمات أو عهدة
قبل تاريخ الاكتشاف، أو تعليمات قبل ما الإخطار يتسجل، بيترفض
باسمه ومفيش حاجة بتتسجل. سحب الإخطار أو التعليمات أو العهدة
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ. المصدر: SPD
Small Works سبتمبر 2025 GCC 19.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Findings of geological, archaeological, paleontological,
historical, architectural or religious interest are placed under
the Employer's care and custody; the Contractor fences off the
area, notifies the Project Manager as soon as practicable after
discovery, and carries out the PM's instructions; each fact is
recorded as it happens and waiting is judged only at a chosen
as-of date.)
## تعيين المحكّم — Appointment of the Adjudicator

من صفحة العقد «تعيين المحكّم»: كل مناسبة تعيين بمرجعها ومناسبتها
المختارة صراحة (تعيين أول مع خطاب القبول، أو بديل بعد استقالة أو
وفاة أو اتفاق الطرفين إنه مش شغال) وتاريخها — مفيش اختيار متعلّم
من الأول. المحكّم بيتعيّن باتفاق المالك والمقاول مع إصدار خطاب
القبول، ولو المالك ما وافقش في خطاب القبول يطلب من سلطة التعيين
المسمّاة في الشروط الخاصة PCC تعيّنه خلال 14 يوم من استلام
الطلب؛ والبديل بيتعيّن باتفاق الطرفين، ولو اختلفوا خلال 30 يوم
سلطة التعيين تعيّنه بطلب أي طرف خلال 14 يوم. طلب سلطة التعيين
بيتسجل باسمها زي ما هو في الـPCC وتاريخ استلامه، وميعاد الـ14
يوم بيتحسب من التاريخ المسجل: التعيين بعده بيتمسى متأخر بعدد
أيامه، والمناسبة اللي لسه مستنية السلطة بيتحكم عليها عند تاريخ
عرض تختاره بس. مرجع مكرر بصيغة حالة/مسافات/غير مرئي، أو طلب أو
تعيين قبل تاريخ المناسبة، أو تعيين بسلطة التعيين من غير طلب
مسجل، بيترفض باسمه ومفيش حاجة بتتسجل. سحب الطلب أو التعيين
وتصحيح الاسم والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ،
والعقد المؤرشف بيرفض كل الإجراءات دي بالاسم. المصدر: SPD Small
Works سبتمبر 2025 GCC 23.1–23.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

Appointment of the Adjudicator register: each occasion with its
reference, the occasion chosen explicitly (initial at the Letter
of Acceptance, or a replacement after resignation, death, or the
parties agreeing he is not functioning) and its date — nothing
preselected. A request to the Appointing Authority is recorded
with the authority as named in the PCC and the date the request
was received; the 14-day deadline is computed from that recorded
date, an appointment after it is named late by its days, and an
occasion still awaiting the authority is judged only at a chosen
as-of date. Withdrawal, correction, cancel and restore keep
history with a written reason. Source: SPD Small Works Sep 2025
GCC 23.1–23.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

## إجراءات المنازعات — Procedure for disputes

من صفحة العقد: **إجراءات المنازعات**. لو المقاول شايف قرار مدير
المشروع خارج السلطة اللي العقد مديهاله أو قرار خاطئ، القرار
بيتحال للمحكّم (Adjudicator) خلال 14 يوم من إخطار قرار مدير
المشروع (GCC 24.1)، والمحكّم بيقرر كتابة خلال 28 يوم من استلام
إخطار المنازعة (GCC 24.2). أتعاب المحكّم بالساعة بالسعر المحدد
في الشروط الخاصة PCC زائد المصروفات القابلة للاسترداد من
الأنواع المحددة في PCC، والتكلفة بتتقسم بالنص بين المالك
والمقاول مهما كان القرار؛ وأي طرف يقدر يحيل قرار المحكّم
للتحكيم خلال 28 يوم من القرار المكتوب، ولو محدش أحال في الـ28
يوم بيبقى قرار المحكّم نهائي وملزم (GCC 24.3)، والتحكيم بيتم
حسب إجراءات الجهة المسماة وفي المكان المحدد في PCC (GCC 24.4).
كل منازعة بتتسجل بمرجعها ومرجع قرار مدير المشروع وتاريخ إخطاره
وسببها المختار صراحة (خارج سلطة مدير المشروع أو قرار خاطئ —
مفيش سبب مفترض) ووصفها، وبعدين الإحالة للمحكّم وقراره المكتوب
بنتيجته المختارة صراحة وملخصه وإحالة التحكيم بطرفها المختار
صراحة وجهتها ومكانها من PCC وتكلفة المحكّم (ساعات × سعر PCC +
مصروفات، بعملتها المسماة، ونص كل طرف بيتحسب منها) لما يحصلوا.
الإحالة أو القرار أو إحالة التحكيم المتأخرة عن ميعادها واقعة
متسجلة بتتمسى بأيام تأخيرها ومش بتترفض؛ واللي لسه ما اتحالتش
أو مستنية قرار أو بقت نهائية وملزمة بيتحكم عليها عند تاريخ عرض
تختاره بس، ومن غيره المواعيد بتتمسى من غير حكم بعدد الأيام.
مرجع مكرر ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي، أو إحالة
قبل إخطار قرار مدير المشروع، أو قرار قبل الإحالة أو من غيرها،
أو تحكيم قبل القرار أو من غيره، بيترفض باسمه ومفيش حاجة
بتتسجل. سحب الإحالة أو القرار أو التحكيم أو التكلفة والإلغاء
والاسترجاع بسبب مكتوب والتاريخ محفوظ، والعملات مش بتتخلط.
المصدر: SPD Small Works سبتمبر 2025 GCC 24.1–24.4
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(A PM decision the Contractor believes was outside the PM's
authority or wrongly taken is referred to the Adjudicator
within 14 days of its notification; the Adjudicator decides in
writing within 28 days; the hourly PCC cost plus reimbursable
expenses is divided equally between Employer and Contractor;
either party may refer the decision to arbitration within 28
days, otherwise it is final and binding; late facts are named
late by their days and finality is judged only at a chosen
as-of date.)

## دخول الموقع والتعليمات والتدقيق — Site access, instructions & audit

من صفحة العقد «دخول الموقع والتعليمات والتدقيق»: كل حدث بمرجعه
ونوعه المختار صراحة (دخول موقع، تعليمات مدير المشروع، أو
تفتيش/تدقيق البنك) ومين والغرض وتاريخ الحدث وتاريخ الاستحقاق
زي ما هو في الطلب أو التعليمات — مفيش اختيار متعلّم من الأول
ومفيش ميعاد متخترع. المقاول يسمح لمدير المشروع ولأي شخص مأذون
منه بدخول الموقع وأي مكان الشغل بيُعمل فيه أو هيُعمل فيه
(GCC 21.1)، وينفذ تعليمات مدير المشروع المتوافقة مع قوانين
مكان الموقع (GCC 22.1)، ويحتفظ بسجلات دقيقة بتوضح تغييرات
الوقت والتكاليف (GCC 22.2)، ويسمح للبنك أو من يعيّنه بتفتيش
الموقع والحسابات والسجلات وتدقيقها (GCC 22.3). الإتمام نتيجة
مختارة صراحة وبتطابق النوع: الدخول اتسمح بيه أو اترفض،
التعليمات اتنفذت أو ما اتنفذتش لمخالفتها القانون، السجلات
اتقدمت أو اترفضت. الإتمام بعد الاستحقاق بيتمسى متأخر بعدد
أيامه، والحدث المستني بيتحكم عليه متأخر عند تاريخ عرض تختاره
بس. مرجع مكرر بصيغة حالة/مسافات/غير مرئي، أو نتيجة مش من
النوع، أو استحقاق أو إتمام قبل الحدث، بيترفض باسمه ومفيش حاجة
بتتسجل. سحب الإتمام وتصحيح مين/الغرض والإلغاء والاسترجاع بسبب
مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض كل الإجراءات دي
بالاسم. المصدر: SPD Small Works سبتمبر 2025 GCC 21.1, 22.1–22.3
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

Site access, instructions & audit register: each event with its
reference, the kind chosen explicitly (site access, PM
instruction, or Bank inspection/audit), who, the purpose, the
event date and the due date as stated in the request or
instruction — nothing preselected, no invented deadline.
Completion is an explicit outcome matching the kind (access
given/refused, instruction carried out or not carried out as
unlawful, records provided/refused); completion after the due
date is named late by its days, and an awaiting event is judged
overdue only at a chosen as-of date. Withdrawal, correction,
cancel and restore keep history with a written reason. Source:
SPD Small Works Sep 2025 GCC 21.1, 22.1–22.3
## اعتماد التعبئة ومراجعة C-ESMP — Mobilization approval & C-ESMP review

من صفحة العقد «اعتماد التعبئة ومراجعة C-ESMP»: كل تقديم بمرجعه
ونوعه المختار صراحة (تدابير تعبئة للموقع، أو خطة MSIP إضافية،
أو تحديث C-ESMP بعد مراجعة) وتاريخ تقديمه ووصفه — مفيش اختيار
متعلّم من الأول. المقاول ما يعبّيش للموقع إلا باعتماد مدير
المشروع للتدابير المقترحة لمعالجة المخاطر البيئية والاجتماعية
بتطبيق خطط MSIP ومدونة السلوك من العرض على الأقل، وأي MSIP
إضافية للشغل الجارى بتتقدم لاعتماده، وكلها بتكوّن خطة C-ESMP
اللي بتتراجع دوريًا بما لا يقل عن كل ست شهور وتتحدّث وتتقدم
المحدّثة لاعتماده. قرار مدير المشروع (اعتماد أو رفض، اختيار
صريح) بيتسجل بتاريخه؛ وتاريخ التعبئة ما يتسجلش إلا على تقديم
تعبئة معتمد ومش قبل تاريخ الاعتماد، والاعتماد ما يتسحبش طول
ما تاريخ تعبئة واقف عليه. ميعاد المراجعة الجاية ست شهور
تقويمية من آخر اعتماد تحديث C-ESMP واقف، وبيتحكم عليه
متأخر عند تاريخ عرض تختاره بس، ولو مفيش تحديث معتمد مسجل
البرنامج بيقول كده ومش بيخمّن ميعاد. مرجع مكرر بصيغة
حالة/مسافات/غير مرئي، أو قرار قبل التقديم أو فوق قرار مسجل،
بيترفض باسمه ومفيش حاجة بتتسجل. سحب القرار أو التعبئة وتصحيح
الوصف والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد
المؤرشف بيرفض كل الإجراءات دي بالاسم. المصدر: SPD Small Works
سبتمبر 2025 GCC 16.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

Mobilization approval and C-ESMP review register: each
submission with its reference, the kind chosen explicitly
(mobilization measures, an additional MSIP, or a C-ESMP review
update), its submitted date and description — nothing
preselected. The Contractor shall not mobilize to the Site
unless the Project Manager approves the measures proposed to
address environmental and social risks and impacts, applying at
a minimum the MSIPs and Code of Conduct from the Bid; additional
MSIPs for ongoing Works are submitted for PM approval, and
together they form the C-ESMP, reviewed not less than every six
months, updated, and submitted for PM approval. A mobilization
date is recorded only on an approved mobilization submission and
not before the approval date, and the approval cannot be
withdrawn while a mobilization date stands on it. The next
review falls due six calendar months after the latest standing
approved C-ESMP update approval and is judged overdue only at a
chosen as-of date. Withdrawal, correction, cancel and restore
keep history with a written reason. Source: SPD Small Works Sep
2025 GCC 16.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
## المقاولون الآخرون ومشاركة الموقع — Other contractors & site sharing

من صفحة العقد: **المقاولون الآخرون ومشاركة الموقع**. المقاول
بيتعاون وبيشارك الموقع مع مقاولين تانيين وجهات عامة ومرافق
والمالك بين التواريخ اللي في جدول المقاولين الآخرين المشار إليه
في الشروط الخاصة PCC، وبيوفر لهم التسهيلات والخدمات الموصوفة في
الجدول؛ والمالك يقدر يعدّل الجدول ولازم يخطر المقاول بالتعديل
(GCC 8.1). وكمان، زي ما المواصفات بتقول أو مدير المشروع بيأمر،
المقاول بيتعاون ويدي فرص مناسبة لموظفي المالك أو غيرهم اللي
اتخطر بيهم عشان يعملوا أي تقييم بيئي واجتماعي (GCC 8.2). كل
مشاركة بتتسجل بمرجعها ونوعها المختار صراحة (مقاول آخر أو جهة
عامة أو مرفق أو المالك أو تقييم بيئي واجتماعي — مفيش نوع مفترض)
والطرف ومصدرها المختار صراحة (الجدول أو المواصفات أو تعليمات
مدير المشروع) وتواريخ جدولها والتسهيلات والخدمات المستحقة زي ما
هي مكتوبة، وبعدين بداية المشاركة ونهايتها وتعديلات الجدول
بتاريخ إخطارها لما يحصلوا. أيام الجدول شاملة الطرفين، والتداخل
بين جداول واقفة بيتحسب بالأيام. البداية المتأخرة عن أول الجدول
والنهاية بعد آخره واقعة متسجلة بتتمسى بأيامها ومش بتترفض؛
واللي مستنية تبدأ أو جاية بيتحكم عليها عند تاريخ عرض تختاره
بس. تعديل الجدول بيحفظ التواريخ الأصلية، وسحب التعديل بيرجع
الجدول اللي قبله، وسحب البداية ممنوع ونهاية المشاركة واقفة.
مرجع مكرر ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي، أو
نهاية جدول قبل بدايته، أو نهاية مشاركة قبل بدايتها أو من غيرها،
أو تعديل بعد نهاية المشاركة، بيترفض باسمه ومفيش حاجة بتتسجل.
تصحيح الطرف والتسهيلات والسحب والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 8.1–8.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Cooperate and share the Site with other contractors, public
authorities, utilities and the Employer between the Schedule of
Other Contractors dates referred to in the PCC, providing the
facilities and services described in the Schedule; the Employer
may modify the Schedule and shall notify the Contractor; ES
assessment opportunities are allowed as stated in the
Specification or instructed by the PM. Kind and source are
chosen explicitly, schedule days are inclusive, overlaps are
counted in days, late starts and overruns are named by their
days, and awaiting/upcoming is judged only at a chosen as-of
date.)

## الموردون — Suppliers

من صفحة العقد: **الموردون**. المقاول بياخد إجراءات يلزم بيها
مورديه (غير المقاولين من الباطن) ما يشغّلوش عمالة قسرية بما
فيها الاتجار بالبشر (GCC 27.1) ولا عمالة أطفال (27.2)،
ويتبنّوا إجراءات وتدابير تخفيف كافية لمشاكل السلامة الخطيرة
اللي تخص أفرادهم (27.3). والخامات الطبيعية بتتاخد بس من
موردين يقدروا يثبتوا بالتحقق والشهادات المطلوبة إن الحصول
عليها مش بيساهم في خطر تحويل أو تدهور كبير للموائل الطبيعية
أو الحرجة (27.4). كل حالة بتتسجل بمرجعها ونوعها المختار
صراحة (عمالة قسرية أو عمالة أطفال أو مشكلة سلامة خطيرة أو
خامات طبيعية — مفيش نوع مفترض) والمورد وتاريخ معرفتها
ووصفها، وبعدين إلزام المورد بالإصلاح والإصلاح نفسه أو
الاستبدال بمورد بديل مسمّى لما يحصلوا. لو الحالة اتعرفت
والمورد ما صلّحش (أو ما قدرش يكمل يثبت في الخامات
الطبيعية) الاستبدال بيحصل في فترة معقولة؛ و«فترة معقولة»
مالهاش رقم في المصدر فمفيش رقم متخمّن، والمفتوح بيتحكم
عليه بقاله قد إيه عند تاريخ عرض تختاره بس. مرجع مكرر ولو
اختلفت حالة الحروف أو مسافة أو حرف مخفي، أو طلب إصلاح قبل
تاريخ المعرفة، أو إصلاح أو استبدال من غير طلب إصلاح أو
قبله، أو استبدال بعد إصلاح متسجل، أو واقعة تانية فوق
متسجلة، بيترفض باسمه ومفيش حاجة بتتسجل. سحب طلب الإصلاح
ممنوع ولسه إصلاح أو استبدال واقف عليه. تصحيح المورد
والوصف والسحب والإلغاء والاسترجاع بسبب مكتوب والتاريخ
محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 27.1–27.4
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Require suppliers other than Subcontractors not to employ
forced labor including trafficked persons (27.1) or child
labor (27.2), and to adopt adequate procedures and
mitigation for serious safety issues (27.3); natural
resource materials only from suppliers that can demonstrate
no significant conversion or degradation of natural or
critical habitats (27.4). Identified cases are remedied by
the supplier, or the supplier is substituted within a
reasonable period — no number is invented for that period,
and open age is judged only at a chosen as-of date.)

## تعديل الضرائب — Tax adjustments

من صفحة العقد: **تعديل الضرائب**. مدير المشروع بيعدّل سعر
العقد لو الضرائب أو الرسوم أو أي جبايات تانية اتغيرت بين
تاريخ 28 يوم قبل تقديم العطاءات للعقد وتاريخ آخر شهادة
إتمام؛ والتعديل هو التغيير في مبلغ الضريبة المستحقة على
المقاول، بشرط إن التغييرات ما تكونش منعكسة أصلًا في سعر
العقد ولا نتيجة لبند GCC 49 (GCC 47.1). كل تغيير بيتسجل
بمرجعه ونوعه المختار صراحة (ضريبة أو رسوم جمركية أو جباية
أخرى — مفيش نوع مفترض) وتاريخ التغيير وتاريخ تقديم العطاء
وآخر شهادة إتمام لو صدرت والمبلغ المتغير بعملته المسماة،
واختيار صريح هل هو منعكس أصلًا في السعر وهل هو نتيجة
GCC 49. النافذة بتفتح 28 يوم قبل تقديم العطاء وبتتحسب
شاملة الطرفين وبتتسمّى لكل سجل؛ والمستبعد — قبل النافذة
أو بعد آخر شهادة إتمام أو منعكس أصلًا أو نتيجة GCC 49 —
بيتمسّى بسبب استبعاده ومش بيقبل تعديل. تعديل مدير المشروع
واقعة بتتسجل بتاريخها ومرجعها على المستحق بس ومش مرتين،
والإجماليات لكل عملة لوحدها والعملات مش بتتخلط. مرجع مكرر
ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي، أو مبلغ صفر
أو فاضي، أو خانة اختيار فاضية، بيترفض باسمه ومفيش حاجة
بتتسجل. تصحيح المبلغ والوصف بعد سحب التعديل، والسحب
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 47.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Project Manager adjusts the Contract Price if taxes,
duties or other levies changed between 28 days before bid
submission and the last Completion certificate, by the
change in tax payable, provided the change is not already
reflected in the Contract Price and is not a GCC 49 result.
The window is judged inclusive at both ends and named per
entry; excluded changes are named and cannot be adjusted.)

## أحداث المخاطر — Risk events

من صفحة العقد: **أحداث المخاطر**. صاحب العمل بيتحمل
المخاطر اللي العقد بيقول إنها مخاطر صاحب العمل، والمقاول
بيتحمل اللي العقد بيقول إنها مخاطر المقاول (GCC 10.1).
من تاريخ البدء لحد شهادة فترة العيوب، مخاطر صاحب العمل
(GCC 11.1): (أ) الإصابة أو الوفاة أو فقد أو تلف
الممتلكات — غير الأعمال والمعدات الثابتة والخامات
والمعدات — بسبب استخدام الموقع اللي لا مفر منه أو إهمال
صاحب العمل أو مخالفته أو تدخله؛ (ب) تلف الأعمال
والمعدات الثابتة والخامات والمعدات بسبب خطأ صاحب العمل
أو تصميمه أو الحرب أو التلوث الإشعاعي اللي بيأثر مباشرة
على البلد. ومن تاريخ الإتمام لحد شهادة فترة العيوب، فقد
أو تلف الأعمال والمعدات الثابتة والخامات مخاطرة صاحب
عمل (GCC 11.2) إلا لو بسبب عيب كان موجودًا عند الإتمام
أو حدث قبل الإتمام مش مخاطرة صاحب عمل أصلًا أو أنشطة
المقاول في الموقع بعد الإتمام. واللي مش مخاطرة صاحب عمل
فهو مخاطرة مقاول من تاريخ البدء لحد شهادة فترة العيوب
(GCC 12.1). كل حدث بيتسجل بمرجعه وموضوعه وسببه المختارين
صراحة — مفيش اختيار مفترض — وتاريخ الحدث وتاريخ البدء
وتاريخ الإتمام وشهادة فترة العيوب لو معروفين والتكلفة
المقدرة بعملتها المسماة؛ التوزيع بيتحسب وبيتمسّى ببنده،
والحدث قبل تاريخ البدء أو بعد شهادة فترة العيوب بره
الفترات المذكورة ومش بيتنسب لحد ولا يدخل إجماليات
العملات، والإجماليات لكل عملة لوحدها مقسومة صاحب
عمل/مقاول والعملات مش بتتخلط. الإصلاح واقعة بتتسجل
بتاريخها وتكلفتها الفعلية مرة واحدة ومش قبل الحدث،
وتصحيح التقدير والوصف بعد سحب الإصلاح، والسحب والإلغاء
والاسترجاع بسبب مكتوب والتاريخ محفوظ. مرجع مكرر ولو
اختلفت حالة الحروف أو مسافة أو حرف مخفي، أو موضوع أو
سبب فاضي، أو تكلفة سالبة أو فاضية، أو ترتيب تواريخ
مقلوب، بيترفض باسمه ومفيش حاجة بتتسجل.
المصدر: SPD Small Works سبتمبر 2025 GCC 10.1, 11.1, 11.2, 12.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Employer risks GCC 11.1(a)/(b) from the Start Date until
the Defects Liability Certificate; loss/damage to
Works/Plant/Materials after Completion is Employer risk
under GCC 11.2 except its three named exceptions; anything
not an Employer risk is a Contractor risk under GCC 12.1.
Events outside the stated periods are named as such and
allocated to nobody.)

## أسعار صرف العطاء — Bid exchange rates

من صفحة العقد: **أسعار صرف العطاء**. لو الدفع بعملات غير
عملة بلد صاحب العمل المحددة في الشروط الخاصة، أسعار
الصرف المستخدمة في حساب المبالغ المستحقة هي الأسعار
المذكورة في عطاء المقاول (GCC 48.1). كل عملة دفع بتتسجل
بعملة بلد صاحب العمل المسماة صراحة — مفيش عملة مفترضة،
ونفس العملة بتترفض مسمّاة لأن البند بيغطي العملات التانية
بس — وسعر العطاء موجب واتجاهه مختار صراحة (وحدات عملة
بلد صاحب العمل لكل وحدة دفع، أو العكس) عشان الاتجاه
مايتخمنش، ومرجع العطاء وتاريخه. سعر واحد واقف لكل عملة
دفع في العقد؛ التكرار ولو اختلفت حالة الحروف أو مسافة أو
حرف مخفي بيترفض باسمه ومفيش حاجة بتتسجل، والتصحيح
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ. التحويل
من عملة دفع متسجلة لعملة بلد صاحب العمل بيستخدم سعر
العطاء حسب اتجاهه المذكور وبيتمسّى بـGCC 48.1، والعملة
اللي مش متسجلة بتترفض مسمّاة ومفيش سعر بيتخترع.
المصدر: SPD Small Works سبتمبر 2025 GCC 48.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Where payments are made in currencies other than the
currency of the Employer's country specified in the PCC, the
exchange rates used for calculating the amounts to be paid
shall be the exchange rates stated in the Contractor's Bid;
one standing bid rate per payment currency, direction chosen
explicitly, unrecorded currencies refused named.)

## أجزاء تصميم المقاول — Contractor design parts

من صفحة العقد: **أجزاء تصميم المقاول**. المقاول بينفذ
ويركب الأعمال حسب المواصفات والرسومات (GCC 15.1). ولو
العقد بيحدد إن المقاول يصمم جزء من الأعمال الدائمة،
يراعي متطلبات صاحب العمل اللي ممكن تشمل، لو مذكورة في
المواصفات: (أ) تصميم العناصر الإنشائية مع مراعاة تغير
المناخ، (ب) الوصول الشامل، (ج) مخاطر تعرض الجمهور
للحوادث التشغيلية أو المخاطر الطبيعية ومنها الطقس
المتطرف (GCC 15.2). كل جزء بيتسجل بمرجع المواصفات
والرسومات وأساسه المختار صراحة — تصميم مقاول محدد في
العقد أو تنفيذ حسب المواصفات والرسومات بس، مفيش أساس
مفترض — وكل اعتبار من التلاتة بيتختار صراحة مذكور في
المواصفات ولا لأ؛ المذكور لازم يتسمّى بنده، وبند على
اعتبار مش مذكور بيترفض، واعتبارات على جزء تنفيذ بس
بتترفض مسمّاة. جزء التصميم اللي ولا اعتبار مذكور له
بيتمسّى كده ومفيش اعتبار بيتخترع، والتصحيح والإلغاء
والاسترجاع بسبب مكتوب والتاريخ محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 15.1-15.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor shall construct and install the Works in
accordance with the Specification and Drawings (GCC 15.1).
If the Contract specifies that the Contractor shall design
any part of the permanent Works, the Contractor shall take
into account the Employer's requirements which may include,
if stated in the Specification: climate change in structural
design, universal access, and incremental public-exposure
risks (GCC 15.2); each consideration is chosen explicitly
and a stated one names its Specification clause.)
## نسب العملات — Currency proportions

من صفحة العقد: **نسب العملات**. ما لم يُذكر خلاف ذلك، كل
الدفعات والخصومات بتتدفع أو بتتخصم بنسب العملات المكوّنة
لسعر العقد (GCC 45.3). كل نسبة بتتسجل بعملتها مسماة
ونسبتها المئوية Decimal مكتوبة من العقد — مفيش نسبة
افتراضية — وأساسها مختار صراحة: نسبة من العملات المكوّنة
لسعر العقد، أو مذكورة خلاف ذلك ولازم يتسمّى مكان ذكرها
(ومكان ذكر على الأساس الأول بيترفض). عملة واحدة لها نسبة
واقفة واحدة، ومجموع النسب الواقفة مايعدّيش 100% وبيترفض
مسمّيًا GCC 45.3 لو عدّى؛ والمجموع الناقص باقيه بيتسمّى
غير مخصص ومفيش عملة بتتخترع له. تقسيم مبلغ مكتوب صراحة
على الصفحة بيدي كل عملة واقفة مبلغ × النسبة ÷ 100 بـDecimal
بالظبط، والباقي غير المخصص بيتسمّى. التصحيح والإلغاء
والاسترجاع بسبب مكتوب وبيتعاد فحص المجموع والعملة،
والتاريخ محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 45.3
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Unless otherwise stated, all payments and deductions shall be
paid or charged in the proportions of currencies comprising
the Contract Price (GCC 45.3); each proportion is typed from
the Contract with its basis chosen explicitly, standing
proportions never total over 100%, and any remainder is named
unallocated.)
## تصحيح مؤشرات الأسعار — Price-index corrections

من صفحة العقد: **تصحيح مؤشرات الأسعار**. لو قيمة مؤشر
اتغيرت بعد ما اتستخدمت في حساب تعديل أسعار، الحساب بيتصحح
والتسوية بتتعمل في شهادة الدفع الجاية (GCC 49.2). كل تصحيح
بيتسجل بمرجعه وعملته مسماة واسم المؤشر وشهر الفاتورة
والمبلغ الأساسي Decimal ومعامل Bc مكتوب من PCC (أكبر من صفر
وأقصاه 1، مفيش افتراضي) والمؤشر الأساسي Io والمستخدم
والمصحح؛ والمصحح اللي يساوي المستخدم بيترفض مسمّيًا
GCC 49.2 لأنه مفيش تغيير فمفيش تصحيح. مبلغ التصحيح بيتحسب
Decimal بالظبط: المبلغ × Bc × (المصحح − المستخدم) ÷ Io
بمعامل GCC 49.1، واتجاهه بيتسمّى (للمقاول أو راجع منه).
التسوية مختارة صراحة: مستنية الشهادة الجاية، أو دخلت فيها
ولازم مرجعها وتاريخها (وبيترفضوا مع المستنية). الإجماليات
لكل عملة لوحدها، المستني والداخل منفصلين، والعملات
مابتتخلطش. التصحيح والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 49.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(If the value of the index is changed after it has been used in
a calculation, the calculation shall be corrected and an
adjustment made in the next payment certificate (GCC 49.2);
the correction is amount x Bc x (corrected - original) / Io in
exact Decimal, with settlement pending or included chosen
explicitly and totals per currency, never mixed.)
## تعليق قرض/ائتمان البنك — Suspension of Bank Loan or Credit

من صفحة العقد: **تعليق قرض/ائتمان البنك**. لو البنك علّق
القرض أو الائتمان الممنوح للمالك، اللي جزء من الدفعات
للمقاول بيتدفع منه: (أ) المالك ملزم يخطّر المقاول بالتعليق
خلال 7 أيام من استلامه إخطار تعليق البنك؛ (ب) لو المقاول
ما قبضش المستحق له خلال 28 يوم الدفع في GCC 45.1، يقدر
يصدر فورًا إخطار إنهاء بـ14 يوم (GCC 65.1). كل تعليق
بيتسجل بقرض ولا ائتمان مختار صراحة — مفيش افتراضي — ومرجع
إخطار البنك وتاريخ استلام المالك له، وميعاد الإخطار
(الاستلام + 7 أيام) بيتحسب مش بيتكتب. إخطار المالك
والمبالغ المستحقة (مبلغ Decimal بعملة مسماة وبداية مدة
الدفع وقبضها مختار صراحة) وإخطار الإنهاء بيتسجلوا لما
يحصلوا؛ وإخطار الإنهاء بيترفض مسمّيًا GCC 65.1(b) لو
المبالغ مش متسجلة أو اتقبضت أو تاريخه مش بعد ميعاد الـ28
يوم، وتاريخ سريانه (الإخطار + 14 يوم) بيتحسب. تأخير إخطار
المالك بيتحكم عليه عند تاريخ عرض مختار بس، والسحب
والتصحيح والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 65.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(If the Bank suspends the Loan or Credit to the Employer from
which part of the payments to the Contractor are being made,
the Employer must notify the Contractor within 7 days of
receiving the Bank's notice; if sums due are not received
within the 28 days for payment in GCC 45.1, the Contractor
may immediately issue a 14-day termination notice.)

## ملكية الموقع عند الإنهاء — Site property

من صفحة العقد: **ملكية الموقع عند الإنهاء**. كل الخامات
في الموقع والمعدات الرئيسية والمعدات والأعمال المؤقتة
والأعمال بتعتبر ملك صاحب العمل لو العقد اتنهى بسبب إخلال
المقاول (GCC 63.1). كل سجل بنوعه المختار صراحة من الخمسة
وكمية Decimal بوحدة مسمّاة ومكانه في الموقع، ونتيجة
الإنهاء مختارة صراحة: لسه مفيش إنهاء، أو إنهاء بسبب إخلال
المقاول، أو إنهاء لسبب تاني؛ مرجع الإنهاء مطلوب مع
الإنهاء وبيترفض من غيره. الإنهاء لسبب تاني مش بيخلي
الحاجة ملك صاحب العمل بالبند ده ومفيش ملكية تانية
بتتخترع، والتصحيح والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 63.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(All Materials on the Site, Plant, Equipment, Temporary
Works, and Works shall be deemed to be the property of the
Employer if the Contract is terminated because of the
Contractor's default (GCC 63.1); the outcome is chosen
explicitly and another termination is named as not deemed.)

## بدء التنفيذ والبرنامج المعتمد — Commencement & Program

من صفحة العقد: **بدء التنفيذ والبرنامج**. المقاول يقدر
يبدأ تنفيذ الأعمال في تاريخ البدء، وينفذها حسب البرنامج
اللي قدمه، محدّثًا باعتماد مدير المشروع، ويكملها في تاريخ
الإتمام المقصود (GCC 16.1). كل سجل بقطاعه وتاريخ البدء
وتاريخ الإتمام المقصود مكتوبين كما هما ومرجع البرنامج
وتاريخ تقديمه؛ حالة البرنامج مختارة صراحة: اتقدم ومستني
اعتماد مدير المشروع، أو معتمد، أو محدّث باعتماده — ومرجع
الاعتماد وتاريخه مطلوبين مع الاعتماد وبيترفضوا مع مجرد
التقديم، والاعتماد قبل التقديم بيترفض. بدء التنفيذ مختار
صراحة: بدأ بتاريخه، وماينفعش قبل تاريخ البدء، أو لسه
مابدأش من غير تاريخ؛ والبدء بعد تاريخ البدء بيتمسّى بعدد
الأيام من غير اختراع إخلال لأن البند ما حطش آخر يوم
للبدء. التصحيح والإلغاء والاسترجاع بسبب مكتوب والتاريخ
محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 16.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor may commence execution of the Works on the
Start Date and shall carry out the Works in accordance with
the Program submitted by the Contractor, as updated with the
approval of the Project Manager, and complete them by the
Intended Completion Date (GCC 16.1); program state and
commencement are chosen explicitly, and commencing after the
Start Date is named by its day count with no breach invented.)

## سجلات تشغيل العمال — Employment records of workers

من صفحة العقد: **سجلات تشغيل العمال**. المقاول بيحتفظ
بسجلات كاملة ودقيقة لتشغيل العمال في الموقع: الاسم والسن
والنوع وساعات الشغل وفئة المهارة (ماهر/نصف ماهر/غير ماهر)
والأجور المدفوعة لكل العمال وهل العامل عمالة محلية حسب
GCC 9.4.1، والسجلات بتتقدم لمدير المشروع شهريًا
(GCC 9.4.16). كل سجل لعامل واحد في شهر واحد؛ فئة المهارة
والعمالة المحلية مختارين صراحة ومفيش افتراضي، والنوع
بيتسجل زي ما اتكتب لأن البند ما حطش قائمة، ومفيش سن أدنى
بيتخترع هنا. سجل واقف تاني لنفس العامل في نفس الشهر
بيترفض باسم السجل الواقف عشان الساعات والأجور ما تتحسبش
مرتين، ونفس العامل في شهر تاني سجل جديد. تاريخ التقديم
لمدير المشروع اختياري: غيابه بيتمسّى «لسه ما اتقدمش» من
غير اختراع يوم استحقاق. الإجماليات بالشهر والعملة من غير
خلط عملات: عمال وساعات وأجور وأجور محلية وحصة الأجور
المحلية محسوبة، والحصة بتتمسّى غير معرّفة لو الأجور صفر.
التصحيح والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ،
والاسترجاع بيتراجع ضد تكرار الشهر والعامل.
المصدر: SPD Small Works سبتمبر 2025 GCC 9.4.16
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Employment records**. Complete and
accurate records of workers at the Site — name, age, gender,
hours worked, category of skill (skilled, semi-skilled,
unskilled), wages paid, and whether local labor under
GCC 9.4.1 — submitted to the Project Manager monthly,
GCC 9.4.16. Skill and local status are chosen explicitly,
gender is as recorded, a second standing record for the same
worker in the same month is refused by name so hours and
wages never double-count, and an absent submitted date is
named not yet submitted with no due day invented. Totals are
per month and currency, never mixed, with the local wage
share derived. Correction and cancel/restore with a written
reason, history preserved.)

## تدابير الأمن السيبراني — Cyber security measures

من صفحة العقد: **تدابير الأمن السيبراني**. حسب الشروط
الخاصة PCC، المقاول — بما فيه مقاولين الباطن والموردين
والمصنّعين بتوعه — ياخد كل التدابير الفنية والتنظيمية
اللازمة لحماية أنظمة تقنية المعلومات والبيانات المستخدمة
في العقد، ويبذل كل جهد معقول لتأسيس وصيانة وتنفيذ
والالتزام بضوابط وسياسات وإجراءات معقولة لتقنية المعلومات
وأمن المعلومات والأمن السيبراني وحماية البيانات، ومنها
الإشراف وضوابط الوصول والتشفير والحمايات التقنية والمادية
وخطط استمرارية الأعمال واسترداد الكوارث والأمن، المصممة
للحماية من الاختراق والتدمير والفقد والتوزيع والاستخدام
والوصول غير المصرح والتعطيل والاستيلاء والتعديل أو أي
مساس أو إساءة تانية (GCC 66.1). كل تدبير بيتسجل بطرفه
المختار صراحة — مقاول أو مقاول باطن أو مورد أو مصنّع —
ونوعه فني أو تنظيمي ومجال ضابطه من قائمة البند (المجال
غير المدرج لازم يتسمّى، واسم على مجال مدرج بيترفض)
ومرحلته وتاريخها والتهديد ومرجع الـPCC، ومفيش حاجة
بتتخمّن. الإجماليات بتحسب الواقفة حسب الطرف والنوع
والمجالات المدرجة المغطاة، والتصحيح والإلغاء والاسترجاع
بسبب مكتوب والتاريخ محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 66.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Pursuant to the PCC, the Contractor including its
Subcontractors/suppliers/manufacturers shall take all technical
and organizational measures necessary to protect the information
technology systems and data used in connection with the
Contract, and use all reasonable efforts to establish, maintain,
implement and comply with reasonable controls including
oversight, access controls, encryption, technological and
physical safeguards and business continuity/disaster recovery
and security plans (GCC 66.1).)

## الأفراد الرئيسيون والمعدات — Key personnel & equipment

من صفحة العقد: **الأفراد الرئيسيون والمعدات**. المقاول
بيشغّل الأفراد الرئيسيين وبيستخدم المعدات المذكورة في عطائه
لتنفيذ الأعمال، أو أفرادًا ومعدات تانية يعتمدها مدير
المشروع. ومدير المشروع ما يعتمدش بديلًا مقترحًا لأفراد
رئيسيين أو معدات إلا لو مؤهلاته أو خصائصه ذات الصلة مساوية
جوهريًا أو أفضل من اللي اتقترحت في العطاء (GCC 9.1). ومدير
المشروع يقدر يطلب إبعاد أي شخص شغال في الموقع أو الأعمال،
بما فيه الأفراد الرئيسيون، لو: (أ) كرر سوء سلوك أو إهمال،
(ب) أدّى واجباته بعدم كفاءة أو إهمال، (ج) ما التزمش بالعقد،
(د) كرر سلوكًا يضر بالسلامة أو الصحة أو حماية البيئة،
(هـ) ثبت بدليل معقول إنه ارتكب غشًا وفسادًا، (و) اتستقطب من
أفراد صاحب العمل، أو (ز) خالف كود سلوك أفراد المقاول؛
والمقاول بعدها يعيّن بسرعة بديلًا مناسبًا بمهارات وخبرة
مكافئة لو كان ده مناسبًا (GCC 9.2). كل قيد بيتسجل بمرجعه
ونوعه ومصدره المختارين صراحة (مذكور في العطاء أو آخر لاعتماد
مدير المشروع أو بديل مقترح بيحل محل مسمّى — مفيش افتراضي)
والاسم والدور وتاريخ الاقتراح، وبعدين قرار مدير المشروع
اعتمادًا أو رفضًا لما يحصل، والإبعاد بسببه المختار صراحة من
(أ)–(ز) والبديل المسمّى أو التصريح إن البديل مش مناسب.
اعتماد بديل مؤهلاته متسجلة أقل من اللي اتقترحت في العطاء
بيترفض باسمه ومفيش حاجة بتتغير، لأن الاعتماد مشروط بأنها
مساوية جوهريًا أو أفضل. إبعاد المعدات بيترفض باسمه لأن
GCC 9.2 عن الأشخاص، وإبعاد شخص لسه ما اتعتمدش بيترفض.
مرجع مكرر ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي، أو
قرار قبل الاقتراح أو تاني فوق متسجل، أو إبعاد قبل الاعتماد
أو تاني فوق متسجل، بيترفض باسمه ومفيش حاجة بتتسجل. سحب
القرار ممنوع ولسه إبعاد واقف عليه. اللي مستني قرار بيتحكم
عليه مستني بقاله قد إيه عند تاريخ عرض تختاره بس. تصحيح
الاسم والدور والسحب والإلغاء والاسترجاع بسبب مكتوب والتاريخ
محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 9.1–9.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Employ the Key Personnel and use the Equipment identified
in the Bid to carry out the Works, or other personnel and
Equipment approved by the Project Manager; a proposed
replacement is approved only if its relevant qualifications
or characteristics are substantially equal to or better than
those proposed in the Bid (GCC 9.1). The Project Manager may
require removal of any person employed on the Site or Works,
including Key Personnel, on grounds (a)–(g) of GCC 9.2, and
the Contractor then promptly appoints a suitable replacement
with equivalent skills and experience if appropriate.)
## إفصاح العمولات — Commission disclosure

من صفحة العقد: **إفصاح العمولات**. صاحب العمل بيطلب من
المقاول يفصح عن أي عمولات أو أتعاب اتدفعت أو لسه هتتدفع
لوكلاء أو أي طرف تاني بخصوص عملية العطاء أو تنفيذ العقد،
والإفصاح لازم يشمل على الأقل اسم وعنوان الوكيل أو الطرف
التاني، والمبلغ والعملة، وغرض العمولة أو الإكرامية أو
الأتعاب (GCC 25.2؛ و25.1 الالتزام بإرشادات البنك لمكافحة
الفساد وإطار العقوبات). كل إفصاح بيتسجل بمرجعه ونوعه
(عمولة أو إكرامية أو أتعاب) ومرحلته (عملية العطاء أو تنفيذ
العقد) وحالة دفعه (اتدفعت أو لسه هتتدفع) مختارين صراحة من
غير افتراضي، واسم الوكيل وعنوانه والمبلغ بعملته المسماة
والغرض وتاريخ الإفصاح؛ اللي اتدفع بتاريخ دفعه، واللي لسه
هيتدفع دفعه بيتسجل لما يحصل. المجاميع بالعملة وحالة الدفع
لوحدها، والعملات مش بتتخلط ولا بتتحول. مرجع مكرر ولو
اختلفت حالة الحروف أو مسافة أو حرف مخفي، أو مبلغ فاضي أو
سالب، أو دفع من غير تاريخ أو تاريخ دفع للي لسه هيتدفع،
بيترفض باسمه ومفيش حاجة بتتسجل. تصحيح الوكيل والعنوان
والغرض والمبلغ وسحب الدفع والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 25.1–25.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Disclose any commissions or fees paid or to be paid to
agents or any other party with respect to the bidding
process or execution of the Contract, including at least
the name and address of the agent or other party, the
amount and currency, and the purpose of the commission,
gratuity or fee.)

## حماية البيئة — Environment protection

من صفحة العقد: **حماية البيئة**. المقاول بياخد كل
الإجراءات اللازمة لحماية البيئة في الموقع وبرّه، ويحدّ من
الضرر والإزعاج للناس والممتلكات من التلوث والضوضاء ونتائج
شغله؛ والانبعاثات والتصريف السطحي والصرف السائل وأي
ملوثات تانية ماينفعش تتجاوز قيم المواصفات ولا قيم
القوانين المطبقة. ولو حصل ضرر للبيئة أو الممتلكات أو
إزعاج للناس في الموقع أو برّه، المقاول بيتفق مع مدير
المشروع على الإجراءات المناسبة والمدة لعلاج البيئة
المتضررة لرجوعها لحالتها الأولى على قد ما ينفع، وينفّذ
العلاج على حسابه لرضا مدير المشروع (GCC 18.3). كل واقعة
بتتسجل بمرجعها ونوعها (انبعاث أو تصريف سطحي أو صرف سائل
أو ملوث آخر أو ضرر/إزعاج) ومكانها (في الموقع أو برّه)
مختارين صراحة من غير افتراضي، وتاريخ ملاحظتها ووصفها.
القياس بيتسجل كامل (القيمة المقاسة وقيمة الحد والوحدة
وأساس الحد: المواصفات أو القانون المطبق) أو فاضي كله
بمعنى مش متقاسة ومفيش حكم بيتخترع؛ والقياس الناقص
بيترفض باسمه. التجاوز هو المقاس أكبر من الحد، والمساواة
داخل الحد. اتفاق العلاج مع مدير المشروع وإتمامه لرضاه
وقائع متسجلة بتواريخها، والتأخير بيتحكم عليه عند تاريخ
عرض مختار بس. سحب الاتفاق أو الإتمام والتصحيح والإلغاء
والاسترجاع بسبب مكتوب والتاريخ محفوظ، ومرجع مكرر ولو
اختلفت حالة الحروف أو مسافة أو حرف مخفي بيترفض باسمه
ومفيش حاجة بتتسجل.
المصدر: SPD Small Works سبتمبر 2025 GCC 18.3
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Protect the environment on and off Site and limit damage
and nuisance from pollution, noise and other results of
operations; emissions, surface discharges, effluent and
other pollutants shall exceed neither Specification nor
applicable-law values; damage/nuisance remedies are agreed
with the Project Manager as to actions and time scale and
implemented at the Contractor's cost to the Project
Manager's satisfaction.)

## الصحة والسلامة — Health and safety

من صفحة العقد: **الصحة والسلامة**. المقاول مسؤول عن
سلامة كل الأنشطة في الموقع (GCC 18.1)، وعليه واجبات
GCC 18.2 (أ)–(ل): الالتزام بلوائح وقوانين الصحة والسلامة
وبنود العقد، والعناية بمن لهم حق التواجد في الموقع أو
أماكن تنفيذ الأعمال، وإخلاء الموقع والأعمال من العوائق
غير الضرورية، وتوفير الأسوار والإضاءة والدخول الآمن
والحراسة والمراقبة لحد شهادة إتمام العقد، وتوفير أعمال
مؤقتة لحماية الجمهور وأصحاب ومستأجري الأراضي المجاورة،
وتدريب العاملين على الصحة والسلامة وحفظ سجلات التدريب،
وإشراك العاملين في فهم وتنفيذ متطلبات الصحة والسلامة
وتوفير معدات الوقاية الشخصية من غير تكلفة عليهم، ووضع
إجراءات للإبلاغ عن أوضاع العمل غير الآمنة أو غير الصحية
والانسحاب من وضع فيه مبرر معقول لاعتباره خطرًا جسيمًا
وشيكًا على الحياة أو الصحة، وعدم إلزام من انسحب بالعودة
قبل إجراء علاجي ضروري لتصحيح الوضع وعدم الانتقام منه أو
معاقبته على الإبلاغ أو الانسحاب، والتعاون لما عمال صاحب
العمل أو مقاولين آخرين أو سلطات عامة أو شركات مرافق
يشتغلوا في الموقع أو جنبه، ونظام مراجعة منتظمة (كل ستة
شهور على الأقل) لأداء الصحة والسلامة وبيئة العمل. وبشرط
GCC 16.2 المقاول بيقدم لمدير المشروع للاعتماد دليل صحة
وسلامة معمول مخصوص للأعمال والموقع وأماكن التنفيذ.
كل واقعة بتتسجل بمرجعها ونوعها مختار صراحة من غير
افتراضي (دليل، أو واجب بحرفه (أ)–(ل)، أو بلاغ وضع غير
آمن مع اختيار صريح هل الشخص انسحب ولا لأ) ومكانها
وتاريخ تسجيلها أو تقديمها ووصفها والمسؤول عنها، وميعاد
استحقاق اختياري (الفاضي يعني مفيش ميعاد ومفيش حكم تأخير
بيتخترع). اعتماد الدليل من مدير المشروع واقعة بتاريخ
ومرجع ومش قبل التقديم، وإتمام الواجب أو الإجراء العلاجي
واقعة بتاريخ وبواسطة مين، والعودة للعمل ما بتتسجلش قبل
الإجراء العلاجي ولا قبل تاريخه (GCC 18.2(ي))، ومراجعة
(ل) المكتملة بيتمسّى ميعاد مراجعتها اللي بعدها بعد ستة
شهور. التأخير بيتحكم عليه عند تاريخ عرض مختار بس. سحب
الاعتماد أو الإتمام أو العودة والتصحيح والإلغاء
والاسترجاع بسبب مكتوب والتاريخ محفوظ، ومرجع مكرر ولو
اختلفت حالة الحروف أو مسافة أو حرف مخفي بيترفض باسمه
ومفيش حاجة بتتسجل.
المصدر: SPD Small Works سبتمبر 2025 GCC 18.1-18.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor is responsible for the safety of all
activities on the Site (GCC 18.1) and shall carry out the
GCC 18.2 (a)-(l) duties: comply with health and safety
regulations, laws and Contract obligations; care for
persons entitled to be on the Site; keep the Site clear of
unnecessary obstruction; provide fencing, lighting, safe
access, guarding and watching until the Contract Completion
Certificate; provide Temporary Works for the public and
adjacent owners; train personnel and maintain training
records; engage personnel and provide PPE without expense
to them; put in place processes to report unsafe situations
and remove themselves from imminent serious danger; not
require return before necessary remedial action and not
retaliate; collaborate where others work on or near the
Site; and review health and safety performance not less
than six-monthly. Subject to GCC 16.2 a health and safety
manual is submitted to the Project Manager for approval.)

## قرارات وتفويض ومراسلات مدير المشروع — PM decisions, delegation & communications

من صفحة العقد «قرارات وتفويض ومراسلات مدير المشروع»: كل قيد
بمرجعه ونوعه المختار صراحة (قرار مدير المشروع، تفويض، إلغاء
تفويض، أو إخطار) ومين والموضوع وكونه مكتوب ولا لأ وتاريخ
الإرسال — مفيش اختيار متعلّم من الأول. مدير المشروع بيقرر في
الأمور التعاقدية نيابة عن صاحب العمل إلا لو منصوص على غير كده
صراحة (GCC 4.1)، ويقدر يفوّض واجباته لناس تانية ما عدا المحكّم
بعد إخطار المقاول ويلغي التفويض بعد إخطار المقاول، ما لم تنص
PCC على غير كده (GCC 5.1)، والمراسلات ما بتكونش نافذة إلا لو
مكتوبة والإخطار ما بيكونش نافذ إلا لما يتسلم (GCC 6.1). فالقيد
المكتوب نافذ من تاريخ تسليمه مش إرساله، واللي مش مكتوب بيتسجل
ومش نافذ أبدًا وتسجيل تسليم له بيترفض بالاسم. التفويض بيسمّي
موقف PCC وكون المفوَّض هو المحكّم، والاتنين اختيار صريح:
التفويض للمحكّم أو اللي PCC بتمنعه بيترفض بالاسم. قرار
المفوَّض لازم يسمّي تفويض كان نافذ يوم إرسال القرار ولسه ما
اتلغاش بإلغاء متسلم، وغير كده بيترفض بالاسم ومفيش حاجة
بتتسجل. الإلغاء بيسمّي التفويض اللي بيلغيه وما بيبقاش نافذ إلا
لما يتسلم، وسحب تسليمه بيرجّع التفويض. سحب تسليم تفويض واقف
عليه قرار مفوَّض بيترفض بالاسم. مرجع مكرر بصيغة
حالة/مسافات/غير مرئي، أو تسليم قبل الإرسال، أو تسليم تاني،
بيترفض بالاسم. التصحيح والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض كل الإجراءات دي بالاسم.
المصدر: SPD Small Works سبتمبر 2025 GCC 4.1, 5.1, 6.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

PM decisions, delegation & communications register: each entry
with its reference, the kind chosen explicitly (PM decision,
delegation, revocation, or notice), who, the subject, whether
it is in writing, and the sent date — nothing preselected. The
PM decides contractual matters representing the Employer except
where otherwise specifically stated (GCC 4.1); may delegate to
other people, except to the Adjudicator, after notifying the
Contractor, and may revoke after notifying the Contractor,
unless the PCC specifies otherwise (GCC 5.1); communications
are effective only when in writing and a notice only when
delivered (GCC 6.1). A written entry is therefore effective
from its delivered date, never its sent date; an entry that is
not in writing is recorded but never effective. A delegate's
decision must name a delegation effective on its sent date and
not yet revoked by a delivered revocation. Withdrawal,
correction, cancel and restore keep history with a written
reason. Source: SPD Small Works Sep 2025 GCC 4.1, 5.1, 6.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

## تكلفة الإصلاح — Cost of repairs

من صفحة العقد «تكلفة الإصلاح»: أي فقد أو تلف في الأعمال أو في
خامات هتدخل في الأعمال، من تاريخ البدء لحد نهاية فترات تصحيح
العيوب، المقاول بيصلّحه على حسابه لو ناتج عن فعله أو تقصيره
(GCC 56.1). كل تلف بيتسجل بمرجعه، والتلف في الأعمال ولا خامات
مختار صراحة، ووصفه وتاريخ حدوثه، وسببه مختار صراحة (فعل أو
تقصير المقاول، أو سبب تاني مكتوب بالحرف) وعملة تكلفة الإصلاح —
مفيش اختيار متعلّم من الأول. لما يتصلّح بيتسجل تاريخ الإصلاح
واللي اتعمل وتكلفته مكتوبة صراحة (اكتب 0 لو مفيش تكلفة).
التكلفة بتتجمع حسب السبب والعملة لوحدها: سبب تاني مش بيتحسب
على المقاول، والعملات مش بتتخلط ولا بتتحول، واللي لسه ما
اتصلّحش بيظهر unremedied. مرجع مكرر بصيغة حالة/مسافات/غير
مرئي، أو سبب تاني من غير كتابته، أو تكلفة فاضية أو سالبة، أو
إصلاح قبل الحدوث أو إصلاح تاني فوق المسجل، بيترفض باسمه
ومفيش حاجة بتتسجل. سحب الإصلاح والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض كل الإجراءات دي بالاسم.
المصدر: SPD Small Works سبتمبر 2025 GCC 56.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

Cost of repairs register: loss or damage to the Works or
Materials to be incorporated in the Works, between the Start
Date and the end of the Defects Correction periods, is
remedied by the Contractor at the Contractor's cost if it
arises from the Contractor's acts or omissions (GCC 56.1).
Each entry records its reference, subject (Works or
Materials) and cause (Contractor's acts/omissions or another
cause named in writing) chosen explicitly, description,
occurrence date and repair-cost currency; the remedy date,
what was done and its explicitly written cost (write 0 if
none) are recorded when it happens. Remedied cost is totalled
by cause and currency separately — another cause is never
counted as the Contractor's cost and currencies are never
mixed or converted — and an entry with no remedy yet is named
unremedied. Withdrawal, cancel and restore keep history with
a written reason. Source: SPD Small Works Sep 2025 GCC 56.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

## أمن الموقع — Security of the site

من صفحة العقد «أمن الموقع»: كل سجل بمرجعه ونوعه المختار
صراحة (خطة إدارة أمن، أو إخطار أشخاص مصرّح لهم، أو فرد أمن،
أو حادث شخص غير مصرّح، أو حادث استخدام قوة) وموضوعه وتاريخه
ووصفه — مفيش اختيار متعلّم من الأول. المقاول مسؤول عن أمن
الموقع ومنع غير المصرّح لهم من دخوله؛ والمصرّح لهم هم أفراد
المقاول وصاحب العمل ومن يحددهم إخطار من صاحب العمل أو مدير
المشروع. خطة إدارة الأمن بتتقدم لعدم ممانعة مدير المشروع،
وقراره (عدم ممانعة أو اعتراض، اختيار صريح) بيتسجل بتاريخه
على الخطة بس. فرد الأمن بيتسجل له فحص الخلفية والتدريب
بتاريخ كل واحد، والناقصه أي واحد بيتمسّى في الصفحة.
استخدام القوة غرضه بيختار صراحة (وقائي أو دفاعي أو غير
كده)، وغير الوقائي/الدفاعي بيتمسّى، لأن القوة ممنوعة إلا
لغرض وقائي أو دفاعي وبما يتناسب مع التهديد. مرجع مكرر
بصيغة حالة/مسافات/غير مرئي، أو قرار أو فحص أو تدريب على
سجل مش من نوعه أو قبل تاريخ السجل أو فوق مسجل، بيترفض
باسمه ومفيش حاجة بتتسجل. سحب القرار أو الفحص أو التدريب
وتصحيح الوصف والإلغاء والاسترجاع بسبب مكتوب والتاريخ
محفوظ، والعقد المؤرشف بيرفض كل الإجراءات دي بالاسم.
المصدر: SPD Small Works سبتمبر 2025 GCC 29.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

Security of the site register: each record with its reference,
the kind chosen explicitly (security management plan,
authorized-personnel notice, security personnel,
unauthorized-person incident, or use-of-force incident), its
subject, date and description — nothing preselected. The
Contractor is responsible for the security of the Site and
keeping unauthorized persons off it; authorized persons are
the Contractor's and Employer's Personnel and anyone
identified as authorized by an Employer/PM notice. The
security management plan is submitted for the PM's
No-objection and the decision is recorded on the plan only.
Each security person carries background-check and training
dates, and whoever is missing either is named. Use of force
records its purpose explicitly (preventive, defensive, or
other), and force that was not preventive/defensive is named,
because force is permitted only for preventive and defensive
purposes in proportion to the threat. Withdrawal, correction,
cancel and restore keep history with a written reason.
Source: SPD Small Works Sep 2025 GCC 29.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
## مشاركة أصحاب المصلحة — Stakeholder engagement

المقاول بيقدم المعلومات المتعلقة بالعقد اللي المالك و/أو مدير
المشروع يطلبوها بشكل معقول عشان يعملوا مشاركات مع أصحاب
المصلحة — الأفراد أو المجموعات المتأثرة أو المحتمل تتأثر
بالعقد واللي ممكن يكون لهم مصلحة فيه — ويقدر يشارك بنفسه
مباشرة في المشاركات دي زي ما يطلبوا بشكل معقول (GCC 26.1).
كل طلب بيتسجل في `/contracts/{id}/stakeholders` بمرجعه ونوعه
(معلومات مطلوب تقديمها أو مشاركة مباشرة) ومين طلبه ومجموعة
أصحاب المصلحة، وكلها مختارة صراحة من غير افتراضي، وتاريخ
الطلب وتاريخ الاستحقاق زي ما هم مكتوبين في الطلب؛ البرنامج
مش بيخترع ميعاد. الإتمام بيتسجل لما يحصل، والإتمام بعد
الاستحقاق بيتمسى بأيام تأخيره ومش بيترفض، واللي مستني
ومتأخر بيتحكم عليه عند تاريخ عرض مختار بس. مرجع مكرر ولو
اختلفت حالة الحروف أو مسافة أو حرف مخفي، أو استحقاق قبل
الطلب، أو إتمام قبل الطلب أو فوق إتمام مسجل، بيترفض باسمه
ومفيش حاجة بتتسجل. تصحيح الطرف والوصف وسحب الإتمام والإلغاء
والاسترجاع بسبب مكتوب والتاريخ محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 26.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Provide relevant contract-related information as the
Employer and/or Project Manager may reasonably request to
conduct stakeholder engagements -- stakeholders being those
affected or likely to be affected and those who may have an
interest -- and participate directly as reasonably
requested. Kind, requester and stakeholder group are chosen
explicitly, the due date is as stated in the request, late
fulfilment is named by its days, and awaiting/overdue is
judged only at a chosen as-of date.)
## بيانات الموقع — Site data

المقاول بيُعتبر إنه فحص أي بيانات موقع مذكورة في PCC، مضاف
ليها أي معلومات متاحة للمقاول (GCC 14.1)، وPCC هي اللي
بتعدد بيانات الموقع. كل بيان بيتسجل في
`/contracts/{id}/site-data` بمرجعه ومصدره المختار صراحة
(مذكور في PCC، أو معلومة متاحة للمقاول، أو مصدر تاني لازم
يتسمّى باسمه) وعنوانه وتاريخ استلامه أو إتاحته ووصفه، من
غير أي اختيار افتراضي. الفحص بيتسجل لما يحصل بتاريخه ومين
فحصه، ومش قبل تاريخ الاستلام ولا فوق فحص مسجل؛ وبيان PCC
اللي لسه ما اتفحصش بيتمسى في الصفحة والإجماليات لأن
المقاول محسوب إنه فحصه، وأيام انتظار الفحص بتتحسب عند
تاريخ عرض مختار بس. مرجع مكرر ولو اختلفت حالة الحروف أو
مسافة أو حرف مخفي بيترفض باسمه ومفيش حاجة بتتسجل. سحب
الفحص وتصحيح العنوان والوصف والإلغاء والاسترجاع بسبب
مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض كل الإجراءات
دي بالاسم.
المصدر: SPD Small Works سبتمبر 2025 GCC 14.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor shall be deemed to have examined any Site
Data referred to in the PCC, supplemented by any
information available to the Contractor. Each item records
its source chosen explicitly -- PCC-listed, contractor
available, or another source that must be named -- title,
received date and description; examination is recorded
with its date and examiner, never before receipt or twice;
a PCC-listed item still unexamined is named, and awaiting
days are counted only at a chosen as-of date.)

## اعتماد مقاولي الباطن والتنازل — Subcontracting & assignment approval

من صفحة العقد «اعتماد مقاولي الباطن والتنازل»: المقاول يقدر
يسلّم شغل لمقاول باطن باعتماد مدير المشروع، وما يقدرش
يتنازل عن العقد إلا باعتماد صاحب العمل كتابة؛ ومقاولة
الباطن ما بتغيّرش التزامات المقاول، ومقاولو الباطن لازم
ينفّذوا طبقًا للعقد بما فيه المتطلبات البيئية والاجتماعية
وGCC 28.1 (GCC 7.1). تقديم إضافة أي مقاول باطن مش مذكور في
العقد لاعتماد مدير المشروع لازم يشمل إقراره عن الأداء في
الاستغلال والانتهاك الجنسي والتحرش الجنسي SEA/SH طبقًا
للملحق C (GCC 7.2). كل تقديم بيتسجل بمرجعه، ونوعه مختار
صراحة (مقاولة باطن ولا تنازل)، واسم الطرف ونطاق الشغل،
وهل هو مذكور في العقد مختار صراحة، وتاريخ التقديم — مفيش
اختيار متعلّم من الأول. الإقرار بيتسجل بتاريخه ومرجعه،
وقرار المعتمد (مدير المشروع لمقاولة الباطن وصاحب العمل
للتنازل) اعتماد ولا رفض مختار صراحة بتاريخه ومرجعه
الكتابي. اعتماد مقاول باطن مش مذكور من غير إقرار مسجل
بيترفض باسمه (GCC 7.2) ومفيش حاجة بتتغير، ورفضه بيتسجل
كحقيقة من غير إقرار. مرجع مكرر بصيغة حالة/مسافات/غير
مرئي، أو إقرار على تنازل، أو إقرار أو قرار قبل التقديم أو
فوق مسجل، أو سحب إقرار تحت اعتماد واقف، بيترفض باسمه.
المستني قرار بيظهر بعدد أيام الانتظار عند تاريخ as-of
مختار بس، ومن غيره مفيش حكم. سحب الإقرار أو القرار
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد
المؤرشف بيرفض كل الإجراءات دي بالاسم.
المصدر: SPD Small Works سبتمبر 2025 GCC 7.1–7.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

Subcontracting and assignment approval register: the
Contractor may subcontract with the approval of the Project
Manager but may not assign the Contract without the approval
of the Employer in writing; subcontracting does not alter
the Contractor's obligations, and Subcontractors must
execute in accordance with the Contract including the ES
requirements and GCC 28.1 (GCC 7.1). Submission for PM
approval of adding any Subcontractor not named in the
Contract shall also include the Subcontractor's SEA/SH
Performance Declaration (Appendix C) (GCC 7.2). Each
submission records its reference, kind (subcontract or
assignment) and named-in-Contract chosen explicitly, party
name, work scope and submission date; the declaration and
the approver's written decision (Project Manager for a
subcontract, Employer for an assignment) are recorded when
they happen. Approving a not-named Subcontractor with no
declaration recorded is refused by name and nothing
changes; rejecting one is recorded without a declaration.
Waiting days are shown only at a chosen as-of date.
Withdrawal, cancel and restore keep history with a written
reason. Source: SPD Small Works Sep 2025 GCC 7.1–7.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

## كود سلوك العاملين — Code of conduct

المقاول عنده كود سلوك لعاملينه، وبياخد كل الإجراءات اللازمة
عشان كل واحد يعرفه بما فيه السلوكيات الممنوعة ويفهم عواقبها،
وبيديله تعليمات ومستندات يقدر يفهمها وبيسعى ياخد توقيعه بإنه
استلمها، وبيعرض الكود بشكل مرئي في أماكن متعددة في الموقع وأي
مكان الشغل بيتنفذ فيه وكمان بره الموقع في أماكن المجتمع المحلي
والمتأثرين بالمشروع يقدروا يوصلوا لها، وبلغات عاملين المقاول
وعاملين المالك والمجتمع المحلي يفهموها؛ وخطط الإدارة والتنفيذ
فيها عمليات للتحقق من الالتزام (GCC 28.1). كل واقعة بتتسجل في
`/contracts/{id}/code-of-conduct` بمرجعها ونوعها (توعية عاملين
أو عرض مرئي أو تحقق من الالتزام) المختار صراحة من غير افتراضي،
والموضوع واللغة والتاريخ. التوقيع بإقرار الاستلام على سجل
التوعية بس، ومش قبل تاريخ التعليمات ولا فوق توقيع مسجل؛ واللي
لسه ما اتوقّعش بيتمسى مستني توقيع وعمره بيتحكم عليه عند تاريخ
عرض مختار بس. مرجع مكرر ولو اختلفت حالة الحروف أو مسافة أو حرف
مخفي بيترفض باسمه ومفيش حاجة بتتسجل. سحب التوقيع وتصحيح
الموضوع والوصف والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ.
المصدر: SPD Small Works سبتمبر 2025 GCC 28.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Have a Code of Conduct for the Contractor's Personnel,
make each person aware of it including prohibited behaviors
and consequences, provide understandable instructions and
documentation and seek the person's signature acknowledging
receipt, display it visibly in multiple locations on Site,
where Works are carried out, and outside Site where the
local community and project affected people can reach it,
in comprehensible languages, and verify compliance through
the Management Strategy and Implementation Plans. Kind is
chosen explicitly, the signature belongs only to an
awareness entry, and an awaited signature's age is judged
only at a chosen as-of date.)

## اللافتات — Signage

المقاول مايعلّقش، ولازم يضمن إن مقاولي الباطن والموردين
والمصنّعين وعاملينه مايعلّقوش، أي لافتات في الموقع أو في أي
مكان تاني الشغل بيتنفذ فيه، إلا اللافتات المطلوبة بالعقد
(بما فيها قوانين البلد) أو اللي المالك اعتمدها؛ واللافتات
تشمل الأعلام واللوحات والمواد الإعلانية وأي حاجة تانية
مشابهة بتتعلّق لوحدها في الموقع (GCC 15.3). كل لافتة بتتسجل
في `/contracts/{id}/signage` بمرجعها ومين علّقها ونوعها ومكانها
وأساسها (مطلوبة بالعقد أو بقوانين البلد أو معتمدة من المالك
أو من غير أساس) كلها مختارة صراحة من غير افتراضي، ومرجع
الأساس مطلوب لما أساس يتقال ومرفوض مع «من غير أساس». اللافتة
اللي واقفة من غير أساس بتتمسى ممنوعة وعمرها بيتحكم عليه عند
تاريخ عرض مختار بس؛ اعتماد المالك اللي ييجي بعدين والإزالة
بيتسجلوا بتواريخهم، وسحب الاعتماد أو الإزالة وتصحيح المكان
والوصف والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ. مرجع
مكرر ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي بيترفض
باسمه ومفيش حاجة بتتسجل.
المصدر: SPD Small Works سبتمبر 2025 GCC 15.3
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Do not post, and ensure Subcontractors, suppliers,
manufacturers and Contractor's Personnel do not post, any
signage on the Site or any other place where the Works will
be carried out, except signage required under the Contract,
including by the Laws of the Country, or approved by the
Employer; signage includes flags, billboards, advertising
materials and any other similar item separately posted.
Poster, kind, location and basis are chosen explicitly, a
claimed basis names its source, a sign standing with no
basis is named prohibited with its age judged only at a
chosen as-of date, and later approval or removal is
recorded as a fact.)

**إنهاء العقد** — المالك أو المقاول يقدر ينهي العقد لو
الطرف التاني عمل إخلال جوهري (GCC 61.1)، والإخلالات
الجوهرية مذكورة في GCC 61.2 (أ)–(ح)، ومنها الغش والفساد
(ح) اللي المالك يقدر بعد إخطار كتابي 14 يوم ينهي ويطرد
المقاول. والمالك يقدر ينهي للملاءمة (GCC 61.3)؛ إنهاء
المقاول للملاءمة بيترفض مسمّيًا. لو العقد انتهى، المقاول
يوقف الشغل فورًا ويأمّن الموقع ويسيبه بأسرع ما يمكن
(GCC 61.4). إخطار إخلال لسبب غير المذكورين بيروح لمدير
المشروع وهو يقرر إنه جوهري ولا لأ (GCC 61.5)، والإنهاء
عليه ما يقفش إلا بعد قرار إنه جوهري. كل إخطار بيتسجل في
`/contracts/{id}/terminations` بمرجعه ومين باعته وأساسه
(مذكور بحرفه أو آخر أو ملاءمة) كلها مختارة صراحة من غير
افتراضي وتاريخ الإخطار؛ وقرار مدير المشروع والإنهاء
وواجبات GCC 61.4 بيتسجلوا بتواريخهم، والسحب والتصحيح
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ. مرجع مكرر
ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي بيترفض باسمه
ومفيش حاجة بتتسجل.
المصدر: SPD Small Works سبتمبر 2025 GCC 61.1–61.5
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Either party may terminate for the other's fundamental
breach, GCC 61.1–61.2, including fraud and corruption
under (h) after fourteen days written notice; the Employer
may terminate for convenience, GCC 61.3; on termination
the Contractor stops work immediately, makes the Site safe
and secure and leaves as soon as reasonably possible,
GCC 61.4; other breaches go to the PM to decide whether
fundamental, GCC 61.5. Party and ground are chosen
explicitly, and the PM decision, termination and duties
are recorded as facts.)
## مستندات العقد — Contract documents

المستندات اللي بتكوّن العقد بتتفسّر بترتيب الأولوية ده:
(a) الاتفاقية، (b) خطاب القبول، (c) عطاء المقاول،
(d) الشروط الخاصة، (e) الشروط العامة وملاحقها،
(f) المواصفات، (g) الرسومات، (h) المقايسة (جدول الأنشطة
في عقود المبلغ المقطوع)، (i) أي مستند تاني مذكور في
الشروط الخاصة إنه جزء من العقد (GCC 2.3). كل مستند بيتسجل
في `/contracts/{id}/contract-documents` بمرجعه ونوعه المختار
صراحة من القائمة دي من غير افتراضي وعنوانه وتاريخه ووصفه،
وأولويته بتتشتق من نوعه ومابتتكتبش. المستند التاني (i) لازم
يتسمّى مكان ذكره في الشروط الخاصة، ومرجع الذكر على أي نوع
تاني بيترفض. الأنواع اللي لسه مالهاش مستند واقف بتتمسى
ناقصة في الصفحة، وفحص التعارض بين مستندين واقفين بيسمّي
اللي يغلب بأولويته؛ ونفس النوع بيتمسى نفس الرتبة لأن البند
مش حاطط ترتيب جوه النوع الواحد. تصحيح العنوان والوصف
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ. مرجع مكرر
ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي بيترفض باسمه
ومفيش حاجة بتتسجل.
المصدر: SPD Small Works سبتمبر 2025 GCC 2.3
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The documents forming the Contract are interpreted in the
order of priority (a) Agreement, (b) Letter of Acceptance,
(c) Contractor's Bid, (d) Particular Conditions of Contract,
(e) General Conditions of Contract including Appendices,
(f) Specification, (g) Drawings, (h) Bill of Quantities
(Activity Schedule in lump-sum contracts), (i) any other
document listed in the PCC as forming part of the Contract.
Kind is chosen explicitly, priority is derived from the
kind, an "other" document names its PCC listing, missing
kinds are named, and a conflict check names the document
that prevails -- same kind is same rank, with no order
invented within a kind.)

## الدفع عند الإنهاء — Payment upon termination

لو العقد اتنهى لإخلال جوهري من المقاول، مدير المشروع بيصدر
شهادة بقيمة الشغل المنفذ والخامات المطلوبة ناقص الدفعات
المقدمة المستلمة لحد تاريخ الشهادة وناقص النسبة المحددة في
الشروط الخاصة من قيمة الشغل غير المكتمل؛ وتعويضات تأخير
إضافية مابتتطبقش، ولو المستحق لصاحب العمل زاد عن المستحق
للمقاول الفرق دين على المقاول لصاحب العمل (GCC 62.1). ولو
الإنهاء لملاءمة صاحب العمل أو لإخلال جوهري منه، الشهادة
بتشمل الشغل والخامات وتكلفة إزالة المعدات المعقولة وإعادة
العاملين المشتغلين في الأعمال فقط وحماية وتأمين الأعمال،
ناقص الدفعات المقدمة (GCC 62.2)، والبند مش مسمّي الفرق
السالب دين فمفيش دين بيخترع. كل شهادة بتتسجل في
`/contracts/{id}/termination-payments` بأساسها المختار صراحة
من غير افتراضي وفلوسها Decimal بعملة مسماة، ونسبة الشروط
الخاصة بتتكتب من الشروط الخاصة نفسها. خانات البند التاني
بتترفض على الأساس الغلط، والشهادة قبل تاريخ الإنهاء
بتترفض، وتصحيح الوصف والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ، والإجماليات لكل عملة لوحدها من غير خلط.
المصدر: SPD Small Works سبتمبر 2025 GCC 62.1–62.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Contractor fundamental breach: work done and Materials
ordered less advance payments received and less the PCC
percentage of the work not completed; additional Liquidated
Damages do not apply; any excess due to the Employer is a
debt payable to the Employer, GCC 62.1. Employer convenience
or fundamental breach: work, Materials, removal of
Equipment, repatriation of personnel employed solely on the
Works, and protecting and securing the Works, less advance
payments, GCC 62.2, with no debt invented for a negative
result.)
## لغة العقد والقانون وحظر الاستيراد — Language, governing law & import prohibitions

لغة العقد والقانون اللي بيحكمه مكتوبين في الشروط الخاصة
(GCC 3.1). بيتسجلوا في `/contracts/{id}/language-law` زي ما
هم مكتوبين بالظبط: اللغة والقانون الحاكم ومكانهم في
الشروط الخاصة، ومفيش لغة أو قانون بيتلّف أو بيتملى من
البرنامج. سجل واقف واحد بس للغة والقانون؛ التاني بيترفض
مسمّيًا الواقف (الغِ الواقف الأول لو الشروط الخاصة
اتعدلت)، ولو مفيش سجل واقف الصفحة بتسمّي الناقص. وطول
تنفيذ العقد المقاول ملتزم بحظر استيراد البضائع والخدمات
في بلد صاحب العمل لما (a) القانون أو اللوائح الرسمية في
بلد المقترض تحظر العلاقات التجارية مع بلد، أو (b)
تنفيذًا لقرار مجلس الأمن تحت الفصل السابع يتحظر استيراد
بضائع من بلد أو أي دفعات لأي بلد أو شخص أو جهة فيها
(GCC 3.2). كل فحص استيراد بيتسجل ببلد المنشأ والموضوع
(بضائع/خدمات/دفعة) والأساس (a) أو (b) المختار صراحة
ومصدر الحظر المسمّى والنتيجة المختارة صراحة وتاريخ
الفحص؛ المحظور بيتمسى ممنوع الاستيراد/الدفع تحت أساسه،
والمش محظور بيتمسى بس إن الفحص ده مالقاش حظر في المصدر
المسمّى — البرنامج بيسجّل الفحص ومش بيقرر القانون. خانات
اللغة والقانون على فحص استيراد وخانات الفحص على سجل
اللغة والقانون بتترفض. تصحيح الوصف والإلغاء والاسترجاع
بسبب مكتوب والتاريخ محفوظ، والاسترجاع بيتعاد فحصه ضد
سجل لغة وقانون واقف. مرجع مكرر ولو اختلفت حالة الحروف
أو مسافة أو حرف مخفي بيترفض باسمه ومفيش حاجة بتتسجل.
المصدر: SPD Small Works سبتمبر 2025 GCC 3.1–3.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The language of the Contract and the law governing it are
stated in the PCC (GCC 3.1) and recorded exactly as stated,
one standing entry only, with the PCC reference named; no
language or law is invented or preselected. Throughout
execution the Contractor complies with the import of goods
and services prohibitions in the Employer's country when
(a) law or official regulations prohibit commercial relations
with a country, or (b) a UN Security Council Chapter VII
decision prohibits imports from, or payments to, a country
(GCC 3.2). Each import check records origin country, subject,
basis, named prohibition source, explicitly chosen outcome
and check date; the program records the check and does not
decide the law.)

## الإعفاء من التنفيذ — Release from performance

لو العقد استحال تنفيذه بسبب اندلاع حرب أو أي حدث آخر خارج
سيطرة صاحب العمل والمقاول تمامًا، مدير المشروع بيشهد إن
العقد استحال. والمقاول بيأمّن الموقع وبيوقف الشغل بأسرع ما
يمكن بعد استلام الشهادة، وبيتقاضى مقابل كل الشغل المنفذ قبل
استلامها وأي شغل اتنفذ بعدها وكان ملتزمًا بيه (GCC 64.1).
كل حدث بيتسجل في `/contracts/{id}/frustration-events` بمرجعه
ونوعه المختار صراحة من غير افتراضي وتاريخه ووصفه؛ ومرجع
شهادة مدير المشروع وتاريخها بيتسجلوا مع بعض أو الاتنين
غايبين وبيتمسى الحدث مستني الشهادة، ومدة الانتظار بتتحكم
عليها عند تاريخ عرض مختار بس. تاريخ تأمين الموقع أو وقف
الشغل من غير شهادة أو قبل تاريخها بيترفض مسمّيًا بـGCC
64.1، و«بأسرع ما يمكن» مالهاش رقم في المصدر فالأيام بعد
الشهادة بتتعرض ومفيش حد بيتخترع. الفلوس Decimal بعملة
مسماة: الشغل قبل استلام الشهادة والشغل الملتزم بيه بعدها،
والمبلغ الموجب من غير شهادة بيترفض، ووصف الالتزام مطلوب
لو مبلغه موجب وبيترفض لو صفر. المستحق مجموع الاتنين
والإجماليات لكل عملة لوحدها من غير خلط، وتصحيح الوصف
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ. مرجع مكرر
ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي بيترفض باسمه
ومفيش حاجة بتتسجل.
المصدر: SPD Small Works سبتمبر 2025 GCC 64.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(If the Contract is frustrated by the outbreak of war or any
other event entirely outside the control of either the
Employer or the Contractor, the Project Manager shall
certify that the Contract has been frustrated. The
Contractor shall make the Site safe and stop work as
quickly as possible after receiving this certificate and
shall be paid for all work carried out before receiving it
and for any work carried out afterwards to which a
commitment was made, GCC 64.1. Kind is chosen explicitly,
the certificate reference and date are recorded together,
safe/stopped dates before the certificate are refused, and
payable totals are kept per currency, never mixed.)
## أحداث التعويض — Compensation events

من صفحة العقد: **أحداث التعويض**. أحداث التعويض مذكورة في
GCC 46.1 (أ)–(ك): مفيش دخول لجزء من الموقع في ميعاد الحيازة،
تعديل صاحب العمل لجدول المقاولين الآخرين بما يأثر على المقاول،
تأخير بأمر مدير المشروع أو رسومات ومواصفات وتعليمات متأخرة،
كشف واختبارات إضافية من غير عيوب، عدم اعتماد مقاول باطن من
غير سبب معقول، ظروف أرض أصعب بكتير من اللي كان ممكن افتراضه،
تعليمات مدير المشروع لحالة غير متوقعة سببها صاحب العمل أو شغل
إضافي للسلامة أو غيرها، المقاولون الآخرون أو السلطات أو المرافق
أو صاحب العمل بره مواعيد وقيود العقد بما يعمل تأخير أو تكلفة
إضافية، تأخير الدفعة المقدمة، آثار مخاطر صاحب العمل، وتأخير
مدير المشروع لشهادة الإتمام من غير سبب معقول. كل حدث بيتسجل
بنوعه وتاريخه ووصفه وأثره (تكلفة إضافية و/أو منع الإتمام قبل
التاريخ المقصود، أو لا ده ولا ده) وحالة الإنذار المبكر وأساس
التوقع، وكلها اختيارات صريحة مفيش فيها افتراضي. لو الحدث هيعمل
تكلفة إضافية أو هيمنع الإتمام في ميعاده، سعر العقد يزيد و/أو
التاريخ يمتد ومدير المشروع يقرر هل وبقد إيه (GCC 46.2)؛
القرار بيتسجل بمرجعه وتاريخه وزيادة السعر بعملتها المسماة
وأيام التمديد، والصفر بيتسجل صراحة. التقييم بعد ما المقاول
يقدم معلومات أثر الحدث على التكلفة المتوقعة، ولو توقعه غير
معقول توقع مدير المشروع هو الأساس (GCC 46.3)، فمفيش قرار
بيتسجل قبل معلومات التوقع. ومفيش تعويض على قد ما مصالح صاحب
العمل اتضررت من عدم الإنذار المبكر أو عدم التعاون (GCC 46.4)،
والحدث من غير إنذار بيتمسّى بكده. حدث من غير أثر ما يحملش
زيادة ولا تمديد. التصحيح والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ. المصدر: SPD Small Works سبتمبر 2025
GCC 46.1-46.4
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

(From the contract page: **Compensation events**, the GCC 46.1
(a)-(k) list. Kind, effect, early-warning state, forecast basis
and decision state are explicit choices with no defaults. A
decided event names the PM decision reference and date, the
Decimal price increase in its named currency and the extension
days; zero is recorded explicitly. No decision before forecast
information (GCC 46.3), no increase or extension for an event
with neither effect (GCC 46.2), and an event without early
warning is named under GCC 46.4. Correction and cancel/restore
need a written reason; history is preserved.)

## هندسة القيمة — Value engineering

المقاول يقدر يجهّز على حسابه مقترح هندسة قيمة في أي وقت
أثناء تنفيذ العقد، ولازم يشمل على الأقل: التغيير المقترح
ووصف الفرق عن متطلبات العقد الحالية، وتحليل تكلفة ومنفعة
كامل شامل وصف وتقدير التكاليف (شاملة تكاليف دورة الحياة)
اللي ممكن يتحملها صاحب العمل، ووصف أي أثر على الأداء أو
الوظيفة، ووصف الشغل المقترح وبرنامج تنفيذه ومعلومات بيئية
واجتماعية كافية لتقييم المخاطر والآثار (GCC 42.7). كل
مقترح بيتسجل في `/contracts/{id}/value-engineering` بمرجعه
وتاريخه والمحتويات الأربعة دي كلها مطلوبة وغياب أي واحد
بيترفض ومفيش حاجة بتتسجل. المنفعة بتتختار صراحة من غير
افتراضي: تسريع مدة الإتمام، أو تقليل سعر العقد أو تكاليف
دورة الحياة، أو تحسين الجودة أو الكفاءة أو السلامة أو
الاستدامة، أو منفعة أخرى مسماة من غير مساس بالوظيفة؛
والمنفعة الأخرى من غير اسم أو الاسم على منفعة مذكورة
بيترفضوا. قرار صاحب العمل بيتختار صراحة (مستني/مقبول/
مرفوض)، ومرجع القرار وتاريخه مطلوبين مع القبول أو الرفض
وبيترفضوا مع الانتظار، وتاريخ قرار قبل تاريخ المقترح
بيترفض مسمّيًا. نتيجة سعر العقد بتتسجل للمقبول بس وبتتختار
صراحة: تخفيض بمبلغ وعملة مسماة ونسبة PCC مكتوبة من PCC
(المستحق للمقاول هو النسبة دي من التخفيض، ومفيش نسبة
بتتخترع)، أو زيادة بمبلغ وعملة وتخفيض موجب في تكاليف
دورة الحياة (المستحق هو الزيادة كاملة)، أو مفيش تغيير
ومفيش مبلغ ولا نسبة. الفلوس Decimal والإجماليات لكل عملة
لوحدها: التخفيض والزيادة وتخفيض دورة الحياة والمستحق، من
غير خلط عملات. تصحيح نسبة PCC والإلغاء والاسترجاع بسبب
مكتوب والتاريخ محفوظ، ومرجع مكرر ولو اختلفت حالة الحروف
أو مسافة أو حرف مخفي بيترفض باسمه.
المصدر: SPD Small Works سبتمبر 2025 GCC 42.7
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor may prepare, at its own cost, a value
engineering proposal at any time, including at a minimum
the proposed change and difference, a full cost/benefit
analysis including life cycle cost, any effect on
performance or functionality, and the proposed work, its
program and sufficient ES information, GCC 42.7. Benefit,
decision and price outcome are chosen explicitly; an
approved reduction pays the PCC percentage of the
reduction, typed from the PCC, and an approved increase
with reduced life cycle costs pays the full increase.
Totals are kept per currency, never mixed.)

## استخدام الدفعة المقدمة — Advance payment use

الدفعة المقدمة بتستخدم بس للدفع للمعدات والآلات والخامات
ومصاريف التعبئة المطلوبة خصيصًا لتنفيذ العقد، والمقاول لازم
يثبت إنها اتستخدمت كده بتسليم صور فواتير أو مستندات تانية
لمدير المشروع (GCC 53.2). كل استخدام بيتسجل في
`/contracts/{id}/advance-use` بمرجعه وتاريخه ووصفه ومبلغ
Decimal موجب بعملة مسماة. الغرض بيتختار صراحة من غير
افتراضي: معدات أو آلات أو خامات أو مصاريف تعبئة، أو استخدام
آخر لازم يتسمّى وبيتمسّى إنه مش مسموح تحت GCC 53.2؛ والاسم
على غرض مذكور بيترفض. كون المصروف مطلوب خصيصًا لتنفيذ
العقد بيتختار صراحة، والمذكور اللي مش مطلوب خصيصًا بيتمسّى
إنه مش مسموح. الدليل بيتختار صراحة: صورة فاتورة أو مستند
آخر مسمّى، ومرجع الدليل وتاريخ تسليمه لمدير المشروع مطلوبين
معاه وبيترفضوا من غيره، أو لسه مفيش دليل وبيتمسّى الاستخدام
إنه لسه ما اتثبتش. الإجماليات لكل عملة لوحدها: الإجمالي
والمثبت ولسه ما اتثبتش ومش مسموح، من غير خلط عملات. تصحيح
المبلغ والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ، ومرجع
مكرر ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي بيترفض
باسمه.
المصدر: SPD Small Works سبتمبر 2025 GCC 53.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor is to use the advance payment only to pay for
Equipment, Plant, Materials, and mobilization expenses
required specifically for execution of the Contract, and shall
demonstrate that use by supplying copies of invoices or other
documents to the Project Manager, GCC 53.2. Purpose, specific
requirement and evidence are explicit choices with no
defaults; a use outside the list or not specifically required
is named not permitted, and a permitted use with no evidence
yet is named not yet demonstrated. Totals are kept per
currency, never mixed.)
## إخطارات الحوادث والادعاءات — Incident & allegation notifications

من صفحة العقد: **إخطارات الحوادث والادعاءات**. غير تقارير
التقدم، المقاول يبلّغ مدير المشروع فورًا بأي ادعاء أو حادثة أو
حادث في الموقع له أو ممكن يكون له أثر سلبي كبير على البيئة أو
المجتمعات المتأثرة أو الجمهور أو أفراد صاحب العمل أو مدير
المشروع أو المقاول، ومنه الوفاة أو الإصابة الخطيرة والضرر
بالممتلكات الخاصة وحوادث الأمن السيبراني في PCC وادعاءات
SEA/SH، وكمان اللي في مقر مقاول باطن أو مورّد، والتفاصيل
الكاملة في المدة المتفق عليها مع مدير المشروع. النوع والفئة
والمكان بيتختاروا صراحة من غير افتراضي، وصاحب المقر بيتسمّى بره
الموقع وبيترفض في الموقع، وتاريخ العلم مش قبل الحدوث، وتاريخ
التبليغ والتفاصيل مش قبل العلم. اللي لسه ما اتبلّغش بيتسمّى
كده، و«فورًا» من غير عدد أيام مخترع — التأخير بيظهر كحقيقة بس،
والتأخر عن التفاصيل الكاملة بيتحكم عليه بس بتاريخ as-of مختار.
ادعاء SEA/SH بيطلب النوع والنوع الاجتماعي والعمر مع الحفاظ على
السرية، والخانات دي بتترفض في أي فئة تانية. تصحيح التواريخ
وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف
بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 30.5
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(In addition to the progress reports, the Contractor shall inform
the Project Manager immediately of any allegation, incident or
accident in the Site, which has or is likely to have a significant
adverse effect on the environment, the affected communities, the
public, Employer's Personnel, Project Manager's personnel or
Contractor's Personnel... The Contractor shall provide full
details of such incidents or accidents to the Project Manager
within the timeframe agreed with the Project Manager.)

## شكاوى العمال — Personnel grievances

المقاول لازم يكون عنده آلية شكاوى لعماله، ولمنظمات العمال
حيث ينطبق (GCC 9.4.17)، لرفع مخاوف مكان الشغل، تعالج
المخاوف بسرعة وبعملية مفهومة وشفافة تدي رد في وقته بلغة
يفهمها المعنيون، من غير أي انتقام، وبشكل مستقل وموضوعي
(GCC 9.4.19). كل شكوى بتتسجل في
`/contracts/{id}/grievances` بمرجعها ومين رفعها (اختيار صريح
من غير افتراضي: عمال المقاول أو منظمة عمال) والمخوف وتاريخ
الرفع ولغة الرد زي ما اتكتبت وكون العمال اتبلّغوا بالآلية
وقت التعيين (اختيار صريح، و«لأ» بتتمسّى ضد البند ومابتتملاش)
وأساس الآلية (خاصة بالعقد أو موجودة أو موجودة مكمّلة
بترتيبات العقد) وإجراءات الحماية من رد الفعل. تاريخ الرد
اختياري: غيابه بيتمسّى مستني رد، ومفيش عدد أيام بيتخترع
لكلمة «بسرعة»؛ النتيجة مطلوبة مع تاريخ الرد وبتترفض من
غيره، والرد قبل تاريخ الرفع بيترفض. الآلية مابتمنعش الوصول
لوسائل قضائية أو إدارية تانية. الإجماليات: الواقفة والمستنية
رد واللي اترد عليها وحسب مين رفعها وأساس الآلية وعدد اللي
مش متبلّغين. تصحيح الرد والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ، ومرجع مكرر ولو اختلفت حالة الحروف أو مسافة
أو حرف مخفي بيترفض باسمه.
المصدر: SPD Small Works سبتمبر 2025 GCC 9.4.19
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor shall have a grievance mechanism for
Contractor's Personnel, and where relevant the workers'
organizations stated in GCC Sub-Clause 9.4.17, to raise
workplace concerns, addressed promptly with timely feedback in
a language they understand, without retribution, operating
independently and objectively; personnel are informed at
engagement of the mechanism and reprisal protection, GCC
9.4.19. Who raised it, informed-at-engagement and mechanism
basis are explicit choices with no defaults; no feedback date
is named awaiting feedback and no day count is invented.)
## العمالة الأجنبية — Foreign personnel

من صفحة العقد: **العمالة الأجنبية**. المقاول يقدر يجيب للبلد
أفراد أجانب لازمين لتنفيذ الأعمال بالقدر اللي القوانين المعمول
بها تسمح به، ويضمن إنهم معاهم تأشيرات الإقامة وتصاريح العمل
المطلوبة، وصاحب العمل لو المقاول طلب يبذل أقصى جهده في الوقت
المناسب وبسرعة للمساعدة في الحصول على أي إذن مطلوب لجلب أفراد
المقاول. كل سجل شخص واحد: ليه لازم لتنفيذ الأعمال ومرجع القانون
المعمول به بيتكتبوا زي ما هم ومفيش قانون بيتخترع، وحالة تأشيرة
الإقامة وتصريح العمل بتتختار صراحة من غير افتراضي (صدرت برقمها
وتاريخي إصدارها وانتهائها، أو اتقدم عليها بتاريخ التقديم، أو
لسه من غير أي خانات)، ومساعدة صاحب العمل بتتسجل بس لو اتطلبت
وبتاريخ طلبها وتقديمها. الاتنين صادرين بيتمسّوا موجودين، واللي
مش صادر بيتمسّى باسمه، وانتهاء أي مستند بيتحكم عليه بس بتاريخ
as-of مختار. سجل واقف تاني لنفس الشخص بيترفض عشان محدش يتحسب
مرتين، والتجديد بالتصحيح. تصحيح المستندات وإلغاء واسترجاع بسبب
مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح
والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 9.4.3
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Foreign personnel**. The Contractor may
bring into the Country foreign personnel who are necessary for the
execution of the Works to the extent allowed by the applicable
Laws, and shall ensure that these personnel are provided with the
required residence visas and work permits; the Employer will, if
requested, use its best endeavors to assist in obtaining any
permission required for bringing in the Contractor's personnel,
GCC 9.4.3. Necessity and the applicable-law reference are recorded
as typed, visa and permit states are explicit with no default,
whichever document is not issued is named, and expiry is judged
only at a chosen as-of date.)

## منع السلوك غير المنضبط — Disorderly conduct prevention

المقاول لازم طول مدة العقد يبذل أقصى جهده لمنع أي سلوك
غير قانوني أو شغب أو غير منضبط من عماله أو بينهم
(GCC 9.4.5). كل إجراء منع بيتسجل في
`/contracts/{id}/disorderly-conduct` بمرجعه ونوع السلوك
(اختيار صريح من كلمات البند الثلاث من غير افتراضي) والإجراء
ومجموعة العمال والمكان والمسؤول وتاريخ بدء الإجراء. حالة
المراجعة اختيار صريح: اتراجع بتاريخ ونتيجة، أو لسه ما
اتراجعش وبيتمسّى كده من غير خانات ومفيش فترة مراجعة
بتتخترع لكلمة «طول الوقت». حالة الحادثة اختيار صريح: مفيش
حادثة متسجلة، أو حصلت بتاريخها ووصفها، وتاريخ المراجعة أو
الحادثة قبل بدء الإجراء بيترفض. الإجماليات: الواقفة وحسب
نوع السلوك واللي اتراجعت ولسه واللي مفيهاش حادثة واللي
حصلت فيها. تصحيح المراجعة والحادثة والإلغاء والاسترجاع
بسبب مكتوب والتاريخ محفوظ، ومرجع مكرر ولو اختلفت حالة
الحروف أو مسافة أو حرف مخفي بيترفض باسمه.
المصدر: SPD Small Works سبتمبر 2025 GCC 9.4.5
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor shall at all times during the progress of the
Contract use its best endeavors to prevent any unlawful,
riotous or disorderly conduct or behavior by or amongst the
Contractor's Personnel, GCC 9.4.5. Conduct type, review state
and incident state are explicit choices with no defaults; not
yet reviewed is named and no review interval is invented.)

## إجراءات الحشرات والآفات — Insect and pest nuisance

المقاول لازم طول الوقت ياخد الاحتياطات اللازمة لحماية عماله
في الموقع من إزعاج الحشرات والآفات وتقليل الخطر على صحتهم،
ويلتزم بلوائح سلطات الصحة المحلية شامل استخدام مبيد حشري
مناسب (GCC 9.4.10). كل احتياط بيتسجل في
`/contracts/{id}/pest-nuisance` بمرجعه ونوع الإزعاج (اختيار
صريح حشرات أو آفات من غير افتراضي) والاحتياط ومجموعة العمال
والمكان والمسؤول ولائحة الصحة المحلية زي ما اتكتبت من غير
لائحة بتتخترع وتاريخ بدء الاحتياط. حالة المراجعة اختيار
صريح: اتراجع بتاريخ ونتيجة، أو لسه ما اتراجعش وبيتمسّى كده
من غير خانات ومفيش فترة مراجعة بتتخترع لكلمة «طول الوقت».
حالة المبيد اختيار صريح: اتستخدم باسمه زي ما هو مكتوب على
العبوة وتاريخه، أو ما اتستخدمش وبيتمسّى ضد البند، وتاريخ
المراجعة أو الاستخدام قبل بدء الاحتياط بيترفض. الإجماليات:
الواقفة وحسب نوع الإزعاج واللي اتراجعت ولسه والمبيد اللي
اتستخدم واللي ما اتستخدمش. تصحيح المراجعة والمبيد والإلغاء
والاسترجاع بسبب مكتوب والتاريخ محفوظ، ومرجع مكرر ولو
اختلفت حالة الحروف أو مسافة أو حرف مخفي بيترفض باسمه.
المصدر: SPD Small Works سبتمبر 2025 GCC 9.4.10
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor shall at all times take the necessary
precautions to protect the Contractor's Personnel employed on
the Site from insect and pest nuisance, and to reduce the
danger to their health, and shall comply with all the
regulations of the local health authorities, including use of
appropriate insecticide, GCC 9.4.10. Nuisance type, review
state and insecticide state are explicit choices with no
defaults; not yet reviewed and insecticide not used are named
and no review interval is invented.)

## فحص تشغيل الأطفال — Child labor checks

المقاول، شامل مقاولينه من الباطن، مايشغّلش طفل تحت 14 سنة
إلا لو القانون الوطني حدد سن أكبر وهو السن الأدنى، ومايشغّلش
طفل بين السن الأدنى و18 في شغل خطر أو يعطّل تعليمه أو يضر
صحته أو نموه الجسدي أو العقلي أو الروحي أو الأخلاقي أو
الاجتماعي، وبس بعد تقييم مخاطر مناسب بموافقة مدير المشروع
ومراقبة منتظمة منه للصحة وظروف الشغل وساعاته (GCC 9.4.15).
كل فحص بيتسجل في `/contracts/{id}/child-labor` بمرجعه وصاحب
الشغل (اختيار صريح مقاول أو مقاول من الباطن من غير افتراضي)
والاسم والسن بسنين كاملة والسن الأدنى ومرجع القانون الوطني
زي ما اتكتب من غير قانون بيتخترع (سن أدنى تحت 14 بيترفض
مسمّيًا حد البند) والشغل والمكان وتاريخ الفحص. النتيجة
اختيار صريح اتشغّل أو ما اتشغّلش: التشغيل تحت السن الأدنى
بيترفض مسمّيًا GCC 9.4.15 ويتسجل ما اتشغّلش، وتشغيل اللي
بين السن الأدنى و18 في فئة خطرة (أ)-(و) من كلمات البند
بيترفض، ومن غير تقييم مخاطر اتعمل بتاريخه ومرجع موافقة
مدير المشروع بيترفض. المراقبة اختيار صريح: اتراقب بتاريخ
مش قبل الفحص وملاحظة صحة وظروف وساعات، أو لسه ما اتراقبش
من غير خانات وبيتمسّى للقاصر المتشغّل. الإجماليات: الواقفة
واللي اتشغّلوا واللي ما اتشغّلوش والقاصر والبالغ المتشغّلين
واللي اتراقبوا والقاصر اللي لسه ما اتراقبش والفئات الخطرة.
تصحيح المراقبة والإلغاء والاسترجاع بسبب مكتوب والتاريخ
محفوظ، ومرجع مكرر ولو اختلفت حالة الحروف أو مسافة أو حرف
مخفي بيترفض باسمه.
المصدر: SPD Small Works سبتمبر 2025 GCC 9.4.15
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor, including its Subcontractors, shall not employ
or engage a child under the age of 14 unless the national law
specifies a higher minimum age; a child between the minimum
age and 18 shall not be engaged in hazardous work, and only
after an appropriate risk assessment with the Project
Manager's approval, subject to regular monitoring of health,
working conditions and hours, GCC 9.4.15. Employer, outcome,
hazardous category, risk assessment and monitoring are
explicit choices with no defaults; engagement below the
minimum age, hazardous engagement of a minor, and engagement
without the assessment are refused by name.)

## إعادة العمالة لبلادها — Repatriation

المقاول على حسابه يوفر وسيلة إعادة عماله اللي اشتغلوا في
الموقع لبلادهم، ويوفر إقامة مؤقتة مناسبة من انتهاء شغلهم
لحد تاريخ السفر المبرمج. لو قصّر في النقل أو الإقامة، صاحب
العمل يقدر يوفرهم ويسترد التكلفة من المقاول (GCC 9.4.4).
كل شخص بيتسجل في `/contracts/{id}/repatriation` بمرجعه واسمه
وبلد أصله زي ما اتكتبت وتاريخ انتهاء الشغل والسفر المبرمج
(مش قبل الانتهاء) ومين وفر النقل (اختيار صريح من غير
افتراضي: المقاول على حسابه، أو صاحب العمل عند تقصير
المقاول، أو لسه ما اتوفرش) ووسيلة النقل مسمّاة لما تتوفر
والإقامة المؤقتة (اختيار صريح، ووصفها مطلوب لما تتوفر
وغيابها بيتمسّى ضد البند) وحالة السفر (سافر بتاريخ فعلي مش
قبل الانتهاء، أو مستني من غير تاريخ). التكلفة Decimal بعملة
مسمّاة، ومطلوبة لما صاحب العمل وفر عند التقصير لأنها قابلة
للاسترداد من المقاول، وإجماليات الاسترداد لكل عملة لوحدها
من غير خلط. تصحيح التوفير والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ، ومرجع مكرر ولو اختلفت حالة الحروف أو مسافة
أو حرف مخفي بيترفض باسمه.
المصدر: SPD Small Works سبتمبر 2025 GCC 9.4.4
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor shall at its own expense provide the means of
repatriation to its Personnel at the Site to their home
countries, and suitable temporary maintenance from cessation of
employment to the programmed departure; on default the Employer
may provide the same and recover the cost from the Contractor,
GCC 9.4.4. Provider, maintenance and departure are explicit
choices with no defaults; employer-provided cost is required
and recoverable totals are kept per currency, never mixed.)

## إجازات الأفراد — Personnel leave

من صفحة العقد: **إجازات الأفراد**. المقاول في كل تعاملاته مع
أفراد المقاول يراعي كل الأعياد المعترف بها والعطلات الرسمية
والعادات الدينية أو غيرها وكل القوانين واللوائح المحلية الخاصة
بتشغيل العمالة، ويوفر لأفراد المقاول إجازة سنوية ومرضية ووضع
وعائلية زي ما القوانين المعمول بها تتطلب أو زي ما المواصفات
تنص. كل سجل استحقاق إجازة لشخص واحد في فترة: نوع الإجازة
(سنوية/مرضية/وضع/عائلية) وأساسها (قانون معمول به/مواصفات)
بيتختاروا صراحة من غير افتراضي، ومرجع الأساس والأعياد والعادات
المراعاة بيتكتبوا زي ما هم ومفيش قانون بيتخترع، وأيام الاستحقاق
والمأخوذ Decimal والمأخوذ فوق المستحق بيترفض مسمّيًا GCC 9.4.7
والباقي بيتحسب والمنتهية بتتمسّى. سجل واقف تاني لنفس الشخص
ونفس النوع بفترة متداخلة بيترفض عشان الإجازة ماتتحسبش مرتين.
تصحيح المأخوذ وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد
المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 9.4.7
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Personnel leave**. The Contractor
shall pay due regard to recognized festivals, official holidays,
religious or other customs and local labor laws, and shall
provide annual holiday and sick, maternity and family leave as
required by applicable laws or as stated in the Specification,
GCC 9.4.7. Leave type and basis are explicit with no default,
taken above entitlement is refused naming the clause, and
remaining/exhausted are derived and named.)

## توريد الأغذية — Supply of foodstuffs

من صفحة العقد: **توريد الأغذية**. المقاول يرتّب توفير كمية
كافية من الغذاء المناسب زي ما هو منصوص في المواصفات وبأسعار
معقولة لأفراد المقاول لأغراض العقد أو بمناسبته. كل سجل ترتيب
توريد واحد: مرجع المواصفات ووصف الغذاء ومجموعة الأفراد والمكان
والمورّد بيتكتبوا زي ما هم ومفيش محتوى مواصفات بيتخترع، وحالة
التوريد بتتختار صراحة من غير افتراضي (اترتبت بتاريخ الترتيب
والوحدة والسعر Decimal بعملة مسماة، أو لسه ما اترتبتش من غير
أي خانات وبتتمسّى كده). البرنامج مايحكمش على سعر إنه معقول أو
لأ؛ البند مافيهوش رقم ومفيش رقم بيتخترع. تصحيح التوريد وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض
الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 9.4.8
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Supply of foodstuffs**. The Contractor
shall arrange for the provision of a sufficient supply of suitable
food as may be stated in the Specification at reasonable prices for
the Contractor's Personnel, GCC 9.4.8. The Specification reference
and food are recorded as typed, the supply state is explicit with
no default, and no price is judged reasonable by the program.)
## إمداد المياه — Supply of water

المقاول لازم، مع مراعاة الظروف المحلية، يوفر في الموقع
إمداد كافي من مياه الشرب والمياه الأخرى لاستخدام أفراد
المقاول (GCC 9.4.9). كل نقطة إمداد بتتسجل في
`/contracts/{id}/water-supply` بمرجعها ونوعها (شرب أو أخرى،
اختيار صريح من كلمتي البند من غير افتراضي) والمصدر والمكان
والظروف المحلية المراعاة مكتوبة زي ما هي من غير اختراع.
حالة الإمداد اختيار صريح: اتوفر بتاريخ التوفير وكمية
موجبة ووحدة مسمّاة، أو لسه ما اتوفرش وبيتمسّى كده من غير
خانات ومفيش كمية بتتخترع لمعنى «كافي». الإجماليات:
الواقفة واللي اتوفرت ولسه والشرب والأخرى، والكمية
المتوفرة لكل وحدة لوحدها من غير خلط. تصحيح حالة الإمداد
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ، ومرجع مكرر
ولو اختلفت حالة الحروف أو مسافة أو حرف مخفي بيترفض باسمه.
المصدر: SPD Small Works سبتمبر 2025 GCC 9.4.9
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor shall, having regard to local conditions,
provide on the Site an adequate supply of drinking and other
water for the use of the Contractor's Personnel, GCC 9.4.9.
Kind and supply state are explicit choices with no defaults;
not yet provided is named and no adequate quantity is
invented.)

## الأسلحة والذخيرة — Arms and ammunition

من صفحة العقد: **الأسلحة والذخيرة**. المقاول مايديش ولا يقايض
ولا يتصرف بأي صورة تانية لأي شخص في أي أسلحة أو ذخيرة من أي
نوع، ولا يسمح لأفراد المقاول بكده. كل سجل ضابط حظر واحد: نوع
الصنف (أسلحة/ذخيرة) والفعل (إعطاء/مقايضة/تصرف/السماح لأفراد
المقاول) بيتختاروا صراحة من كلمات البند من غير افتراضي،
ومجموعة الفاعلين والمكان وإجراء الضبط بيتكتبوا زي ما هم. حالة
المراجعة صريحة (اتراجعت بتاريخ ونتيجة، أو لسه ما اتراجعتش من
غير خانات ومفيش فترة مراجعة مخترعة)، وحالة الحادثة صريحة
(مفيش، أو حصلت بتاريخ ووصف وإجراء اتاخد وبتتمسّى ضد البند).
تصحيح المراجعة وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ،
والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 9.4.12
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Arms and ammunition**. The Contractor
shall not give, barter, or otherwise dispose of, to any person, any
arms or ammunition of any kind, or allow Contractor's Personnel to
do so, GCC 9.4.12. Item kind and act are explicit with no default,
review and incident states are explicit, and an occurred incident
is named against the clause.)
## المشروبات الكحولية والمخدرات — Alcoholic liquor or drugs

من صفحة العقد: **المشروبات الكحولية والمخدرات**. المقاول
مايستوردش ولا يبيع ولا يدي ولا يقايض ولا يتصرف بأي شكل تاني
في أي مشروبات كحولية أو مخدرات، ولا يسمح لأفراد المقاول
بكده، إلا طبقًا لقوانين البلد. كل سجل إجراء منع واحد: المادة
(مشروبات كحولية/مخدرات) والفعل (استيراد/بيع/إعطاء/مقايضة/
تصرف آخر/السماح للأفراد) ومجموعة الفاعلين بيتختاروا صراحة
من غير افتراضي، والمكان وإجراء المنع ومرجع قوانين البلد
بيتكتبوا زي ما هم ومفيش قانون بيتخترع. حالة المراجعة صريحة
و«لسه ما اتراجعتش» بتتمسّى من غير فترة مراجعة مخترعة،
والحادثة اللي حصلت بتتمسّى ضد GCC 9.4.11. تصحيح حالة
المراجعة وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد
المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 9.4.11
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Alcoholic liquor or drugs**. The
Contractor shall not, otherwise than in accordance with the
laws of the Country, import, sell, give, barter or otherwise
dispose of any alcoholic liquor or drugs, or permit or allow
the same by Contractor's Personnel, GCC 9.4.11. Substance,
act and actor group are explicit with no default, not yet
reviewed is named with no review interval invented, and an
occurred incident is named against the clause.)

## ترتيبات الجنازة — Funeral arrangements

من صفحة العقد: **ترتيبات الجنازة**. المقاول مسؤول، بالقدر اللي
اللوائح المحلية بتطلبه، عن عمل ترتيبات جنازة أي موظف محلي عنده
يموت وهو شغال في الأعمال. كل سجل موظف محلي واحد مات وهو شغال:
اسمه ومجموعته وتاريخ ومكان الوفاة واللوائح المحلية اللي اتفحصت
بيتكتبوا زي ما هم ومفيش لائحة بتتخترع، وحالة المطلوب وحالة
الترتيبات بيتختاروا صراحة من غير افتراضي (اتعملت بتاريخها، مش
قبل تاريخ الوفاة، ومين رتّبها وفين، وتكلفة Decimal اختيارية
بعملة مسماة مع بعض، أو لسه ما اتعملتش من غير أي خانات وبتتمسّى
ضد البند لو اللوائح بتطلبها). سجل واقف تاني لنفس الموظف وتاريخ
الوفاة بيترفض عشان محدش يتحسب مرتين. الإجماليات فيها التكلفة
لكل عملة لوحدها. تصحيح الترتيبات وإلغاء واسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 9.4.13
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Funeral arrangements**. The Contractor
shall be responsible, to the extent required by local regulations,
for making any funeral arrangements for any of its local employees
who may die while engaged upon the Works, GCC 9.4.13. The local
regulations checked are recorded as typed, the requirement and
arrangement states are explicit with no default, and a second
standing entry for the same employee and death date is refused.)

## العمالة القسرية — Forced labor

المقاول، شامل مقاولين الباطن، مايشغّلش عمالة قسرية: شغل مش
طوعي بيُفرض تحت تهديد القوة أو العقوبة، شامل العمالة المقيّدة
أو المرتبطة بدين، ومايتشغّلش حد كان ضحية اتجار بالأشخاص زي ما
البند بيعرّفه (GCC 9.4.14). كل إجراء ضبط تشغيل بيتسجل في
`/contracts/{id}/forced-labor` بمرجعه وصاحب الشغل (مقاول أو
مقاول باطن، اختيار صريح من غير افتراضي لأن البند بيغطي الاتنين)
ومجموعة العمال والمكان وإجراء الضبط وتاريخ السريان. حالة
المراجعة اختيار صريح: اتراجعت بتاريخ ونتيجة، أو لسه ما اتراجعتش
وبيتمسّى كده ومفيش فترة مراجعة بتتخترع. وحالة الحادثة اختيار
صريح: مفيش، أو حصلت بصورتها من كلمتي البند (عمالة قسرية أو
اتجار) وتاريخها ووصفها والإجراء المتاخد وبتتمسّى ضد البند.
الإجماليات: الواقفة واللي اتراجعت ولسه والحوادث ومفيش حادثة
والمقاول ومقاول الباطن. تصحيح حالة المراجعة والإلغاء والاسترجاع
بسبب مكتوب والتاريخ محفوظ، ومرجع مكرر ولو اختلفت حالة الحروف
أو مسافة أو حرف مخفي بيترفض باسمه.
المصدر: SPD Small Works سبتمبر 2025 GCC 9.4.14
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor, including its Subcontractors, shall not employ
or engage forced labor, and no persons shall be employed who
have been subject to trafficking, GCC 9.4.14. Employer, review
state and incident state are explicit choices with no defaults;
not yet reviewed is named and no review interval is invented.)
## منظمات العمال — Workers' organizations

من صفحة العقد: **منظمات العمال**. حيث قوانين العمل بتعترف بحق
العمال في تكوين منظمات من اختيارهم والانضمام لها والتفاوض
الجماعي من غير تدخل، المقاول يلتزم بالقوانين دي، والمنظمات
القائمة قانونًا والممثلين الشرعيين يُحترموا ويتوفّر لهم
المعلومات اللازمة لتفاوض له معنى في وقته. وحيث القوانين
بتقيّد منظمات العمال جدًا، المقاول يمكّن وسائل بديلة للتعبير
عن الشكاوى وحماية الحقوق في ظروف وشروط الشغل، ومايسعاش
للتأثير فيها أو السيطرة عليها — اختيار «لأ» بيترفض مسمّيًا
البند. وممنوع التمييز أو الانتقام ضد اللي بيشارك أو يسعى
يشارك في المنظمات أو التفاوض الجماعي أو الآليات البديلة. كل
سجل منظمة أو وسيلة بديلة واحدة: حالة القانون بتتختار صراحة
من غير افتراضي، والمنظمة أو الوسيلة ومجموعة العمال ومرجع
قانون العمل بيتكتبوا زي ما هم ومفيش قانون بيتخترع. حالة
الترتيب صريحة (اتوفّر بتاريخ وتفاصيل، أو لسه ما اتوفّرش
مسمّى ضد البند ومفيش فترة مخترعة لكلمة «في وقته»)، وحالة
حادثة التمييز أو الانتقام صريحة (مفيش، أو حصلت بتاريخ ووصف
وإجراء اتاخد وبتتمسّى ضد البند). تصحيح الترتيب وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض
الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 9.4.17
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Workers' organizations**. Where labor
laws recognize workers' rights to form and join organizations of
their choosing and bargain collectively without interference, the
Contractor complies and legally established organizations and
legitimate representatives are respected and provided with
information needed for meaningful negotiation in a timely manner;
where laws substantially restrict organizations, alternative
means are enabled without Contractor influence or control; no
discrimination or retaliation for participation, GCC 9.4.17.
Law state is explicit with no default, not yet provided is named
against the clause with no timely interval invented.)
## مقاييس ES في تقرير التقدم — Progress report ES metrics

من صفحة العقد: **مقاييس ES في تقرير التقدم**. ما لم تقل
المواصفات غير كده، كل تقرير تقدم لازم يضمّن مقاييس البيئة
والمجتمع (ES) اللي في Appendix B، ولو مذكور في PCC التقرير
يضمّن حالة الالتزام بإدارة مخاطر الأمن السيبراني وأي خطر
سيبراني متوقع وتخفيفه. كل سجل فحص تضمين لتقرير واحد: الفترة
والتاريخ بيتكتبوا زي ما هم، والأساس بيتختار صراحة من غير
افتراضي (Appendix B، أو المواصفات قالت غير كده بمرجعها مكتوب
زي ما هو وبيترفض مع Appendix B، ومفيش مقياس بيتخترع)، وحالة
ES صريحة (اتضمّنت بتفصيلها، أو لسه ما اتضمّنتش من غير تفصيل
وبتتمسّى ضد GCC 30.4)، وحالة السايبر في PCC صريحة (مذكور
بحالة الالتزام والخطر المتوقع والتخفيف كلهم مكتوبين، أو مش
مذكور من غير أي خانات). تصحيح الحالات وإلغاء واسترجاع بسبب
مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح
والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 30.4
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Progress report ES metrics**. Unless
otherwise stated in the Specification, each progress report
shall include the ES metrics set out in Appendix B; if stated
in the PCC, it shall include cyber security compliance status
and any foreseeable risk and mitigation, GCC 30.4. The basis
is explicit with no default, not yet included is named against
the clause, and no metric is invented.)

## عدم التمييز وتكافؤ الفرص — Non-discrimination and equal opportunity

من صفحة العقد: **عدم التمييز وتكافؤ الفرص**. المقاول ماياخدش
قرارات تخص تشغيل أفراده أو معاملتهم على أساس صفات شخصية لا
علاقة لها بمتطلبات الشغل الأصيلة، والتشغيل على أساس تكافؤ
الفرص والمعاملة العادلة من غير تمييز في التوظيف والتعيين أو
الأجر والمزايا أو ظروف وشروط الشغل أو الوصول للتدريب أو إسناد
الشغل أو الترقية أو إنهاء الخدمة أو التقاعد أو الإجراءات
التأديبية. الإجراءات الخاصة للحماية أو المساعدة لعلاج تمييز
فات أو للاختيار لشغل معين على أساس متطلباته الأصيلة مش تمييز،
والحماية والمساعدة بتتقدم حسب الحاجة شاملة النساء وذوي
الإعاقة والعمال المهاجرين والأطفال في سن الشغل. كل سجل فحص
قرار واحد: الجانب من قايمة البند والأساس (متطلب أصيل/صفة لا
علاقة لها/إجراء خاص بمجموعته) والنتيجة بيتختاروا صراحة من غير
افتراضي، وقرار مبني على صفة لا علاقة لها بالشغل ومضى بيترفض
مسمّيًا GCC 9.4.18 — يتسجل ما مضاش أو تمييز اتلقى بحالة
إصلاحه، واللي لسه ما اتصلّحش بيتمسّى. تصحيح النتيجة وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض
الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 9.4.18
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Non-discrimination and equal
opportunity**. The Contractor shall not make decisions relating
to the employment or treatment of Contractor's Personnel on the
basis of personal characteristics unrelated to inherent job
requirements; equal opportunity and fair treatment with no
discrimination in recruitment and hiring, compensation, working
conditions and terms, access to training, job assignment,
promotion, termination or retirement, or disciplinary practices,
GCC 9.4.18. Special measures of protection or assistance shall
not be deemed discrimination. Aspect, basis and outcome are
explicit with no default, a proceeded decision on an unrelated
characteristic is refused naming the clause, and unremedied
discrimination is named.)

## الإتمام القطاعي — Sectional completion

من صفحة العقد: **الإتمام القطاعي**. لو الإتمام القطاعي منصوص
عليه في PCC، إشارات GCC للأعمال وتاريخ الإتمام وتاريخ الإتمام
المقصود بتسري على أي قسم من الأعمال، ما عدا إشارات تاريخ
الإتمام وتاريخ الإتمام المقصود للأعمال كلها (GCC 2.2). كل سجل
قسم واحد: اسمه ونطاقه ومرجع PCC اللي منصوص فيه على الإتمام
القطاعي زي ما اتكتبوا من غير نص بيتخترع، وتاريخ الإتمام
المقصود الخاص بالقسم. سجل واقف باسم الأعمال كلها بيترفض
مسمّيًا GCC 2.2، وقسم واقف تاني بنفس الاسم بصيغة هوية بيترفض.
الإتمام مختار صراحة من غير افتراضي: اكتمل بتاريخ إتمامه
ومرجع شهادته مع بعض، أو لسه ما اكتملش من غير خانات وبيتمسّى
مستني تاريخ إتمامه الخاص. المكتمل بيتمسّى في معاده لو تاريخه
في المقصود أو قبله ومتأخر بعدد الأيام بالظبط لو بعده، ومفيش
مبلغ تعويض بيتخترع. تصحيح الإتمام والإلغاء والاسترجاع بسبب
والتاريخ محفوظ، وحماية الأرشيف موصّلة. المصدر: SPD Small
Works سبتمبر 2025 GCC 2.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Sectional completion register: if sectional completion is
specified in the PCC, references to the Works, the Completion
Date and the Intended Completion Date apply to any Section of
the Works other than the whole-Works dates, GCC 2.2; each
section carries its own intended date, explicit completed /
not-yet state, and exact late days with no damages invented.)

## سلامة الطرق — Road safety

المقاول بياخد كل إجراءات السلامة اللازمة عشان يمنع الوقائع
وإصابات أي طرف تالت المرتبطة باستخدام المعدات، لو فيه، على
الطرق العامة أو أي بنية تحتية عامة تانية، وبيتابع وقائع وحوادث
سلامة الطرق عشان يحدد مشاكل السلامة السلبية ويحط وينفذ
الإجراءات اللازمة لحلها (GCC 9.3). كل استخدام معدات بيتسجل في
`/contracts/{id}/road-safety` بمرجعه والمعدات والطريق أو المكان
والأطراف التالتة المعرضة وإجراء السلامة وتاريخ السريان، زي ما
اتكتبت. حالة المتابعة اختيار صريح: اتتابعت بتاريخ ونتيجة، أو
لسه ما اتتابعتش وبيتمسّى كده ومفيش فترة متابعة بتتخترع. وحالة
الواقعة اختيار صريح: مفيش، أو حصلت بصورتها من كلمتي البند
(واقعة أو حادثة) وتاريخها ووصفها، وحالة الحل اختيار صريح:
اتنفذ بتاريخ مش قبل الواقعة وإجرائه، أو لسه ما اتنفذش وبيتمسّى
ضد البند. الإجماليات: الواقفة واللي اتتابعت ولسه والوقائع
ومفيش واقعة واللي اتحلّت ولسه ما اتحلّتش. تصحيح المتابعة والحل
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ، ومرجع مكرر ولو
اختلفت حالة الحروف أو مسافة أو حرف مخفي بيترفض باسمه.
المصدر: SPD Small Works سبتمبر 2025 GCC 9.3
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor shall take all necessary safety measures to avoid
incidents and injuries to any third party associated with the use
of Equipment on public roads or other public infrastructure, and
shall monitor road safety incidents and accidents to identify
negative safety issues and establish and implement necessary
measures to resolve them, GCC 9.3. Monitoring, incident and
resolution states are explicit choices with no defaults; not yet
monitored and not yet implemented are named and no interval is
invented.)

## استفسارات التفسير — Interpretation queries

من صفحة العقد: **استفسارات التفسير**. في تفسير الشروط العامة:
صيغة الجنس تشمل كل الأجناس، والمفرد يشمل الجمع والجمع يشمل
المفرد، والعناوين مالها دلالة، والكلمات بمعناها العادي بلغة
العقد ما لم تكن معرّفة صراحة، ومدير المشروع بيصدر تعليمات
توضّح الاستفسارات عن الشروط دي. كل سجل استفسار واحد: البند أو
الكلمة محل الاستفسار ونصه ومين سأل وتاريخه بيتكتبوا زي ما هم،
وأساس التفسير بيتختار صراحة من قواعد البند نفسه (جنس، مفرد
وجمع، عنوان، معنى عادي، مصطلح معرّف) من غير افتراضي. حالة
التعليمات صريحة (أصدرها مدير المشروع بتاريخ مش قبل تاريخ
الاستفسار ونصها ومرجعها زي ما اتكتبوا، أو لسه ما أصدرهاش
ومسمّاة في انتظار تعليماته الموضّحة ومفيش فترة مخترعة).
تصحيح حالة التعليمات وإلغاء واسترجاع بسبب مكتوب والتاريخ
محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 2.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Interpretation queries**. Words
indicating one gender include all genders, the singular includes
the plural and the plural includes the singular, headings have no
significance, words have their normal meaning under the language
of the Contract unless specifically defined, and the Project
Manager shall provide instructions clarifying queries about these
GCC, GCC 2.1. Basis is explicit with no default; not yet
instructed is named awaiting the clarifying instruction with no
interval invented.)
## تكاليف كان ممكن تتجنب — Avoidable costs

من صفحة العقد: **تكاليف كان ممكن تتجنب**. المقاول مالوش حق في
دفع إضافي عن تكاليف كان ممكن تتجنب لو كان ادّى إنذار مبكر.
كل سجل مطالبة دفع إضافي واحدة: التغيير أو التكلفة بتتكتب زي
ما هي، والمبلغ المطالب بيه Decimal موجب بعملة مسماة ومفيش
مبلغ أو عملة بيتخترعوا. حالة الإنذار المبكر صريحة من غير
افتراضي: اتعطى بتاريخه ومرجعه زي ما اتكتبوا، أو ما اتعطاش
من غير خانات. والتقييم صريح: كان ممكن تتجنب بالمبلغ المقيّم
(موجب ومش فوق المطالب بيه وإلا بيترفض مسمّيًا GCC 42.5
والمبلغين ومفيش حاجة بتتسجل) وتاريخ تقييم مش قبل المطالبة
ومرجعه، وبيتمسّى مالوش حق في المبلغ ده ضد البند والباقي
بيظهر؛ أو ما كانش ممكن تتجنب بتاريخ ومرجع ومن غير مبلغ؛ أو
لسه ما اتقيّمتش من غير خانات وبتتمسّى مستنية التقييم،
والبند مافيهوش مدة للتقييم ومفيش مدة بتتخترع. الإجماليات
لكل عملة لوحدها (مطالب بيه، مش من حقه، باقي) ومابتتخلطش.
تصحيح الإنذار والتقييم وإلغاء واسترجاع بسبب مكتوب والتاريخ
محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 42.5
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Avoidable costs**. The Contractor
shall not be entitled to additional payment for costs that
could have been avoided by giving early warning, GCC 42.5.
Avoidable is named not entitled to the assessed amount with
the remainder shown; not yet assessed is named awaiting
assessment and no period is invented.)

## مقترحات التعجيل — Acceleration proposals

من صفحة العقد: **مقترحات التعجيل**. لما صاحب العمل عايز
المقاول يخلّص قبل تاريخ الإنجاز المقصود، مدير المشروع بيطلب
من المقاول مقترحات مسعّرة للتعجيل اللازم؛ ولو صاحب العمل
قبلها، تاريخ الإنجاز المقصود بيتعدّل وبيتأكد من الطرفين
(GCC 32.1)، والمقترحات المسعّرة المقبولة بتدخل في سعر العقد
وتُعامل كتغيير (GCC 32.2). كل سجل مقترح مسعّر واحد: المرجع
والنطاق زي ما اتكتبوا، وتاريخ المقترح، والمبلغ المسعّر
Decimal موجب بعملة مسماة ومفيش مبلغ أو عملة بيتخترعوا،
وتاريخ الإنهاء المبكر المقترح مش قبل تاريخ المقترح. حالة
القرار صريحة من غير افتراضي: اتقبل بتاريخ قبول مش قبل
المقترح ومرجعه ومرجع التغيير اللي بيُعامل بيه وبيتمسّى داخل
في سعر العقد ضد GCC 32.2؛ أو ما اتقبلش بتاريخ ومرجع ومن غير
مرجع تغيير؛ أو لسه ما اتقررش من غير خانات وبيتمسّى مستني
قبول صاحب العمل ضد GCC 32.1، والبند مافيهوش مدة للقرار
ومفيش مدة بتتخترع. الإجماليات لكل عملة لوحدها (مسعّر، داخل
في سعر العقد) ومابتتخلطش. تصحيح القرار وإلغاء واسترجاع بسبب
مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح
والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 32.1-32.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Acceleration proposals**. If the
Contractor's priced proposals for an acceleration are accepted
by the Employer, they are incorporated in the Contract Price
and treated as a Variation, GCC 32.2. Not yet decided is named
awaiting the Employer's acceptance and no period is invented.)

## استبدال المحتجز بضمان — Retention guarantee substitution

من صفحة العقد: **استبدال المحتجز بضمان**. المقاول يقدر يستبدل
مبلغ الاحتجاز بضمان بنكي عند الطلب (on demand). كل سجل مبلغ
احتجاز واحد: المبلغ Decimal موجب بعملة مسماة ومفيش مبلغ أو
عملة بيتخترعوا. حالة الاستبدال صريحة من غير افتراضي: اتستبدل
بمرجع الضمان والبنك زي ما اتكتبوا ومبلغ الضمان وتاريخه اللي
مش قبل تاريخ السجل، ولو الضمان أقل من المحتجز الباقي غير
المغطى بيتمسّى ولو أكبر الزيادة بتتمسّى، والبند ما قالش مبلغ
مساوي فمفيش رفض؛ أو لسه من غير خانات ضمان وبيتمسّى المحتجز
لسه محتجَز ويقدر يستبدل ضد GCC 50.2 ومفيش فترة بتتخترع.
تصحيح وإلغاء واسترجاع بسبب والتاريخ محفوظ، والإجماليات لكل
عملة لوحدها ومابتتخلطش.
المصدر: World Bank SPD Small Works GCC 50.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor may substitute retention money with an
"on demand" Bank guarantee, GCC 50.2.)

## بنود من غير سعر — Unpriced items

من صفحة العقد: **بنود من غير سعر**. بنود الشغل اللي مفيش سعر
أو تمن مدخل ليها صاحب الشغل مش هيدفع تمنها، وبتعتبر متغطية
بأسعار وأثمان تانية في العقد. كل سجل بند واحد اتطالب بيه في
الشهر: البند بيتكتب زي ما هو، والمبلغ المطالب بيه Decimal
موجب بعملة مسماة ومفيش مبلغ أو عملة بيتخترعوا. حالة السعر
صريحة من غير افتراضي: مفيش سعر مدخل من غير مرجع سعر وبيتمسّى
مش هيتدفع ومتغطي بأسعار تانية ضد GCC 45.4 ومبلغه بيتحسب مش
مدفوع لكل عملة؛ أو سعر مدخل بمرجعه زي ما اتكتب وبيتمسّى بره
حاجز البند، والبرنامج بيسجل مرجع السعر المدخل ومش بيدفع
البند. الإجماليات لكل عملة لوحدها (مطالب بيه، مش هيتدفع)
ومابتتخلطش. تصحيح حالة السعر وإلغاء واسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح
والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 45.4
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Unpriced items**. Items of the Works
for which no rate or price has been entered shall not be paid
for by the Employer and shall be deemed covered by other rates
and prices in the Contract, GCC 45.4. No-rate amounts are
counted shall-not-be-paid per currency; a rate entered is
named outside the bar and is recorded, not paid here.)
## تفصيل تكلفة الأسعار — Rate cost breakdowns

من صفحة العقد: **تفصيل تكلفة الأسعار**. لو مدير المشروع طلب،
المقاول يقدّم له تفصيل تكلفة مفصّل لأي سعر في جدول الكميات.
كل سجل طلب واحد لسعر بند واحد: البند بيتكتب زي ما هو، والسعر
مبلغ Decimal موجب بعملة مسماة ومفيش سعر أو عملة بيتخترعوا.
حالة التفصيل صريحة من غير افتراضي: اتقدّم بتاريخ مش قبل الطلب
ومكوّنات عمالة وخامات ومعدات وأخرى كلها مكتوبة صراحة (الصفر
بيتكتب صفر ومابيتخمّنش) ومفيش مكوّن سالب، والمكوّنات لازم
تجمع للسعر بالظبط وإلا بيترفض مسمّيًا GCC 41.2 والمجموعين
ومفيش حاجة بتتسجل؛ أو لسه ما اتقدّمش من غير تاريخ ولا
مكوّنات وبيتمسّى مستني التفصيل ضد البند، والبند مافيهوش مدة
للتقديم ومفيش مدة بتتخترع. إجماليات الأسعار لكل عملة لوحدها
ومابتتخلطش. تصحيح الحالة وإلغاء واسترجاع بسبب مكتوب والتاريخ
محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 41.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Rate cost breakdowns**. If requested
by the Project Manager, the Contractor shall provide the Project
Manager with a detailed cost breakdown of any rate in the Bill
of Quantities, GCC 41.2. The components must add up exactly to
the rate; not yet provided is named against the clause and no
period is invented.)
## تسعيرات التغييرات — Variation quotations

من صفحة العقد: **تسعيرات التغييرات**. المقاول يقدّم لمدير
المشروع تسعيرة لتنفيذ التغيير لما يطلبها، مع معلومات مخاطر
وآثار البيئة والمجتمع (ES) بتاعة التغيير وأي مستندات إضافية
منصوص عليها في PCC، والتسعيرة تتقدم خلال سبع أيام من الطلب
أو أي مدة أطول يحددها مدير المشروع وقبل ما التغيير يتطلب،
ومدير المشروع بيقيّمها. كل سجل طلب تسعيرة واحد: التغيير
وتاريخ الطلب بيتكتبوا زي ما هم، وأساس المدة بيتختار صراحة
من غير افتراضي (سبع أيام من غير مدة مكتوبة، أو مدة أطول
حددها مدير المشروع بالأيام ولازم تبقى أكتر من سبعة وآخر
المعاد بيتحسب من تاريخ الطلب)، وحالة التسعيرة صريحة (اتقدمت
بتاريخها ومبلغ Decimal موجب بعملة مسماة ومخاطر ES وحالة
مستندات PCC صريحة، أو لسه ما اتقدمتش من غير أي خانات
وبتتمسّى مستنية لحد آخر معادها ضد GCC 42.2، واللي اتقدمت
بعد المعاد بتتمسّى متأخرة بعدد الأيام بالظبط)، وحالة التقييم
صريحة مع التسعيرة المتقدمة بس (اتقيّمت بتاريخها ومرجعها، أو
لسه مستنية تقييم مدير المشروع). تصحيح الحالات وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض
الإنشاء والتصحيح والإلغاء، والمبالغ بتتجمع بالعملة ومابتتخلطش.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 42.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Variation quotations**. The Contractor
shall provide the Project Manager with a quotation for carrying
out the Variation when requested, plus ES risks and impacts
information and any additional documents specified in the PCC,
within seven days of the request or any longer period stated by
the Project Manager, who shall assess it, GCC 42.2. The period
basis and states are explicit with no default, not yet provided
is named awaiting by its deadline, and amounts total per
currency, never mixed.)

## أوامر التغيير في البرنامج المحدّث — Variations in updated Program

من صفحة العقد: **أوامر التغيير في البرنامج المحدّث**. كل أوامر
التغيير لازم تتضمّن في البرامج المحدّثة اللي بيطلعها المقاول.
كل سجل أمر تغيير واحد: الأمر وتاريخ أمره بيتكتبوا زي ما هم،
وحالة التضمين صريحة من غير افتراضي (اتضمّن بمرجع البرنامج
المحدّث وتاريخه اللي مش قبل تاريخ الأمر زي ما اتكتبوا، أو لسه
ما اتضمّنش ومسمّى ضد البند ومفيش فترة مخترعة لأن البند ما
قالش فترة). تصحيح حالة التضمين وإلغاء واسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 42.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Variations in updated Program**. All
Variations shall be included in updated Programs produced by the
Contractor, GCC 42.1. Inclusion state is explicit with no
default; not yet included is named against the clause with no
interval invented.)

## أساس أسعار التغييرات — Variation rate basis

من صفحة العقد: **أساس أسعار التغييرات**. لو شغل التغيير مطابق
لوصف بند في المقايسة، وفي رأي مدير المشروع الكمية فوق حد
البند 41.1 أو التوقيت مش بيغيّروا تكلفة الوحدة، سعر المقايسة
هو اللي بيتحسب بيه قيمة التغيير. ولو تكلفة الوحدة بتتغير، أو
طبيعة الشغل أو توقيته مش مطابقين لبنود المقايسة، التسعيرة
بتبقى بأسعار جديدة للبنود المعنية. كل سجل قرار سعر تغيير
واحد: الأساس بيتختار صراحة من غير افتراضي (سعر مقايسة ببنده
ورأي مدير المشروع زي ما اتكتبوا، أو أسعار جديدة بسببها
الصريح ومرجع تسعيرتها)، والكمية والسعر أرقام موجبة بعملة
مسماة والقيمة كمية في سعر والإجماليات لكل عملة لوحدها
ومابتتخلطش. تصحيح الأساس وإلغاء واسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح
والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 42.6
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Variation rate basis**. If the
Variation work corresponds to a BOQ item description and, in the
Project Manager's opinion, quantity above the GCC 41.1 limit or
timing do not change unit cost, the BOQ rate values the
Variation; if unit cost changes, or nature or timing do not
correspond with BOQ items, the quotation is in new rates for the
relevant items, GCC 42.6. Basis is explicit with no default;
quantity and rate are positive Decimals in a named currency and
totals are per currency, never mixed.)
## تحليل سعر التغيير — Variation rate build-up

على نفس شاشة **أساس أسعار التغييرات**، كل قرار سعر يقدر يحمل
تحليل سعره: مكونات عمالة ومواد ومعدات المهندس بيكتبها بنفسه —
النوع بيتختار صراحة، والوصف، والكمية اللي وحدة الشغل بتستهلكها
ووحدتها وسعر وحدتها — ومبلغ المكون كمية في سعر وحدة بـDecimal.
سعر التحليل مجموع المكونات الواقفة متقسم بالنوع، والفرق بين
السعر المسعّر وسعر التحليل بيتمسّى على الشاشة وفي تصدير CSV
ومش بيتصفّر ولا بيتدفن. مفيش كمية أو سعر مكون أو نسبة مصاريف
أو ربح مخترعة أو افتراضية؛ الفارغ وغير الموجب والنوع المجهول
بيترفضوا بالاسم ومفيش حاجة بتتسجل، ونفس النوع والوصف مرتين
واقفين على نفس القرار بيترفض. تصحيح المكون وإلغاؤه واسترجاعه
بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض الإضافة
والتصحيح والإلغاء.
المصدر: قاعدة التسعيرة بأسعار جديدة World Bank SPD Small Works
سبتمبر 2025 GCC 42.6
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>);
مكونات التحليل وأسعارها من المستخدم، مالهمش مصدر منشور.
(On the **Variation rate basis** screen each rate decision can
carry its build-up: labour, material and plant components the
engineer enters — kind chosen explicitly, description, quantity
per unit of the work, its unit and unit rate — amount is quantity
times unit rate in Decimal. The build-up rate is the sum of
standing components split by kind, and the difference from the
quoted rate is named on screen and in the CSV export, never
zeroed or hidden. No component quantity, price, overhead or
profit percent is invented or defaulted, GCC 42.6.)

## قرارات التغييرات — Variation decisions

من صفحة العقد: **قرارات التغييرات**. لو تسعيرة المقاول غير
معقولة، مدير المشروع يقدر يطلب التغيير ويغيّر سعر العقد على
أساس توقّعه هو لآثار التغيير على تكاليف المقاول (GCC 42.3).
ولو مدير المشروع قرر إن استعجال تغيير الشغل هيمنع تقديم
تسعيرة ودراستها من غير تأخير الشغل، مفيش تسعيرة تتقدم
والتغيير يتعامل كحدث تعويض Compensation Event (GCC 42.4).
كل سجل قرار تغيير واحد: التغيير وتاريخ القرار بيتكتبوا زي
ما هم، والمسار بيتختار صراحة من غير افتراضي (تسعيرة غير
معقولة بمرجعها ومبلغ Decimal موجب بعملة مسماة وحالة أمر
صريحة: اتطلب بمرجع وتاريخ وتغيّر توقّع Decimal غير صفري
بنفس العملة وأساسه مكتوب، أو لسه ما اتطلبش من غير خانات
وبيتمسّى ضد GCC 42.3؛ أو مستعجل من غير تسعيرة بسبب
الاستعجال مكتوب ومن غير أي خانات تسعيرة أو أمر أو توقّع
وبيتمسّى معامَل كحدث تعويض وحالة تسجيله صريحة بمرجعها أو
لسه ما اتسجلش وبيتمسّى ضد GCC 42.4). تصحيح المسار وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض
الإنشاء والتصحيح والإلغاء، ومبالغ التسعيرات وتغيّرات التوقّع
بتتجمع بالعملة منفصلين ومابتتخلطش.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 42.3-42.4
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Variation decisions**. If the
Contractor's quotation is unreasonable, the Project Manager
may order the Variation and make a change to the Contract
Price based on his own forecast of the effects of the
Variation on the Contractor's costs, GCC 42.3; if urgency
would prevent a quotation being given and considered without
delaying the work, no quotation shall be given and the
Variation shall be treated as a Compensation Event, GCC 42.4.
The path and states are explicit with no default, not ordered
and not yet recorded are named against their clause, and
quotation and forecast amounts total per currency, separate,
never mixed.)
## تصحيح غرامات التأخير المدفوعة زيادة — Liquidated damages overpayments

من صفحة العقد: **تصحيح غرامات التأخير المدفوعة زيادة**. لو
تاريخ الإتمام المقصود اتمد بعد ما غرامات التأخير اتدفعت، مدير
المشروع بيصحح أي مبلغ مدفوع زيادة بتعديل شهادة الدفع الجاية،
والمقاول بياخد فايدة على المبلغ الزيادة من تاريخ الدفع لتاريخ
الرد بأسعار البند 45.1 (GCC 51.2). كل سجل مبلغ زيادة واحد:
مرجع المد وتاريخه اللي مش قبل تاريخ دفع الغرامات والمبلغ
Decimal موجب بعملة مسماة بيتكتبوا زي ما هم ومفيش حاجة
بتتخترع. حالة التصحيح صريحة من غير افتراضي: اتصححت بمرجع
الشهادة وتاريخ الرد اللي مش قبل تاريخ المد ونسبة الفايدة زي
ما اتكتبت (الصفر بيتكتب صفر ومش بيتخمّن) وأساس الأيام مختار
صراحة 365 أو 360، والفايدة = المبلغ × النسبة/100 × أيام من
الدفع للرد / الأساس، Decimal وبتتقرب نص لفوق لخانتين؛ أو لسه
ما اتصححتش من غير أي خانات وبتتمسّى مستنية التصحيح في شهادة
الدفع الجاية مع الفايدة ضد البند. الإجماليات لكل عملة لوحدها
(المدفوع زيادة، الفايدة، المستحق المصحح) والعملات مش
بتتخلط. تصحيح الحالة وإلغاء واسترجاع بسبب مكتوب والتاريخ
محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 51.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Liquidated damages overpayments**.
Extension after liquidated damages paid: the overpayment is
corrected in the next payment certificate with interest from
payment to repayment at GCC 45.1 rates, GCC 51.2; correction
state, typed rate and day basis are explicit, totals per
currency.)
## طلبات شهادة الإتمام — Completion certificate requests

من صفحة العقد: **طلبات شهادة الإتمام**. المقاول بيطلب من مدير
المشروع يصدر شهادة إتمام الأعمال، ومدير المشروع بيصدرها لما
يقرر إن الأعمال كلها اكتملت. كل سجل طلب واحد: النطاق وتاريخ
الطلب بيتكتبوا زي ما هم، وحالة القرار صريحة من غير افتراضي
(صدرت بمرجع الشهادة وتاريخها اللي مش قبل تاريخ الطلب وعدد
الأيام من الطلب بيتحسب، أو لسه ما صدرتش ومسمّاة في انتظار
قرار مدير المشروع إن الأعمال كلها اكتملت ومفيش فترة مخترعة
لأن البند ما قالش فترة). تصحيح حالة القرار وإلغاء واسترجاع
بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء
والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 57.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Completion certificate requests**.
The Contractor shall request the Project Manager to issue a
Certificate of Completion of the Works, and the Project
Manager shall do so upon deciding that the whole of the Works
is completed, GCC 57.1. Decision state is explicit with no
default; not yet issued is named awaiting that decision with
no interval invented.)

## تقديمات الحساب الختامي — Final account submissions

من صفحة العقد: **الحساب الختامي**. المقاول بيقدم لمدير
المشروع حساب مفصّل بإجمالي المبلغ اللي شايفه مستحق تحت
العقد قبل نهاية فترة ضمان العيوب، ومدير المشروع بيصدر
شهادة فترة العيوب ويعتمد أي دفع نهائي مستحق خلال 56 يوم من
استلام الحساب لو الحساب صح وكامل؛ ولو مش كده بيصدر خلال
56 يوم جدول بيحدد نطاق التصحيحات أو الإضافات اللازمة؛ ولو
الحساب الختامي لسه مش مرضي بعد إعادة تقديمه، مدير المشروع
بيقرر المبلغ المستحق ويصدر شهادة دفع (GCC 59.1). كل سجل
تقديم حساب ختامي واحد: المرجع وتاريخ التقديم ونهاية فترة
ضمان العيوب وإجمالي المطالب بيه Decimal غير سالب بعملة
مسماة بيتكتبوا زي ما هم (الصفر بيتكتب صفر)، والتقديم في
نهاية الفترة أو بعدها بيتمسّى متأخر ضد البند ومابيترفضش.
حالة الرد بتتختار صراحة من غير افتراضي: منتظرة من غير خانات
رد ومهلة الـ56 يوم محسوبة من تاريخ التقديم ومسّماة؛ أو
صحيحة وكاملة واتعتمدت بتاريخ الرد ومرجع شهادة فترة العيوب
والمبلغ النهائي Decimal غير سالب بنفس العملة؛ أو جدول
تصحيحات صدر بتاريخه ومرجعه ونطاق التصحيحات أو الإضافات
مكتوب ومن غير مبلغ نهائي؛ أو لسه مش مرضية بعد إعادة
التقديم فمدير المشروع قرر بتاريخ إعادة التقديم وتاريخ
القرار اللي مش قبله والمبلغ المقرر ومرجع شهادة الدفع.
الرد بعد مهلة الـ56 يوم بيتمسّى متأخر بالأيام بالظبط،
وخانات حالة تانية بتترفض. تصحيح حالة الرد وإلغاء واسترجاع
بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء
والتصحيح والإلغاء، والمطالب بيه والنهائي بيتجمعوا بالعملة
منفصلين ومابيختلطوش.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 59.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Final account submissions**. The
Contractor supplies a detailed account of the total amount he
considers payable before the end of the Defects Liability
Period; the Project Manager issues a Defects Liability
Certificate and certifies any final payment due within 56
days if the account is correct and complete, or issues within
56 days a schedule of the corrections or additions necessary;
if still unsatisfactory after resubmission, the Project
Manager decides the amount payable and issues a payment
certificate, GCC 59.1. The response state is explicit with
no default, late submission and late response are named
against the clause by exact days, and claimed and final
amounts total per currency, separate, never mixed.)

## تعديلات شروط التأمين — Insurance alterations

من صفحة العقد: **تعديلات شروط التأمين**. تعديلات شروط أي تأمين
ما تتعملش من غير اعتماد مدير المشروع (GCC 13.3). كل سجل تعديل
واحد مقترح: مرجع البوليصة والتعديل وتاريخه بيتكتبوا زي ما هما
ومفيش حاجة بتتخترع. حالة الاعتماد صريحة من غير افتراضي:
اعتمدها مدير المشروع بمرجع الاعتماد وتاريخه اللي مش قبل تاريخ
التعديل وبتتمسّى التعديل يتعمل؛ أو ما اعتمدهاش بمرجع القرار
وتاريخه وبتتمسّى التعديل ما يتعملش؛ أو لسه ما اتعتمدتش من غير
أي خانات وبتتمسّى مستنية اعتماد مدير المشروع والتعديل ما
يتعملش لسه ضد البند، والبند ما قالش فترة للاعتماد فمفيش فترة
بتتخترع. تصحيح الحالة وإلغاء واسترجاع بسبب مكتوب والتاريخ
محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 13.3
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Insurance alterations**. Alterations
to the terms of an insurance shall not be made without the
approval of the Project Manager, GCC 13.3; approval state is
explicit, no approval period is invented.)

## سقف تعديل الفئات — Rate adjustment cap

من صفحة العقد: **سقف تعديل الفئات**. مدير المشروع ما يعدّلش
الفئات بسبب تغيير الكميات لو ده هيزوّد سعر العقد الأولي أكتر
من 15%، إلا بموافقة مسبقة من صاحب العمل. كل سجل تعديل واحد:
البند وتاريخ التعديل بيتكتبوا زي ما هم، وسعر العقد الأولي
وسعر العقد بعد التعديل Decimal موجب بعملة مسماة ونسبة التجاوز
بتتحسب بالظبط، وحالة موافقة صاحب العمل صريحة من غير افتراضي
(موافقة مسبقة بمرجعها وتاريخها اللي مش بعد تاريخ التعديل، أو
مش موافق بمرجع القرار وتاريخه، أو لسه من غير خانات). اللي
تجاوزه 15% أو أقل مسمّى جوه السقف، واللي فوق 15% بموافقة
مسبقة مسمّى مسموح بيها، واللي فوقها من غيرها مسمّى ما
يتعدّلش إلا بموافقة مسبقة. تصحيح حالة الموافقة وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض
الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 GCC 41.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Rate adjustment cap**. The Project
Manager shall not adjust rates from changes in quantities if
thereby the Initial Contract Price is exceeded by more than
15 percent, except with the prior approval of the Employer,
GCC 41.1. Excess percent is computed exactly; approval state
is explicit with no default.)

## أنشطة المناطق — Area activities

من صفحة العقد: **أنشطة المناطق**. تقارير التقدم بتحدد
الأنشطة الرئيسية اللي اتعملت في كل منطقة في فترة التقرير
وأبرز حماية البيئة والمجتمع (إزالة الأرض، تحديد الحدود،
إنقاذ التربة السطحية، إدارة المرور، تخطيط إيقاف التشغيل
وتنفيذه) (Appendix B(d)(ii)). كل سجل منطقة واحدة في فترة
تقرير واحدة: المرجع والمنطقة وفترة التقرير بيتكتبوا زي ما
هما ومفيش حاجة بتتخترع. حالة الأنشطة صريحة من غير
افتراضي: أنشطة رئيسية بأنشطتها وأبرز الحماية زي ما اتكتبوا
— أمثلة المصدر أمثلة، مفيش قائمة مقفولة بتتخترع؛ أو مفيش
أنشطة رئيسية في المنطقة في فترة التقرير من غير أي نص
أنشطة أو حماية وبيتمسّى كده. تصحيح حالة الأنشطة وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض
الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(d)(ii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Area activities**. Progress
reports identify major activities undertaken in each area
in the reporting period and highlights of environmental
and social protection, Appendix B(d)(ii); activity state
is explicit, no closed list is invented.)

## التفاعلات مع الجهات الرقابية — Regulator interactions

من صفحة العقد: **التفاعلات مع الجهات الرقابية**. تقارير التقدم
بتشمل التفاعلات مع الجهات الرقابية: الجهة والتواريخ والموضوعات
والنتائج، ولو مفيش تفاعلات يتبلّغ بالنفي (Appendix B(c)). كل
سجل فترة تقرير واحدة: المرجع وفترة التقرير بيتكتبوا زي ما هما
ومفيش حاجة بتتخترع. حالة التفاعل صريحة من غير افتراضي: تفاعل
بجهته وتاريخه وموضوعه وحالة نتيجة صريحة — مسجلة بنتيجتها زي ما
اتكتبت، أو لسه مفيش نتيجة وبتتمسّى مستنية النتيجة والملحق ما
قالش فترة فمفيش فترة بتتخترع؛ أو نفي من غير أي خانات جهة أو
تاريخ أو موضوع أو نتيجة وبيتمسّى النفي المتبلّغ عن الفترة زي
ما الملحق بيطلب. تصحيح حالة النتيجة وإلغاء واسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح
والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(c)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Regulator interactions**. Progress
reports identify agency, dates, subjects and outcomes of
interactions with regulators, and report the negative if
none, Appendix B(c); interaction and outcome states are
explicit, no period is invented.)
## تصاريح العمل — Work permits

من صفحة العقد: **تصاريح العمل**. تقارير التقدم بتشمل حالة كل
التصاريح والاتفاقات: تصاريح العمل عددها المطلوب وعددها المستلم
والإجراءات المتاخدة للي لسه ما اتستلمش (Appendix B(d)(i)). كل
سجل فترة تقرير واحدة: المرجع وفترة التقرير بيتكتبوا زي ما هما،
والعدد المطلوب والعدد المستلم أعداد صحيحة زي ما اتكتبت (المطلوب
واحد على الأقل والمستلم من صفر للمطلوب، والمستلم فوق المطلوب
بيترفض بالاسم)، واللي لسه ما اتستلمش بيتحسب المطلوب ناقص
المستلم ومفيش حاجة بتتخترع. حالة الإجراءات صريحة من غير
افتراضي: اتاخدت إجراءات بنصها وبتقف بس طول ما فيه تصاريح لسه؛
أو الإجراءات لسه ما اتسجلتش من غير نص وبتتمسّى كده ضد البند
والبند ما قالش فترة فمفيش فترة بتتخترع؛ أو كل المطلوب اتستلم
من غير نص وبتقف بس لما اللي لسه صفر. تصحيح المستلم والإجراءات
وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف
بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(d)(i)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Work permits**. Progress reports
include the status of all permits and agreements: work permits
— number required, number received, actions taken for those
not received, Appendix B(d)(i); actions state is explicit and
no period is invented.)
## تصاريح وموافقات المناطق — Area permits and consents

من صفحة العقد: **تصاريح وموافقات المناطق**. تقارير التقدم
بتعدد المناطق والمنشآت اللي محتاجة تصاريح (المحاجر ومصانع
الأسفلت والخرسانة)، وتواريخ التقديم والإصدار (وإجراءات
المتابعة لو ما صدرش)، وتواريخ التقديم للمهندس المقيم، وحالة
المنطقة (Appendix B(d)(ii)). كل سجل تصريح منطقة واحدة:
المنطقة والتصريح المطلوب وتاريخ التقديم وحالة المنطقة
بيتكتبوا زي ما هما ومفيش حاجة بتتخترع. حالة الإصدار صريحة من
غير افتراضي: صدر بتاريخ إصداره اللي مش قبل التقديم وتاريخ
تقديمه للمهندس المقيم لو اتقدم، ولو الخانة فاضية بيتمسّى لسه
ما اتقدمش ومفيش تاريخ بيتخترع؛ أو لسه ما صدرش بإجراءات
المتابعة ومن غير أي تواريخ إصدار أو تقديم. تصحيح حالة
الإصدار وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد
المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(d)(ii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Area permits and consents**.
Progress reports list areas/facilities with permits required
(quarries, asphalt and batch plants), dates of application,
dates issued — actions to follow up if not issued — dates
submitted to the resident engineer and the status of the
area, Appendix B(d)(ii); issued state is explicit with no
default.)

## اتفاقيات ملاك الأرض — Landowner agreements

من صفحة العقد: **اتفاقيات ملاك الأرض**. تقارير التقدم بتسرد
المناطق اللي محتاجة اتفاقيات ملاك أرض (مناطق الاقتراض والردم
ومواقع المعسكر)، وتواريخ الاتفاقيات، وتواريخ تقديمها للمهندس
المقيم أو ما يعادله (Appendix B(d)(ii)). كل سجل منطقة واحدة:
المرجع والمنطقة ونوعها بيتكتبوا زي ما هما ومفيش حاجة بتتخترع.
حالة الاتفاق صريحة من غير افتراضي: اتعمل بتاريخه وتاريخ
تقديمه للمهندس المقيم اختياري — الفاضي بيتمسّى لسه ما اتقدمش
ومفيش تاريخ بيتخترع، والتقديم قبل الاتفاق بيترفض؛ أو لسه ما
اتعملش من غير أي تواريخ وبيتمسّى اتفاق ملاك الأرض لسه ما
اتعملش والملحق ما قالش فترة فمفيش فترة بتتخترع. تصحيح حالة
الاتفاق وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد
المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(d)(ii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Landowner agreements**. Progress
reports list areas with landowner agreements required —
borrow and spoil areas, camp sites — dates of agreements and
dates submitted to the resident engineer, Appendix B(d)(ii);
agreement state is explicit, no period is invented.)

## نقل وتعويض المحاجر — Quarry relocation and compensation

من صفحة العقد: **نقل وتعويض المحاجر**. للمحاجر، تقارير التقدم
بتشمل حالة النقل والتعويض: اكتمل، أو تفاصيل الأنشطة والحالة
الحالية في فترة التقرير (Appendix B(d)(ii)). كل سجل محجر واحد
في فترة تقرير واحدة: المرجع والمحجر وفترة التقرير بيتكتبوا زي
ما هما ومفيش حاجة بتتخترع. حالة النقل والتعويض صريحة من غير
افتراضي: اكتمل من غير نص تفاصيل وبيتمسّى اكتمل النقل
والتعويض؛ أو لسه ما اكتملش بتفاصيل الأنشطة والحالة الحالية في
فترة التقرير زي ما اتكتبت وبيتمسّى لسه ما اكتملش ضد البند
والبند ما قالش فترة فمفيش فترة بتتخترع. تصحيح الحالة وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض
الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(d)(ii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Quarry relocation and
compensation**. For quarries, progress reports give the status
of relocation and compensation: completed, or details of
activities and current status in the reporting period,
Appendix B(d)(ii); state is explicit and no period is
invented.)

## إشراف مسؤول السلامة — Safety officer supervision

من صفحة العقد: **إشراف مسؤول السلامة**. تقارير التقدم بتشمل
الإشراف على الصحة والسلامة: مسؤول السلامة — عدد أيام الشغل،
وعدد التفتيشات الكاملة والجزئية، والتقارير لإدارة
الإنشاء/المشروع (Appendix B(e)(i)). كل سجل مسؤول سلامة واحد في
فترة تقرير واحدة: المرجع ومسؤول السلامة وفترة التقرير بيتكتبوا
زي ما هما، والأيام والتفتيشات أعداد كاملة زي ما اتكتبت (الصفر
مسموح، والسالب وغير الكامل بيترفض بالاسم) ومفيش حاجة بتتخترع.
حالة التقارير صريحة من غير افتراضي: اتبلّغت بالتقارير لإدارة
الإنشاء/المشروع زي ما اتكتبت؛ أو لسه ما اتسجلتش من غير نص
وبيتمسّى كده ضد البند والبند ما قالش فترة فمفيش فترة بتتخترع.
تصحيح الأعداد والحالة وإلغاء واسترجاع بسبب مكتوب والتاريخ
محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(e)(i)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Safety officer supervision**.
Progress reports include health and safety supervision:
safety officer — number days worked, number of full
inspections and partial inspections, reports to
construction/project management, Appendix B(e)(i); reports
state is explicit with no default and no period is
invented.)
## العمال وPPE والمخالفات — Workers, PPE and violations

من صفحة العقد: **العمال وPPE والمخالفات**. الإشراف على الصحة
والسلامة في تقارير التقدم: عدد العمال وساعات العمل ومقياس
استخدام PPE (نسبة العمال بـPPE كاملة وجزئية وغيره) ومخالفات
العمال الملاحظة حسب نوع المخالفة (PPE أو غيره) والتحذيرات
والتحذيرات المتكررة وإجراءات المتابعة المتاخدة إن وجدت
(Appendix B(e)(ii)). كل سجل فترة تقرير واحدة: المرجع وفترة
التقرير بيتكتبوا زي ما هما، وعدد العمال واحد على الأقل وساعات
العمل من صفر، ونسبتا PPE الكاملة والجزئية كل واحدة من صفر
لمية ومجموعهما فوق مية بيترفض بالاسم، ونسبة اللي من غير PPE
كاملة ولا جزئية بتتحسب مية ناقص النسبتين ومفيش حاجة بتتخترع.
حالة المخالفات صريحة من غير افتراضي: اتلاحظت بأنواعها زي ما
اتكتبت، أو مفيش مخالفات من غير نص. التحذيرات المتكررة فوق
التحذيرات بتترفض بالاسم. حالة المتابعة صريحة: اتاخدت بنصها
وبتقف بس طول ما فيه تحذيرات؛ أو لسه ما اتسجلتش من غير نص
وبتتمسّى كده ضد البند والبند ما قالش فترة فمفيش فترة بتتخترع؛
أو مفيش متابعة تتاخد من غير نص وبتقف بس لما مفيش تحذيرات.
نسب PPE ما بتتجمعش عبر الفترات. تصحيح المقياس وإلغاء واسترجاع
بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء
والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(e)(ii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Workers, PPE and violations**.
Health and safety supervision: number of workers, work hours,
metric of PPE use (percentage of workers with full personal
protection equipment (PPE), partial, etc.), worker violations
observed (by type of violation, PPE or otherwise), warnings
given, repeat warnings given, follow-up actions taken (if
any), Appendix B(e)(ii); violations and follow-up states are
explicit, PPE percentages are not summed across periods.)
## فحص سكن العمال — Worker accommodation inspection

من صفحة العقد: **فحص سكن العمال**. لسكن العمال، تقارير التقدم
بتشمل تاريخ آخر فحص وأبرز الفحص بما فيه حالة مطابقة السكن
للقانون الوطني والمحلي والممارسة الجيدة، بما فيها الصرف الصحي
والمساحة وغيرها (Appendix B(f)(ii)). كل سجل سكن واحد في فترة
تقرير واحدة: المرجع والسكن وفترة التقرير بيتكتبوا زي ما هما
ومفيش حاجة بتتخترع. حالة الفحص صريحة من غير افتراضي: اتفحص
بتاريخ آخر فحص وأبرز الفحص وحالة مطابقة صريحة (مطابق أو فيه
ملاحظات)؛ أو لسه ما اتفحصش من غير تاريخ ولا أبرز ولا حالة
مطابقة وبيتمسّى لسه ما اتفحصش ضد البند والبند ما قالش فترة
فمفيش فترة بتتخترع. تصحيح الفحص وإلغاء واسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(f)(ii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Worker accommodation inspection**.
For worker accommodations, progress reports give the date of
last inspection and highlights of inspection including status
of compliance with national and local law and good practice,
including sanitation, space, etc., Appendix B(f)(ii);
inspection and compliance states are explicit and no period
is invented.)
## سكن العمال — Worker accommodations

من صفحة العقد: **سكن العمال**. تقارير التقدم بتشمل سكن
العمال: عدد المغتربين المقيمين في السكن وعدد المحليين،
وتاريخ آخر تفتيش وأبرز التفتيش شاملة حالة التزام السكن
بالقانون الوطني والمحلي والممارسة الجيدة شاملة الصرف
الصحي والمساحة، والإجراءات المتاخدة للتوصية بظروف أحسن
أو اشتراطها أو لتحسين الظروف (Appendix B(f)). كل سجل سكن
واحد في فترة تقرير واحدة: المرجع والسكن وفترة التقرير
بيتكتبوا زي ما هما، والمغتربون والمحليون المقيمون أعداد
صحيحة زي ما اتكتبت (الصفر مسموح، والسالب وغير الصحيح
بيترفض بالاسم) والمجموع المقيم بيتحسب ومفيش حاجة
بتتخترع. حالة التفتيش صريحة من غير افتراضي: اتفتش
بتاريخ آخر تفتيش وأبرز التفتيش زي ما اتكتبوا؛ أو لسه ما
اتفتشش من غير تاريخ أو أبرز وبيتمسّى آخر تفتيش لسه ما
اتسجلش ضد البند والبند ما قالش فترة فمفيش فترة بتتخترع.
حالة الإجراءات صريحة: اتاخدت بنصها، أو لسه ما اتسجلتش
من غير نص وبتتمسّى كده ضد البند، أو مفيش إجراءات تحسين
من غير نص وبيتمسّى كده. تصحيح الأعداد والحالات وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف
بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(f)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Worker accommodations**. Progress
reports give the number of expats housed in accommodations
and the number of locals, the date of last inspection and
highlights including compliance with national and local law
and good practice including sanitation and space, and
actions taken to recommend or require improved conditions,
or to improve conditions, Appendix B(f); states are
explicit and no period is invented.)

## خدمات الصحة — Health services

من صفحة العقد: **خدمات الصحة**. تقارير التقدم بتشمل خدمات
الصحة: مقدم الخدمة، والمعلومات و/أو التدريب، ومكان العيادة،
وعدد علاجات وتشخيصات الأمراض غير المرتبطة بالسلامة (من غير
أسماء) (Appendix B(g)). كل سجل مقدم/عيادة واحدة في فترة تقرير
واحدة: المرجع والمقدم ومكان العيادة وفترة التقرير بيتكتبوا زي
ما هما، والعلاجات والتشخيصات أعداد كاملة زي ما اتكتبت (الصفر
مسموح، والسالب وغير الكامل بيترفض بالاسم) ومفيش أسماء مرضى
بتتسجل. حالة المعلومات/التدريب صريحة من غير افتراضي: اتقدمت
بنصها زي ما اتكتب؛ أو لسه ما اتسجلتش من غير نص وبيتمسّى كده
ضد البند والبند ما قالش فترة فمفيش فترة بتتخترع. تصحيح
الأعداد والحالة وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ،
والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(g)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Health services**. Progress
reports include health services: provider of health
services, information and/or training, location of clinic,
number of non-safety disease or illness treatments and
diagnoses (no names to be provided), Appendix B(g);
information/training state is explicit with no default and
no period is invented.)

## النوع — Gender metric

من صفحة العقد: **النوع**. النوع في تقارير التقدم (للمغتربين
والمحليين كل على حدة): عدد العمال الإناث ونسبتهم من القوة
العاملة وقضايا النوع المثارة والمتعامل معاها (مع إحالة
للشكاوى أو أقسام تانية حسب الحاجة) (Appendix B(h)). كل سجل
مجموعة واحدة في فترة تقرير واحدة: المرجع وفترة التقرير
بيتكتبوا زي ما هما، والمجموعة صريحة مغتربون أو محليون من
غير افتراضي لأن المقياس للمغتربين والمحليين كل على حدة، وكل
العمال واحد على الأقل والإناث من صفر ومش فوق الكل وبيترفض
بالاسم، ونسبة القوة العاملة بتتحسب الإناث على الكل في مية
من الأعداد المكتوبة وبتتعرض برقمين عشريين والأعداد نفسها
دقيقة ومفيش حاجة بتتخترع. حالة القضايا صريحة من غير
افتراضي: اتثارت واتعامل معاها بنصها زي ما اتكتب مع إحالة
للشكاوى أو أقسام تانية حسب الحاجة؛ أو اتثارت والتعامل لسه
ما اتسجلش بنص القضايا وبتتمسّى كده ضد البند والبند ما قالش
فترة فمفيش فترة بتتخترع؛ أو مفيش قضايا من غير نص. النسب
لكل مجموعة وما بتتخلطش بين المغتربين والمحليين. تصحيح
الأعداد والحالة وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ،
والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(h)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Gender metric**. Gender (for
expats and locals separately): number of female workers,
percentage of workforce, gender issues raised and dealt
with (cross-reference grievances or other sections as
needed), Appendix B(h); group and issues states are
explicit, percentages are per group.)

## التدريب التعريفي — Induction training

من صفحة العقد: **التدريب التعريفي**. للتدريب، تقارير التقدم
بتشمل عدد العمال الجداد وعدد اللي خدوا تدريب تعريفي وتواريخ
التدريب التعريفي (Appendix B(i)(i)). كل سجل فترة تقرير واحدة:
المرجع وفترة التقرير بيتكتبوا زي ما هما ومفيش حاجة بتتخترع.
العمال الجداد واللي خدوا التدريب أعداد كاملة زي ما اتكتبت
(الصفر مسموح، والسالب وغير الكامل بيترفض بالاسم، ومفيش حد
بينهم بيتخترع). حالة التدريب صريحة من غير افتراضي: اتعمل
بواحد على الأقل خد التدريب وتواريخ التدريب زي ما اتكتبت وكل
تاريخ سليم؛ أو لسه ما اتعملش بصفر خدوا ومن غير تواريخ
وبيتمسّى لسه ما اتعملش ضد البند والبند ما قالش فترة فمفيش
فترة بتتخترع. تصحيح الأعداد والتدريب وإلغاء واسترجاع بسبب
مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح
والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(i)(i)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Induction training**.
For training, progress reports give the number of new
workers, the number receiving induction training and the
dates of induction training, Appendix B(i)(i); training
state is explicit and no period is invented.)

## اجتماعات التول بوكس والتدريب — Toolbox talks and training

من صفحة العقد: **اجتماعات التول بوكس والتدريب**. تقارير
التقدم بتشمل التدريب: عدد وتواريخ اجتماعات التول بوكس، وعدد
العمال اللي خدوا تدريب سلامة وصحة مهنية وبيئي واجتماعي
(Appendix B(i)(ii)). كل سجل فترة تقرير واحدة: المرجع وفترة
التقرير بيتكتبوا زي ما هما، وعدد الاجتماعات والعمال أعداد
كاملة زي ما اتكتبت (الصفر مسموح، والسالب وغير الكامل
بيترفض بالاسم). حالة الاجتماعات صريحة من غير افتراضي:
اتعملت بعدد واحد على الأقل وتواريخها زي ما اتكتبت وكل تاريخ
سليم؛ أو لسه ما اتعملتش بصفر ومن غير تواريخ وبيتمسّى كده ضد
البند والبند ما قالش فترة فمفيش فترة بتتخترع. تصحيح الأعداد
والحالة وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد
المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(i)(ii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Toolbox talks and training**.
Progress reports include training: number and dates of
toolbox talks, number of workers receiving Occupational
Health and Safety (OHS), environmental and social training,
Appendix B(i)(ii); talks state is explicit with no default
and no period is invented.)
## تدريب التوعية — Sensitization training

من صفحة العقد: **تدريب التوعية**. تقارير التقدم بتشمل في
التدريب: عدد وتواريخ توعية و/أو تدريب الأمراض المعدية (بما
فيها الأمراض المنقولة جنسيًا)، وعدد العمال اللي خدوا التدريب
في فترة التقرير وفي الماضي؛ ونفس الأسئلة لتوعية النوع
وتدريب حامل العلم (Appendix B(i)(iii)). كل سجل موضوع واحد في
فترة تقرير واحدة: المرجع وفترة التقرير بيتكتبوا زي ما هما،
والموضوع صريح من غير افتراضي من التلات أسئلة اللي المصدر
سألها، والفعاليات والعمال في الفترة وفي الماضي أعداد كاملة
زي ما اتكتبت (الصفر مسموح، والسالب وغير الكامل بيترفض
بالاسم). حالة التدريب صريحة من غير افتراضي: اتعملت بفعالية
واحدة على الأقل وتواريخها زي ما اتكتبت وكل تاريخ سليم؛ أو
لسه ما اتعملتش في فترة التقرير بصفر فعاليات ومن غير تواريخ
وصفر عمال في الفترة (عدد الماضي بيتسجل زي ما اتكتب)
وبيتمسّى كده ضد البند والبند ما قالش فترة فمفيش فترة
بتتخترع. عدد الماضي تراكمي، بيُعرض لكل سجل ومابيتجمعش عبر
السجلات. تصحيح الأعداد والحالة وإلغاء واسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح
والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(i)(iii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Sensitization training**.
Progress reports give, for training, the number and dates
of communicable diseases (including STDs) sensitization
and/or training, no. workers receiving training (in the
reporting period and in the past), and the same questions
for gender sensitization and flag person training,
Appendix B(i)(iii); topic and training state are explicit
with no default and no period is invented.)
## تدريب الوقاية SEA/SH — SEA/SH prevention training

من صفحة العقد: **تدريب الوقاية SEA/SH**. التدريب في تقارير
التقدم: عدد وتاريخ فعاليات التوعية و/أو تدريب الوقاية من
SEA وSH، بما فيه عدد العمال اللي خدوا تدريب على مدونة سلوك
أفراد المقاول (في فترة التقرير وفي الماضي)
(Appendix B(i)(iv)). كل سجل فترة تقرير واحدة: المرجع وفترة
التقرير بيتكتبوا زي ما هما، والفعاليات والعمال في الفترة
وفي الماضي أعداد كاملة زي ما اتكتبت (الصفر مسموح، والسالب
وغير الكامل بيترفض بالاسم). حالة التدريب صريحة من غير
افتراضي: اتعمل بفعالية واحدة على الأقل وتواريخ الفعاليات
زي ما اتكتبت وكل تاريخ سليم؛ أو لسه ما اتعملش بصفر
فعاليات ومن غير تواريخ وصفر عمال في الفترة (عدد الماضي
بيتسجل زي ما اتكتب) وبيتمسّى تدريب الوقاية SEA/SH لسه ما
اتعملش ضد البند والبند ما قالش فترة فمفيش فترة بتتخترع.
عدد الماضي تراكمي وبيتعرض لكل سجل وما بيتجمعش عبر
السجلات. تصحيح الأعداد والحالة وإلغاء واسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح
والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(i)(iv)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **SEA/SH prevention training**.
Training: number and date of SEA and SH prevention
sensitization and/or training events, including number of
workers receiving training on Code of Conduct for
Contractor's Personnel (in the reporting period and in the
past), Appendix B(i)(iv); training state is explicit with
no default and no period is invented.)
## إشراف البيئي — Environmentalist supervision

من صفحة العقد: **إشراف البيئي**. للإشراف البيئي والاجتماعي،
تقارير التقدم بتشمل البيئي: أيام الشغل، والمناطق اللي اتفتشت
وعدد تفتيش كل واحدة (قطاع طريق، معسكر شغل، سكن، محاجر، مناطق
اقتراض، مناطق مخلفات، مستنقعات، معابر غابات، وغيرها)، وملاحظات
الأنشطة والنتائج (بما فيها مخالفات الممارسة البيئية أو الاجتماعية
السليمة والإجراءات المتاخدة)، والتقارير لأخصائي البيئة أو
الاجتماع أو إدارة الإنشاء أو الموقع (Appendix B(j)(i)). كل سجل
فترة تقرير واحدة: المرجع وفترة التقرير والبيئي بيتكتبوا زي ما
هما ومفيش حاجة بتتخترع. أيام الشغل عدد كامل زي ما اتكتب (الصفر
مسموح، والسالب وغير الكامل بيترفض بالاسم). المناطق وعدد تفتيش
كل واحدة والملاحظات نص زي ما اتكتب، ومناطق المصدر أمثلة مش
قائمة مقفولة. حالة التقارير صريحة من غير افتراضي: اتبلغت
بالتقارير زي ما اتكتبت؛ أو لسه ما اتبلغتش من غير نص تقارير
وبيتمسّى لسه ما اتسجلتش ضد البند والبند ما قالش فترة فمفيش فترة
بتتخترع. تصحيح الأيام والمناطق والملاحظات والتقارير وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض
الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(j)(i)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Environmentalist supervision**.
For environmental and social supervision, progress reports
give the environmentalist: days worked, areas inspected and
numbers of inspections of each, highlights of
activities/findings, and reports to environmental and/or
social specialist/construction/site management,
Appendix B(j)(i); reports state is explicit and no period
is invented.)

## إشراف الأخصائي الاجتماعي — Sociologist supervision

من صفحة العقد: **إشراف الأخصائي الاجتماعي**. تقارير التقدم
بتشمل الإشراف البيئي والاجتماعي: الأخصائي الاجتماعي — أيام
الشغل، وعدد التفتيشات الجزئية والكاملة للموقع حسب المنطقة،
وملاحظات الأنشطة، والتقارير لأخصائي البيئة و/أو الاجتماع أو
إدارة الإنشاء/الموقع. كل سجل أخصائي اجتماعي واحد في فترة
تقرير واحدة: المرجع والأخصائي وفترة التقرير بيتكتبوا زي ما
هما، والأيام والتفتيشات أعداد كاملة زي ما اتكتبت (الصفر
مسموح، والسالب وغير الكامل بيترفض بالاسم) ومناطق التفتيش
والملاحظات نص زي ما اتكتب ومفيش حاجة بتتخترع، وأمثلة
المناطق في المصدر مش قايمة مقفولة. حالة التقارير صريحة من
غير افتراضي: اتبلّغت بالتقارير زي ما اتكتبت؛ أو لسه ما
اتسجلتش من غير نص وبيتمسّى كده ضد البند والبند ما قالش
فترة فمفيش فترة بتتخترع. تصحيح الأعداد والحالة وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض
الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(j)(ii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Sociologist supervision**.
Progress reports include environmental and social
supervision: sociologist — days worked, number of partial
and full site inspections by area, highlights of
activities, reports to environmental and/or social
specialist/construction/site management, Appendix
B(j)(ii); reports state is explicit with no default and
no period is invented.)

من صفحة العقد: **التواصل المجتمعي**. تقارير التقدم بتشمل
للإشراف البيئي والاجتماعي مسؤول أو مسؤولي التواصل
المجتمعي: أيام الشغل (ساعات فتح المركز المجتمعي)، وعدد
الناس اللي اتقابلوا، وأبرز الأنشطة (القضايا المثارة
وغيرها)، والتقارير للمختص البيئي و/أو الاجتماعي أو إدارة
الإنشاء/الموقع (Appendix B(j)(iii)). كل سجل فترة تقرير
واحدة: المرجع وفترة التقرير ومسؤول التواصل بيتكتبوا زي ما
هما ومفيش حاجة بتتخترع، وأيام الشغل وساعات فتح المركز
وعدد الناس أعداد كاملة زي ما اتكتبت (الصفر مسموح، والسالب
وغير الكامل بيترفض بالاسم، ومفيش علاقة بينهم بتتخترع)،
وأبرز الأنشطة بتتسجل زي ما اتكتبت. حالة التقارير صريحة من
غير افتراضي: اتسجلت بالتقارير زي ما اتكتبت؛ أو لسه ما
اتسجلتش من غير نص تقارير وبيتمسّى لسه ما اتسجلتش ضد
البند والبند ما قالش فترة فمفيش فترة بتتخترع. تصحيح
الأعداد وأبرز الأنشطة والحالة وإلغاء واسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح
والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(j)(iii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Community liaison supervision**.
Progress reports give, for environmental and social
supervision, the community liaison person(s): days worked
(hours community center open), number of people met,
highlights of activities (issues raised, etc.) and reports
to environmental and/or social specialist/construction/site
management, Appendix B(j)(iii); reports state is explicit
with no default and no period is invented.)

## قائمة الشكاوى — Grievances list

من صفحة العقد: **قائمة الشكاوى**. الشكاوى في تقارير
التقدم: قائمة الشكاوى الجديدة (زي عدد ادعاءات SEA وSH)
المستلمة في فترة التقرير وعدد الشكاوى القديمة اللي لسه
ما اتحلتش، بتاريخ الاستلام وعمر وجنس المشتكي واتستلمت
إزاي واتحولت لمين للإجراء والحل وتاريخه لو اكتمل وتاريخ
إبلاغ المشتكي بالحل وأي متابعة مطلوبة؛ شكاوى عمال وشكاوى
مجتمع (Appendix B(k)). كل سجل شكوى واحدة: المرجع وفترة
التقرير وتاريخ الاستلام وجنس المشتكي وطريقة الاستلام
والتحويل بيتكتبوا زي ما هما، والفئة صريحة عمال أو مجتمع
والادعاء صريح SEA/SH أو مش SEA/SH من غير افتراضي، وعمر
المشتكي عدد كامل زي ما اتكتب (الصفر مسموح، والسالب وغير
الكامل بيترفض بالاسم). حالة الحل صريحة من غير افتراضي:
اتحلت بالحل زي ما اتكتب وتاريخ حل سليم مش قبل تاريخ
الاستلام وتاريخ إبلاغ المشتكي مش قبل تاريخ الحل؛ أو لسه
ما اتحلتش من غير حل ولا تاريخ حل ولا تاريخ إبلاغ
وبيتمسّى لسه ما اتحلتش ضد البند ومفيش تاريخ بيتخترع.
المتابعة صريحة: مطلوبة بنصها زي ما اتكتب، أو مفيش متابعة
مطلوبة من غير نص. اسم المشتكي ما بيتطلبش وما بيتسجلش.
تصحيح وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد
المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(k)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Grievances list**. Grievances:
list new grievances (e.g. number of allegations of SEA
and SH) received in the reporting period and number of
unresolved past grievances by date received, complainant's
age and sex, how received, to whom referred to for
action, resolution and date (if completed), data
resolution reported to complainant, any required
follow-up; worker grievances and community grievances,
Appendix B(k); category, allegation, resolution and
follow-up states are explicit with no default and no
date is invented.)
## حوادث عربيات المشروع — Project vehicle incidents

من صفحة العقد: **حوادث عربيات المشروع**. للمرور والسلامة
على الطريق والعربيات والمعدات، تقارير التقدم بتشمل حوادث
المرور والسلامة على الطريق اللي فيها عربيات ومعدات
المشروع: التاريخ والمكان والضرر والسبب والمتابعة
(Appendix B(l)(i)). كل سجل حادثة واحدة: المرجع وفترة
التقرير والعربية أو المعدة والمكان والضرر والسبب بيتكتبوا
زي ما هما ومفيش حاجة بتتخترع، وتاريخ الحادثة لازم يكون
تاريخ سليم بصيغة YYYY-MM-DD زي ما اتكتب. حالة المتابعة
صريحة من غير افتراضي: اتعملت بالمتابعة زي ما اتكتبت؛ أو
لسه ما اتعملتش من غير نص متابعة وبيتمسّى لسه ما اتسجلتش
ضد البند والبند ما قالش فترة فمفيش فترة بتتخترع. تصحيح
بيانات الحادثة وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ،
والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(l)(i)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Project vehicle incidents**.
For traffic, road safety and vehicles/equipment, progress
reports give traffic and road safety incidents and
accidents involving project vehicles & equipment: date,
location, damage, cause, follow-up, Appendix B(l)(i);
follow-up state is explicit and no interval is invented.)

## حالة المركبات والمعدات — Vehicle/equipment condition

من صفحة العقد: **حالة المركبات والمعدات**. تقارير التقدم
بتشمل، تحت المرور وسلامة الطرق والمركبات والمعدات:
الحالة العامة للمركبات والمعدات (حكم شخصي من البيئي)،
والإصلاحات والصيانة غير الروتينية المحتاجة لتحسين
السلامة أو الأداء البيئي (للتحكم في الدخان وغيره). كل
سجل فترة تقرير واحدة: المرجع وفترة التقرير والبيئي
والحالة العامة بيتكتبوا زي ما هما ومفيش حاجة بتتخترع.
حالة الإصلاحات صريحة من غير افتراضي: محتاجة بالإصلاحات
والصيانة غير الروتينية زي ما اتكتبت؛ أو مش محتاجة من
غير نص وبيتمسّى مفيش إصلاحات أو صيانة غير روتينية
محتاجة ضد البند. تصحيح الحالة والإلغاء والاسترجاع بسبب
مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء
والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(l)(iii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Vehicle/equipment condition**.
Progress reports give, under traffic, road safety and
vehicles/equipment, the overall condition of
vehicles/equipment (subjective judgment by
environmentalist) and non-routine repairs and maintenance
needed to improve safety and/or environmental performance
(to control smoke, etc.), Appendix B(l)(iii); repairs
state is explicit with no default.)

## حوادث مركبات غير المشروع — Non-project vehicle incidents

من صفحة العقد: **حوادث مركبات غير المشروع**. تقارير
التقدم بتشمل حوادث المرور وسلامة الطرق والحوادث اللي
فيها مركبات أو ممتلكات مش بتاعة المشروع (وبتتبلغ كمان
تحت المقاييس الفورية): التاريخ والمكان والضرر والسبب
والمتابعة. كل سجل حادثة واحدة: المرجع وفترة التقرير
والمركبة أو الممتلكات والمكان والضرر والسبب بيتكتبوا
زي ما هما، وتاريخ الحادثة لازم يكون تاريخ سليم زي ما
اتكتب، ومفيش حاجة بتتخترع. حالة المتابعة صريحة من
غير افتراضي: اتعملت بالمتابعة زي ما اتكتبت؛ أو لسه ما
اتسجلتش من غير نص متابعة وبيتمسّى كده ضد البند والبند
ما قالش فترة فمفيش فترة بتتخترع. تصحيح وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف
بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(l)(ii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Non-project vehicle incidents**.
Progress reports give traffic and road safety incidents
and accidents involving non-project vehicles or property
(also reported under immediate metrics): date, location,
damage, cause, follow-up, Appendix B(l)(ii); follow-up
state is explicit and no interval is invented.)

## التحكم في التعرية — Erosion control

من صفحة العقد: **التحكم في التعرية**. إجراءات تخفيف
البيئة ومشاكلها في تقارير التقدم: التحكم في التعرية —
إجراءات التحكم المنفذة حسب المكان، وحالة معابر المية،
وفحوصات البيئي ونتائجها، والإجراءات المتاخدة لحل
المشاكل، والإصلاحات الطارئة المطلوبة للتحكم في التعرية
والترسيب (Appendix B(m)(ii)). كل سجل مكان واحد في فترة
تقرير: المرجع وفترة التقرير والمكان وإجراءات التحكم
وحالة معابر المية وفحوصات البيئي ونتائجها والإجراءات
المتاخدة بيتكتبوا زي ما هما. حالة الإصلاحات الطارئة
صريحة من غير افتراضي: مطلوبة بنصها زي ما اتكتب، أو
مفيش إصلاحات طارئة مطلوبة من غير نص وبيتمسّى كده ضد
البند. تصحيح وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ،
والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(m)(ii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Erosion control**. Erosion
control: controls implemented by location, status of water
crossings, environmentalist inspections and results,
actions taken to resolve issues, emergency repairs needed
to control erosion/sedimentation, Appendix B(m)(ii);
emergency-repairs state is explicit with no default.)

## ضبط الغبار — Dust control

من صفحة العقد: **ضبط الغبار**. التخفيفات والمشاكل البيئية
في تقارير التقدم: الغبار — عدد عربيات المياه الشغالة،
وعدد الرشات في اليوم، وعدد الشكاوى، والتحذيرات اللي
اداها الأخصائي البيئي، والإجراءات اللي اتعملت للحل؛
وأبرز ضبط غبار المحجر (الأغطية والرشاشات وحالة التشغيل)؛
ونسبة لوريات الصخر/الردم اللي بأغطية، والإجراءات اللي
اتعملت للعربيات من غير أغطية (Appendix B(m)(i)). كل سجل
فترة تقرير واحدة: المرجع وفترة التقرير والأخصائي البيئي
بيتكتبوا زي ما هما، وعربيات المياه الشغالة والرشات في
اليوم والشكاوى والتحذيرات أعداد كاملة زي ما اتكتبت
(الصفر مسموح، والسالب وغير الكامل بيترفض بالاسم)، وأبرز
ضبط غبار المحجر زي ما اتكتب. حالة إجراءات الحل صريحة من
غير افتراضي: اتعملت بنصها زي ما اتكتب، أو لسه ما
اتسجلتش من غير نص وبيتمسّى كده ضد البند لما الشكاوى أو
التحذيرات فوق الصفر، أو مفيش حاجة مطلوبة من غير نص لما
الاتنين صفر. نسبة الأغطية عدد كامل من صفر لمية زي ما
اتكتبت ومابتتحسبش ولا تتخترع. حالة إجراءات العربيات من
غير أغطية صريحة: اتعملت بنصها، أو لسه ما اتسجلتش من
غير نص وبيتمسّى كده ضد البند تحت مية في المية، أو مفيش
حاجة مطلوبة من غير نص عند مية في المية بس. تصحيح وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف
بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(m)(i)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Dust control**. Environmental
mitigations and issues: dust — number of working bowsers,
number of waterings/day, number of complaints, warnings
given by environmentalist, actions taken to resolve;
highlights of quarry dust control (covers, sprays,
operational status); % of rock/spoil lorries with covers,
actions taken for uncovered vehicles, Appendix B(m)(i);
actions and uncovered-vehicle states are explicit with no
default and the covers percent is typed, never computed.)

## المحاجر ومناطق الاستعارة والمخلفات والمصانع — Extraction areas

من صفحة العقد: **المحاجر والمناطق والمصانع**. تقارير
التقدم بتشمل، تحت التخفيفات البيئية، للمحاجر ومناطق
الاستعارة ومناطق المخلفات ومصانع الأسفلت ومحطات الخلط:
الأنشطة الرئيسية اللي اتعملت في فترة التقرير في كل
واحدة، وأبرز الحماية البيئية والاجتماعية: إزالة الغطاء،
تعليم الحدود، إنقاذ التربة السطحية، إدارة المرور،
تخطيط الإغلاق، تنفيذ الإغلاق. كل سجل منطقة واحدة في
فترة تقرير واحدة: المرجع وفترة التقرير واسم المنطقة
والأنشطة الرئيسية بيتكتبوا زي ما هما ومفيش حاجة
بتتخترع. نوع المنطقة صريح من غير افتراضي. حالة الحماية
صريحة من غير افتراضي: أبرز حماية زي ما اتكتبت؛ أو مش
متبلغة من غير نص وبيتمسّى مفيش أبرز حماية متبلغة ضد
البند. تصحيح المنطقة والإلغاء والاسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح
والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(m)(iii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Extraction areas**. Progress
reports give, under environmental mitigations, for
quarries, borrow areas, spoil areas, asphalt plants and
batch plants, the major activities undertaken in the
reporting period at each, and highlights of environmental
and social protection: land clearing, boundary marking,
topsoil salvage, traffic management, decommissioning
planning, decommissioning implementation,
Appendix B(m)(iii); area type and protection state are
explicit with no default.)
## تنظيف الانسكابات — Spill clean-ups

من صفحة العقد: **تنظيف الانسكابات**. تقارير التقدم
بتشمل، تحت إجراءات التخفيف البيئية ومشاكلها: تنظيف
الانسكابات إن وجدت: المادة المنسكبة والمكان والكمية
والإجراءات المتاخدة والتخلص من المادة (كل الانسكابات
اللي بتسبب تلوث مية أو تربة تتبلغ). كل سجل تنظيف
انسكاب واحد: المرجع وفترة التقرير والمادة والمكان
والكمية زي ما اتكتبت (مفيش وحدة أو تحويل بيتخترع)
والإجراءات والتخلص بيتكتبوا زي ما هما، ومفيش حاجة
بتتخترع. التلوث صريح من غير افتراضي: مية، تربة، مية
وتربة، أو مفيش تلوث مية أو تربة وبيتمسّى كده ضد
البند. تصحيح وإلغاء واسترجاع بسبب مكتوب والتاريخ
محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(m)(v)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Spill clean-ups**. Progress
reports give, under environmental mitigations and issues,
spill clean-ups, if any: material spilled, location,
amount, actions taken, material disposal (report all
spills that result in water or soil contamination),
Appendix B(m)(v); contamination is explicit with no
default.)

## إدارة المخلفات — Waste management

من صفحة العقد: **إدارة المخلفات**. تقارير التقدم
بتشمل، تحت إجراءات التخفيف البيئية ومشاكلها: إدارة
المخلفات: الأنواع والكميات المتولدة والمدارة، بما فيها
الكمية اللي اتاخدت بره الموقع (وبواسطة مين) أو أعيد
استخدامها/تدويرها/التخلص منها في الموقع. كل سجل نوع
مخلفات واحد في فترة تقرير: المرجع وفترة التقرير ونوع
المخلفات والكمية المتولدة والمدارة زي ما اتكتبت (مفيش
وحدة أو تحويل بيتخترع)، ومفيش حاجة بتتخترع. المسار
صريح من غير افتراضي: اتاخدت بره الموقع بالكمية
وبواسطة مين زي ما اتكتبوا؛ أو أعيد استخدامها/تدويرها/
التخلص منها في الموقع بالتعامل في الموقع زي ما اتكتب
وبيتمسّى كده ضد البند، وخانات المسار التاني بتترفض.
تصحيح وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ،
والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(m)(vi)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Waste management**. Progress
reports give, under environmental mitigations and issues,
waste management: types and quantities generated and
managed, including amount taken offsite (and by whom) or
reused/recycled/disposed on-site, Appendix B(m)(vi);
route is explicit with no default.)

## عقوبات البنك وعدم الأهلية — Bank sanctions and ineligibility

من صفحة العقد: **عقوبات البنك وعدم الأهلية**. البنك يقدر
يعاقب شركة أو فرد، لأجل غير مسمى أو لمدة مذكورة، بما
فيها إعلان عدم الأهلية علنًا: (i) للإرساء أو الاستفادة
من عقد ممول من البنك، (ii) كمقاول باطن أو استشاري أو
مصنّع أو مورّد أو مقدم خدمة مرشح لشركة مؤهلة، (iii)
لتلقي حصيلة قرض أو المشاركة في إعداد أو تنفيذ مشروع
ممول من البنك. الممارسات معرفة في Appendix A 2.2(a):
فساد واحتيال وتواطؤ وإكراه وعرقلة. كل سجل إعلان عقوبة
واحد: المرجع وتاريخ الإعلان واسم الطرف زي ما اتكتبوا،
ومفيش حاجة بتتخترع. نوع الطرف والممارسة والمدة والنطاق
صريحين من غير افتراضي؛ المدة المذكورة بمدتها زي ما
اتكتبت وبيتمسّى كده ضد البند، ولأجل غير مسمى من غير
نص مدة، وخانات الحالة التانية بتترفض. تصحيح وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف
بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix A 2.2(d)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Bank sanctions and
ineligibility**. The Bank may sanction a firm or
individual, indefinitely or for a stated period, including
publicly declaring ineligible (i) to be awarded or
otherwise benefit from a Bank-financed contract, (ii) to
be a nominated sub-contractor, consultant, manufacturer
or supplier, or service provider of an otherwise eligible
firm, and (iii) to receive loan proceeds or otherwise
participate in a Bank-financed project, Appendix A 2.2(d);
party kind, practice, period and scope are explicit with
no default.)

## مشاركة الطرف المعاقَب — Sanctioned-party participation

من صفحة العقد: **مشاركة الطرف المعاقَب**. عدم أهلية
الطرف المعاقَب للإرساء بتشمل، من غير حصر: (i) التقديم
للتأهيل المسبق، وإبداء الاهتمام باستشارة، والعطاء مباشرة
أو كمقاول باطن أو استشاري أو مصنّع أو مورّد أو مقدم خدمة
مرشح، بخصوص العقد ده، و(ii) الدخول في ملحق أو تعديل
بيغيّر أي عقد موجود تغيير جوهري. كل سجل فحص مشاركة
واحد: المرجع وتاريخ الفحص واسم الطرف زي ما اتكتبوا،
ومفيش حاجة بتتخترع. المشاركة والنتيجة صريحين من غير
افتراضي؛ الممنوع بتفاصيل المنع زي ما اتكتبت ومن غير
أساس سماح، والمسموح بأساس السماح زي ما اتكتب وبيتمسّى
كده ضد البند ومن غير تفاصيل منع، وخانات الحالة التانية
بتترفض. تصحيح وإلغاء واسترجاع بسبب مكتوب والتاريخ
محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix A
2.2(d) footnote 1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Sanctioned-party
participation**. A sanctioned party's ineligibility to be
awarded a contract includes, without limitation, (i)
applying for pre-qualification, expressing interest in a
consultancy, and bidding, either directly or as a
nominated sub-contractor, nominated consultant, nominated
manufacturer or supplier, or nominated service provider,
and (ii) entering into an addendum or amendment
introducing a material modification to any existing
contract, Appendix A 2.2(d) footnote 1; participation and
outcome are explicit with no default.)

## التفجير — Blasting

من صفحة العقد: **التفجير**. تقارير التقدم بتشمل، تحت
التخفيفات والمشاكل البيئية: التفجير: عدد التفجيرات
(وأماكنها)، وحالة تنفيذ خطة التفجير (بما فيها الإشعارات
والإخلاء وغيره)، وحوادث الضرر أو الشكاوى بره الموقع
(مع الإشارة لأقسام تانية حسب الحاجة). كل سجل فترة تقرير
واحدة: المرجع وفترة التقرير بيتكتبوا زي ما هما ومفيش
حاجة بتتخترع. عدد التفجيرات عدد كامل والصفر مسموح؛
الأماكن مطلوبة فوق الصفر ولازم تبقى فاضية عند الصفر
وبيتمسّى مفيش تفجيرات في الفترة. حالة حوادث بره الموقع
صريحة من غير افتراضي: حصلت بالحوادث والإشارة لأقسام
تانية زي ما اتكتبوا؛ أو مفيش من غير نص وبيتمسّى مفيش
حوادث ضرر أو شكاوى بره الموقع ضد البند. تصحيح التفجير
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد
المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(m)(iv)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Blasting**. Progress reports
give, under environmental mitigations and issues,
blasting: number of blasts (and locations), status of
implementation of blasting plan (including notices,
evacuations, etc.), incidents of off-site damage or
complaints (cross-reference other sections as needed),
Appendix B(m)(iv); incidents state is explicit with no
default.)
## زراعة الأشجار — Tree plantings

من صفحة العقد: **زراعة الأشجار**. التخفيفات والمشاكل
البيئية في تقارير التقدم: تفاصيل زراعة الأشجار
والتخفيفات الأخرى المطلوبة المنفذة في فترة التقرير
(Appendix B(m)(vii)). كل سجل تخفيف واحد منفذ في فترة
تقرير: المرجع وفترة التقرير والمكان والتفاصيل بيتكتبوا
زي ما هما. النوع صريح من غير افتراضي: زراعة أشجار بنوع
الشجرة وعدد الأشجار المزروعة عدد كامل زي ما اتكتب
والصفر بيترفض بالاسم، أو تخفيف آخر مطلوب بنص التخفيف
المطلوب زي ما اتكتب وبيتمسّى كده ضد البند. تصحيح وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف
بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(m)(vii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Tree plantings**. Details of tree
plantings and other mitigations required undertaken in the
reporting period, Appendix B(m)(vii); kind is explicit with
no default and the trees planted count is typed whole.)

## حماية المية والمستنقعات — Water/swamp protection

من صفحة العقد: **حماية المية والمستنقعات**. إجراءات
تخفيف البيئة ومشاكلها في تقارير التقدم: تفاصيل تخفيفات
حماية المية والمستنقعات المطلوبة اللي اتعملت في فترة
التقرير (Appendix B(m)(viii)). كل سجل تخفيف مطلوب واحد
في فترة تقرير: المرجع وفترة التقرير والمنطقة والتخفيف
المطلوب بيتكتبوا زي ما هما. حالة التنفيذ صريحة من غير
افتراضي: اتعمل بتفاصيله زي ما اتكتبت، أو ما اتعملش
تخفيف حماية مية/مستنقعات من غير نص وبيتمسّى كده ضد
البند. تصحيح وإلغاء واسترجاع بسبب مكتوب والتاريخ
محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(m)(viii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Water/swamp protection**.
Environmental mitigations and issues: details of water and
swamp protection mitigations required undertaken in the
reporting period, Appendix B(m)(viii); undertaken state is
explicit with no default.)
## التزام C-ESMP/ESIP — C-ESMP/ESIP compliance

من صفحة العقد: **التزام C-ESMP/ESIP**. تقارير التقدم
بتشمل، تحت الالتزام: حالة الالتزام بمتطلبات
C-ESMP/ESIP: بيان التزام أو قائمة بالمشاكل والإجراءات
المتاخدة (أو اللي هتتاخد) للوصول للالتزام. كل سجل
متطلب واحد في فترة تقرير: المرجع وفترة التقرير
والمتطلب بيتكتبوا زي ما هما، ومفيش حاجة بتتخترع.
الحالة صريحة من غير افتراضي: ملتزم ببيان الالتزام زي
ما اتكتب، أو مشاكل بقائمة المشاكل والإجراءات زي ما
اتكتبت وبيتمسّى كده ضد البند، وخانات الحالة التانية
بتترفض. تصحيح وإلغاء واسترجاع بسبب مكتوب والتاريخ
محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(n)(ii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **C-ESMP/ESIP compliance**.
Progress reports give, under compliance, the compliance
status of C-ESMP/ESIP requirements: statement of
compliance or listing of issues and actions taken (or to
be taken) to reach compliance, Appendix B(n)(ii);
status is explicit with no default.)

## التزام الموافقات والتصاريح — Consent/permit compliance

من صفحة العقد: **التزام الموافقات والتصاريح**. تقارير
التقدم بتشمل حالة الالتزام بشروط كل الموافقات والتصاريح
ذات الصلة للأعمال، بما فيها المحاجر وغيرها: بيان التزام
أو قائمة بالمشاكل والإجراءات المتاخدة (أو اللي هتتاخد)
للوصول للالتزام. كل سجل موافقة/تصريح واحد في فترة تقرير
واحدة: المرجع وفترة التقرير والموافقة/التصريح والنطاق
بيتكتبوا زي ما هما، ومفيش حاجة بتتخترع. حالة الالتزام
صريحة من غير افتراضي: ملتزم ببيان الالتزام زي ما اتكتب؛
أو مشاكل بقائمة المشاكل والإجراءات زي ما اتكتبت وبيتمسّى
مشاكل ضد البند. تصحيح وإلغاء واسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح
والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(n)(i)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Consent/permit compliance**.
Progress reports give the compliance status for conditions
of all relevant consents/permits for the Work, including
quarries etc.: statement of compliance or listing of
issues and actions taken (or to be taken) to reach
compliance, Appendix B(n)(i); compliance state is explicit
with no default.)
## التزام خطة منع واستجابة SEA/SH — SEA/SH action plan compliance

من صفحة العقد: **التزام خطة منع واستجابة SEA/SH**. الالتزام
في تقارير التقدم: حالة الالتزام بخطة منع واستجابة SEA وSH:
بيان التزام أو قائمة بالمشاكل والإجراءات المتاخدة (أو اللي
هتتاخد) للوصول للالتزام (Appendix B(n)(iii)). كل سجل متطلب
واحد من الخطة في فترة تقرير: المرجع وفترة التقرير والمتطلب
بيتكتبوا زي ما هما. الحالة صريحة من غير افتراضي: ملتزم ببيان
الالتزام زي ما اتكتب، أو مشاكل بقائمة المشاكل والإجراءات
زي ما اتكتبت وبيتمسّى كده ضد البند، وخانات الحالة التانية
بتترفض. مفيش اسم مشتكٍ أو متضرر بيتطلب أو بيتخزن. تصحيح
وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف
بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(n)(iii)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **SEA/SH action plan compliance**.
Compliance status of the SEA and SH prevention and response
action plan: statement of compliance or listing of issues and
actions taken (or to be taken) to reach compliance,
Appendix B(n)(iii); status is explicit with no default and no
complainant or victim name is requested or stored.)

## إعلان سوء الشراء — Misprocurement declaration

من صفحة العقد: **إعلان سوء الشراء**. البنك يقدر، غير
العلاجات القانونية في الاتفاقية القانونية، ياخد إجراءات
مناسبة تانية منها إعلان سوء الشراء، لو قرر في أي وقت إن
ممثلي المقترض أو مستلم أي جزء من حصيلة القرض عملوا
ممارسات فساد أو احتيال أو تواطؤ أو إكراه أو عرقلة أثناء
الشراء أو الاختيار أو تنفيذ العقد، من غير ما المقترض
ياخد إجراء في وقته ومناسب يرضي البنك، ومنه إنه ما بلّغش
البنك في وقته لما عرف (Appendix A 2.2(c)؛ الممارسات
معرفة في 2.2(a)). كل سجل قرار واحد: المرجع والتاريخ
والممثل بيتكتبوا زي ما هما. ممثل مين (المقترض أو مستلم
الحصيلة) والممارسة والمرحلة وإجراء المقترض (في وقته
ومناسب بتفاصيله، أو ما اتاخدش بتفاصيل عدم الإجراء)
والنتيجة (اتعلن بإجراء البنك، وبس لما إجراء المقترض ما
اتاخدش، أو ما اتعلنش بالأساس) كلهم صريحين من غير
افتراضي، وخانات الاختيار التاني بتترفض بالاسم ضد البند.
تصحيح وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد
المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix A 2.2(c)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Misprocurement declaration**.
In addition to the legal remedies in the Legal Agreement,
the Bank may take other appropriate actions, including
declaring misprocurement, if representatives of the
Borrower or of a recipient of loan proceeds engaged in
corrupt, fraudulent, collusive, coercive, or obstructive
practices during procurement, selection and/or execution,
without timely and appropriate Borrower action satisfactory
to the Bank, Appendix A 2.2(c); choices are explicit with
no default.)

## أساس الطرف المرشّح — Nominated party basis

من صفحة العقد: **أساس الطرف المرشّح**. مقاول الباطن أو
الاستشاري أو المصنّع أو المورّد أو مقدم الخدمة المرشّح
(الأسماء بتختلف حسب مستند العطاء المعين) هو اللي (أ)
مقدم العرض ضمّنه في طلب التأهيل المسبق أو العرض لأنه
بيجيب خبرة ومعرفة محددة وحاسمة تخلّي مقدم العرض يلبّي
متطلبات التأهيل للعطاء المعين، أو (ب) المقترض عيّنه
(Appendix A footnote 2). كل سجل طرف مرشّح واحد: المرجع
والتاريخ والطرف بيتكتبوا زي ما هما. نوع الطرف والأساس
(مقدم العرض ضمّنه بمكان التضمين والخبرة والمعرفة
ومتطلب التأهيل، أو المقترض عيّنه بتفاصيل التعيين)
صريحين من غير افتراضي، وخانات الأساس التاني بتترفض
بالاسم ضد البند. تصحيح وإلغاء واسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح
والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix A footnote 2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Nominated party basis**. A
nominated sub-contractor, consultant, manufacturer or
supplier, or service provider is one which has been
included by the bidder in its pre-qualification
application or bid because it brings specific and
critical experience and know-how that allow the bidder
to meet the qualification requirements for the
particular bid, or appointed by the Borrower, Appendix A
footnote 2; party kind and basis are explicit with no
default.)

## التزام خطة إدارة الصحة والسلامة — HSMP compliance

من صفحة العقد: **التزام خطة الصحة والسلامة**. الالتزام
في تقارير التقدم: حالة الالتزام بخطة إدارة الصحة
والسلامة: بيان التزام أو قائمة بالمشاكل والإجراءات
المتاخدة (أو اللي هتتاخد) للوصول للالتزام
(Appendix B(n)(iv)). كل سجل متطلب واحد من الخطة في فترة
تقرير: المرجع وفترة التقرير والمتطلب بيتكتبوا زي ما هما.
حالة الالتزام صريحة من غير افتراضي: ملتزم ببيان الالتزام
زي ما اتكتب ومن غير نص مشاكل، أو مشاكل بقائمة المشاكل
والإجراءات زي ما اتكتبت ومن غير بيان وبيتمسّى مشاكل ضد
البند، والخانات المتقاطعة بتترفض. تصحيح وإلغاء واسترجاع
بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء
والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(n)(iv)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **HSMP compliance**. Compliance:
compliance status of Health and Safety Management Plan:
statement of compliance or listing of issues and actions
taken (or to be taken) to reach compliance,
Appendix B(n)(iv); compliance state is explicit with no
default and crossed fields are refused.)

## إقرار أداء SEA/SH — SEA/SH Performance Declaration

من صفحة العقد: **إقرار أداء SEA/SH**. جدول Appendix C
بيملاه كل مقاول باطن مقترح من المقاول ومش مسمّى في
العقد: اسم مقاول الباطن والتاريخ ومرجع العقد والصفحة،
وبعدين إقرار واحد: (a) مش خاضع لاستبعاد من البنك لعدم
الالتزام بواجبات SEA/SH؛ (b) خاضع لاستبعاد؛ (c) كان
خاضع لاستبعاد وحكم تحكيم في قضية الاستبعاد صدر لصالحه
ودليل الحكم مرفق؛ (d) كان خاضع لاستبعاد سنتين وبعدها
أثبت قدرة والتزام كافيين؛ أو (e) كان خاضع لاستبعاد
سنتين وأرفق دليل محدد على القدرة والالتزام. في (d)
و(e) النموذج بيطلب فترة الاستبعاد واسم المالك واسم
المشروع ووصف العقد وملخص الدليل وبيانات الاتصال.
المخوّل بالتوقيع ولقبه وتاريخ التوقيع وتوقيع المقاول
المقابل بيقفلوا النموذج. كل سجل نموذج إقرار واحد زي ما
اتكتب، ونوع الإقرار صريح من غير افتراضي، وخانات نوع
تاني بتترفض بالاسم ضد البند، وتوقيع المقاول المقابل
صريح اتوقّع أو لسه من غير افتراضي. تصحيح وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف
بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix C
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **SEA/SH Performance
Declaration**. The Appendix C table is filled in by each
subcontractor proposed by the Contractor that was not
named in the Contract; declaration kind is explicit with
no default.)

## قضايا بيئية/اجتماعية غير محلولة — Unresolved ES issues

من صفحة العقد: **قضايا غير محلولة**. تقارير التقدم
بتشمل، تحت الالتزام: قضايا تانية غير محلولة من فترات
تقرير سابقة متعلقة بالبيئة والمجتمع: مخالفات مستمرة،
عطل معدات مستمر، نقص مستمر في أغطية العربيات،
انسكابات ما اتعالجتش، قضايا تعويض أو تفجير مستمرة،
وغيرها، مع الإحالة لأقسام تانية عند الحاجة. كل سجل
قضية واحدة مرحّلة: المرجع وفترة التقرير والقضية
والإحالة بيتكتبوا زي ما هما، ومفيش حاجة بتتخترع.
النوع صريح من غير افتراضي: نوع مسمّى في البند، أو
أخرى بتفاصيلها زي ما اتكتبت وبيتمسّى كده ضد البند،
والتفاصيل على نوع مسمّى بتترفض. تصحيح وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف
بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(n)(v)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Unresolved ES issues**.
Progress reports give, under compliance, other unresolved
issues from previous reporting periods related to
environmental and social, Appendix B(n)(v); kind is
## فحص وتدقيق البنك — Bank inspection/audit

من صفحة العقد: **فحص وتدقيق البنك**. العقد بيطلب السماح
للبنك بفحص كل الحسابات والسجلات والمستندات الأخرى المتعلقة
بعملية الشراء أو الاختيار أو تنفيذ العقد، وتدقيقها بمدققين
يعيّنهم البنك (Appendix A 2.2(e)). كل سجل طلب فحص/تدقيق
واحد: المرجع وتاريخ الطلب والمدقق والطرف بيتكتبوا زي ما
هما. نوع المادة والصلة والوصول صريحين من غير افتراضي:
اتسمح بتفاصيل الوصول زي ما اتكتبت، أو اترفض بسبب الرفض
زي ما اتكتب وبيتمسّى كده ضد البند، وخانات الحالة التانية
بتترفض. تصحيح وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ،
والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix A 2.2(e)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Bank inspection/audit**. The
contract requires permitting the Bank to inspect all
accounts, records and other documents relating to the
procurement process, selection and/or contract execution,
and have them audited by auditors appointed by the Bank,
Appendix A 2.2(e); material kind, relation and access are
explicit with no default.)

## رفض الترسية — Award rejections

من صفحة العقد: **رفض الترسية**. البنك بيرفض مقترح
الترسية لو قرر إن الشركة أو الفرد الموصى بالترسية عليه،
أو أي حد من موظفينه أو وكلائه أو استشاريي/مقاولي الباطن
أو مقدمي الخدمة أو الموردين أو موظفينهم، شارك مباشرة أو
غير مباشرة في ممارسات فساد أو احتيال أو تواطؤ أو إكراه أو
عرقلة في المنافسة على العقد (Appendix A 2.2(b)). كل سجل
قرار واحد: المرجع والطرف الموصى به وتاريخ القرار بيتكتبوا
زي ما هما. الممارسة والفاعل والمشاركة صريحين من غير
افتراضي. النتيجة صريحة: اترفضت بتفاصيل الرفض زي ما
اتكتبت ومن غير أساس، أو ما اترفضتش بالأساس زي ما اتكتب
ومن غير تفاصيل وبيتمسّى كده ضد البند، والخانات المتقاطعة
بتترفض. تصحيح وإلغاء واسترجاع بسبب مكتوب والتاريخ
محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix A 2.2(b)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Award rejections**. The Bank
rejects a proposal for award if it determines the
recommended firm or individual, its personnel, agents,
sub-consultants, sub-contractors, service providers,
suppliers and/or their employees engaged directly or
indirectly in corrupt, fraudulent, collusive, coercive or
obstructive practices in competing for the contract,
Appendix A 2.2(b); practice, actor, engagement and outcome
are explicit with no default and crossed fields refused.)

## متطلب الأخلاقيات — Ethics requirement

من صفحة العقد: **متطلب الأخلاقيات**. البنك بيطلب من
المقترضين (بما فيهم المستفيدين من تمويل البنك) ومقدمي
العروض والاستشاريين والمقاولين والموردين ومقاولي
واستشاريي الباطن ومقدمي الخدمات وأي وكلاء (معلنين أو
غير معلنين) وأفرادهم، مراعاة أعلى معايير الأخلاقيات
أثناء عملية الشراء والاختيار وتنفيذ عقود ممولة من
البنك، والامتناع عن الغش والفساد. كل سجل تعهد طرف
واحد: المرجع والتاريخ والطرف بيتكتبوا زي ما هما،
ومفيش حاجة بتتخترع. نوع الطرف والمرحلة والوضع صريحين
من غير افتراضي: التزام متلاحظ ببيانه ومن غير نص قلق،
أو قلق بتفاصيله ومن غير بيان وبيتمسّى كده ضد البند،
والخانات المتقاطعة بتترفض. تصحيح وإلغاء واسترجاع
بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض
الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix A 2.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Ethics requirement**. The Bank
requires the parties named in Appendix A 2.1 to observe
the highest standard of ethics during procurement,
selection and contract execution, and refrain from Fraud
and Corruption; party kind, phase and standing are
explicit with no default.)

## تصنيف الممارسات — Practice classification

من صفحة العقد: **تصنيف الممارسات**. البنك بيعرّف الممارسات
الفاسدة والاحتيالية والتواطؤية والإكراهية والعرقلية
(Appendix A 2.2(a)(i)–(v))، والعرقلة إما (a) إتلاف/تزوير/
تغيير/إخفاء أدلة أو أقوال كاذبة أو تهديد/مضايقة/ترهيب
لإعاقة تحقيق أو إفصاح، أو (b) أفعال مقصود بيها إعاقة
جوهرية لحقوق فحص وتدقيق البنك 2.2(e). كل سجل تصنيف سلوك
واحد: المرجع والتاريخ والطرف والسلوك زي ما اتكتبوا.
الممارسة والنتيجة صريحين من غير افتراضي، وصورة العرقلة
للعرقلة بس، وخانات الحالة التانية بتترفض. تصحيح وإلغاء
واسترجاع بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض
الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix A 2.2(a)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Practice classification**. The
Bank defines corrupt, fraudulent, collusive, coercive and
obstructive practices, Appendix A 2.2(a)(i)–(v), obstructive
being (a) investigation/disclosure impeding or (b) acts
intended to materially impede inspection/audit rights under
2.2(e); practice and outcome are explicit with no default.)

## إفصاح الملكية المستفيدة — Beneficial ownership disclosure

من صفحة العقد: **إفصاح الملكية المستفيدة**. نموذج
الإفصاح بيملاه مقدم العطاء الناجح، ونموذج منفصل لكل
عضو تحالف، والمعلومات حديثة بتاريخ التقديم. المالك
المستفيد شخص طبيعي بيملك أو بيتحكم في مقدم العطاء
بتحقيق شرط أو أكتر: حيازة 25% أو أكتر من الأسهم
مباشرة أو غير مباشرة، أو 25% أو أكتر من حقوق
التصويت، أو حق تعيين أغلبية مجلس الإدارة أو ما
يعادله. كل سجل نموذج واحد: المرجع ومقدم العطاء
وتاريخ التقديم والموقّع المخوّل ولقبه وتاريخ التوقيع
بيتكتبوا زي ما هما، ومفيش حاجة بتتخترع. الاختيار
صريح من غير افتراضي: (i) بيانات مالك مستفيد بهويته
(الاسم كامل والجنسية وبلد الإقامة) وإجابة أيوه/لأ
لكل شرط وبشرط واحد على الأقل أيوه، أو (ii) إعلان مفيش
مالك مستفيد بيحقق الشروط بأساسه ومن غير خانات مالك،
أو (iii) إعلان عدم القدرة على تحديد مالك مستفيد بشرح
السبب ومن غير خانات مالك، والخانات المتقاطعة بتترفض.
تصحيح وإلغاء واسترجاع بسبب مكتوب والتاريخ محفوظ،
والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Section X
Beneficial Ownership Disclosure Form
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Beneficial ownership
disclosure**. The successful Bidder completes the form,
a separate form for each JV member, current as of
submission; the option and each 25%/board condition are
explicit with no default.)

## إخطار نية الترسية — Notification of Intention to Award

من صفحة العقد: **إخطار نية الترسية**. الإخطار بيتبعت
لكل مقدم عرض قدم عرضًا (إلا لو استلم قبل كده إخطار
استبعاد في مرحلة وسيطة)، وبيتبعت لكل المقدمين في نفس
الوقت بالإيميل أو الفاكس في تاريخ مكتوب، وإرساله بيبدأ
فترة التوقف Standstill Period. الإخطار بيسمّي المقدم
الناجح وسبب أو أسباب عدم نجاح عرض المستلم، وأثناء فترة
التوقف المستلم يقدر يطلب توضيح debriefing و/أو يقدم
شكوى متعلقة بالشراء بتطعن في قرار الترسية. كل سجل
إخطار واحد لمقدم واحد: المرجع وتاريخ الإرسال والمستلم
والمقدم الناجح بيتكتبوا زي ما هما، ومفيش تاريخ فترة
توقف أو موعد نهائي بيتحسب أو بيتخترع. طريقة الإرسال
ووضع المستلم والرد صريحين من غير افتراضي: ناجح من غير
سبب عدم نجاح، أو غير ناجح بسبب مكتوب؛ ومفيش رد بأساسه
ومن غير تاريخ/تفاصيل رد، أو طلب توضيح/شكوى بتاريخه
وتفاصيله ومن غير أساس عدم رد، والخانات المتقاطعة
بتترفض. تصحيح وإلغاء واسترجاع بسبب مكتوب والتاريخ
محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 Section X
Contract Forms, Notification of Intention to Award
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Notification of Intention to
Award**. Transmitted to all Bidders simultaneously by
email/fax; transmission begins the Standstill Period,
during which a debriefing may be requested and/or a
Procurement-related Complaint submitted; transmission
method, recipient standing and response are explicit
with no default and crossed fields refused.)

## صلاحية العطاء — Bid validity

من صفحة العقد: **صلاحية العطاء**. العطاءات بتفضل صالحة
لحد التاريخ المحدد في BDS أو أي تاريخ ممدود متعدل حسب
ITB 8، والعطاء اللي مش صالح لحد التاريخ ده بيترفض كغير
مستجيب. في ظروف استثنائية وقبل الانتهاء، صاحب الشغل
ممكن يطلب كتابةً تمديد الصلاحية؛ ولو ضمان عطاء مطلوب
حسب ITB 19 بيتمدد كمان 28 يوم بعد تاريخ الصلاحية
الممدود، وبيتسجل زي ما اتكتب ومابيتحسبش. مقدم العرض
ممكن يرفض الطلب من غير ما يخسر ضمان العطاء، والمنح ما
بيسمحش بتعديل العطاء إلا حسب ITB 18.3. كل سجل صلاحية
مقدم عرض واحد: المرجع والتاريخ ومقدم العرض وتاريخ
الصلاحية بيتكتبوا زي ما هما، ومفيش حاجة بتتخترع.
الوضع والتمديد صريحين من غير افتراضي، والخانات
المتقاطعة بتترفض. تصحيح وإلغاء واسترجاع بسبب مكتوب
والتاريخ محفوظ، والعقد المؤرشف بيرفض الإنشاء والتصحيح
والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 ITB 18
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Bid validity**. Bids remain
valid until the BDS date or any extended date; a Bid not
valid until that date is rejected as nonresponsive, and a
Bidder may refuse an extension request without forfeiting
its Bid Security; standing and extension are explicit
with no default.)
## ضمان العطاء — Bid security

من صفحة العقد: **ضمان العطاء**. مقدم العرض بيقدّم مع
الجزء الفني من عرضه إقرار ضمان عطاء (نموذج القسم
الرابع) أو ضمان عطاء بالمبلغ والعملة المحددين في BDS،
زي ما BDS بيحدد. ضمان العطاء ضمان عند الطلب: ضمان غير
مشروط من بنك أو مؤسسة مالية غير مصرفية، أو اعتماد
مستندي غير قابل للإلغاء، أو شيك مصرفي/معتمد، أو ضمان
آخر محدد في BDS، وصالح 28 يوم بعد انتهاء صلاحية
العرض — بيتسجل زي ما اتكتب ومبيتحسبش. بيترجّع بأسرع
ما يمكن لما مقدم العرض الناجح يوقّع العقد ويقدّم ضمان
الأداء (والبيئي/الاجتماعي لو مطلوب)، وممكن يتصادر لو
مقدم العرض سحب عرضه قبل انتهاء صلاحيته أو الناجح ما
وقّعش العقد أو ما قدّمش الضمان. كل سجل أداة واحدة من
مقدم عرض واحد: المرجع والتاريخ ومقدم العرض بيتكتبوا زي
ما هما، ومفيش حاجة بتتخترع. الأداة وصورة الضمان
والنتيجة صريحين من غير افتراضي، والخانات المتقاطعة
بتترفض، والإقرار ما بيتصادرش. تصحيح وإلغاء واسترجاع
بسبب مكتوب والتاريخ محفوظ، والعقد المؤرشف بيرفض
الإنشاء والتصحيح والإلغاء.
المصدر: World Bank SPD Small Works سبتمبر 2025 ITB 19
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Bid security**. The Bidder
furnishes a Bid-Securing Declaration or a Bid Security
as specified in the BDS; the security is returned after
signing and furnishing Performance Security, and may be
forfeited on the ITB 19.7 grounds; instrument, form and
outcome are explicit with no default.)

## قائمة الحساب الختامي — Final account checklist

من صفحة العقد: **قائمة الحساب الختامي**، 13 بندًا من التصميم
`docs/price-claims-payment.md`: الكميات النهائية، أوامر التغيير،
فروق الأسعار، المطالبات، التأخير، استلام المالك، الدفعة المقدمة، المحتجز،
الخصومات، دفتر الدفعات، تقديم الحساب الختامي ورد مدير المشروع،
الإبراء، وأرقام الإغلاق. مفيش بند متعلم عليه من الأول؛ كل بند
يتم بمرجع دليل وتاريخ مسجل أو «لا ينطبق» بسبب (السبب فوق 50,000 حرف يترفض باسمه وطوله، زي مرجع الدليل)، وإعادة الفتح
بسبب والتاريخ كله محفوظ ومفيش حاجة بتتمسح. أرقام الإغلاق
(قيمة العقد النهائية المعدلة، المعتمد، صافي المستحق، المدفوع،
الباقي، المحتجز لسه المحتجَز وشرط صرفه، رصيد الدفعة المقدمة،
غرامة التأخير) بتظهر بتاريخ عرض تختاره، والهوية صافي المعتمد =
المدفوع + الباقي مكتوبة. المصادر: SPD GCC 59 (حساب ختامي
تفصيلي قبل نهاية فترة الضمان، ومدير المشروع يصدق أو يجدول
تصحيحات خلال 56 يومًا — الساعة بتظهر في نظام SPD من تاريخ
التقديم المسجل) وGCC 58.1 (المالك يستلم الموقع والأعمال خلال
7 أيام من شهادة الإتمام — آخر ميعاد بيتحسب من تاريخ الشهادة
المسجل على الختامي المعتمد وبيتسمّى باقي/متأخر عند تاريخ العرض،
والاستلام المتسجل بعد الميعاد بيتسمّى متأخر بكام يوم ومش بيترفض،
ولو تاريخ الشهادة مش مسجل الميعاد مش بيتحسب ومش بيتخمّن)
وGCC 50/51/53
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>)،
وFAR 52.232-5 للدفع النهائي والإبراء
(<https://www.acquisition.gov/far/52.232-5>). البرنامج مش بيقرر
إن الحساب الختامي اتقبل؛ بيوري المحسوم والمفتوح. واللي بعد
القائمة: لو لسه فيه محتجز محتجَز، أرقام الإغلاق بتسمّي تاريخ
انتهاء فترة ضمان العيوب (تاريخ شهادة الإتمام المسجل على الختامي
المعتمد + فترة الضمان المسجلة في إعدادات العقد، أيام PCC 38.1
بالضبط أو شهور كاملة للعقود القديمة) والمبلغ والأيام الباقية
أو المتأخرة عند تاريخ العرض، ونفس التاريخ هو «التالي» في كل
العقود وبيتعدّ في مواعيد حمل الشغل القريبة؛ لو التاريخ أو
الفترة مش مسجلين بيقول كده ومش بيخمّن ميعاد (GCC 50.2، نفس
مصدر SPD فوق).

## إخطارات العيوب — Defect notices

من صفحة العقد: **إخطارات العيوب**. كل إخطار من مدير المشروع
بيتسجل برقمه وبيانه وتاريخ الإخطار وآخر ميعاد إصلاح مكتوب فيه
ومرجعه؛ نفس الرقم مرتين (ولو اختلفت حالة الحروف أو مسافة أو حرف
مخفي) بيترفض باسمه. الإصلاح بيتسجل بتاريخه واعتماد مدير المشروع
بتاريخه ومرجعه، وكل خطوة بتتلغي أو تتصحح من نفس الشاشة بسبب
مكتوب والتاريخ محفوظ: إعادة فتح الاعتماد، سحب إخطار اتسجل غلط
واسترجاعه، وإلغاء تكلفة مقيّمة. طول ما عيب مُبلَّغ واقف مش
مصلّح، فترة الضمان ممتدة وصرف نص المحتجز التاني واقف حتى بعد
تاريخ انتهاء الفترة، والرفض بيسمّي رقم الإخطار وميعاد الإصلاح؛
الصرف بيعدي بس لما كل العيوب المُبلَّغة يبقى إصلاحها معتمد من
مدير المشروع، أو لما تكلفة العيب غير المصلّح تتقيّم من مدير
المشروع بمبلغ وسبب وتاريخ وتتخصم بسطر خصم مسمى برقم الإخطار على
مستخلص صرف المحتجز نفسه (حذف سطر الخصم بيوقف الاعتماد باسمه).
مفيش تاريخ أو ميعاد أو مبلغ افتراضي؛ كل قيمة من الإخطار/التقييم
اللي في إيدك. تاريخ انتهاء الفترة بيتحسب من شهادة الإتمام + أيام
PCC 38.1 المسجلة بالضبط (أو الشهور الكاملة لعقد قديم مسجل كده).
المصادر: SPD GCC 38 (إخطار العيوب وميعاد الإصلاح
وامتداد الفترة طول ما العيب واقف) و39.1 (تكلفة العيب غير
المصلّح بيقيّمها مدير المشروع والمقاول يدفعها) و50.2 (النص التاني
بعد الفترة واعتماد إصلاح كل العيوب المُبلَّغة)
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(Defect notices gate the second retention half: a standing
notified defect extends the defects period and blocks release even
after its date, until PM-certified corrected or its assessed cost
is deducted as a named line.)

## قائمة الملاحظات قبل التسليم — Snagging / punch list

من صفحة العقد: **قائمة الملاحظات**. المهندس بيلف على الشغل قبل
التسليم ويسجل كل بند ناقص أو مش مظبوط بمكانه والطرف المسؤول عن
إصلاحه وتاريخ رفعه وميعاد بيكتبه هو — البرنامج ما بيخترعش ميعاد
ولا بيفرض فترة إصلاح، والخانة الفاضية بتترفض باسمها. نفس المرجع
مرتين بيترفض بمرجعه — والسجل واحد، فمرجع بند ملاحظات هو نفسه رقم
إخطار عيب متسجل بيترفض باسمه برضه، والعكس. المسؤول يعلّم البند
جاهز لإعادة الفحص،
وإعادة الفحص باسم الفاحص وتاريخها: ناجحة تقفل البند، وراسبة
ترجّعه مفتوح بسبب مكتوب وعدد مرات الفحص محفوظ في تاريخه. سحب
بند اترفع غلط واسترجاعه وفتح المقفول وتصحيح المكان/المسؤول/
الميعاد كلها من نفس الشاشة بسبب مكتوب. الشاشة بتعدّ الواقف
والمقفول واللي عدّى ميعاده، وبتجمع الواقف حسب المكان وحسب
المسؤول، وكشف CSV سطر لكل بند. القائمة دي في نفس سجل إخطارات
العيوب لكنها مش إخطارات GCC 38: بند ملاحظات مفتوح ما بيمدش فترة
ضمان العيوب ولا بيوقف صرف نص المحتجز التاني؛ البوابة دي لإخطارات
العيوب المُبلَّغة بس.
(Snagging punch list by location and responsible party with
user-entered due dates; ready then reinspection pass closes,
fail reopens with reason and count kept; counts by location and
party, overdue named, CSV export. Open snags never block
retention — the GCC 38 gate is defect notices only.)

## أوامر الشراء والاستلام وفواتير المورد — Purchase orders, deliveries, supplier invoices

من صفحة العقد: **أوامر الشراء والاستلام والفواتير**. كل أمر شراء
بمرجع ومورد وتاريخ وشروط دفع بالأيام المستخدم بيكتبها من اتفاقه
مع المورد — البرنامج ما بيخترعش شروط ولا بيختارها سلفًا، وأمر
من غير شروط مكتوبة بيترفض بالاسم. البنود بتتضاف من الشاشة أو
تستورد CSV (`description,unit,qty_ordered,unit_price`) بترميز
يختاره المستخدم وفاصل `,` أو `;` بيتسمّى؛ أي سطر غلط بيتمسّى
برقمه والملف كله 0 imported. أذون الاستلام بكميات جزئية لكل بند،
وفواتير المورد بكمية وسعر لكل بند؛ نفس مرجع الأمر أو الإذن أو
الفاتورة مرتين بيترفض بمرجعه ومفيش حساب بيتدبل. وبند الشراء
هويته الوصف والوحدة على نفس الأمر: إعادة استيراد نفس ملف البنود
أو ملف مصلّح لنفس البند بيترفض مسمّيًا البند والملف كله 0 imported،
فمجموع الأمر ما بيتدبلش أبدًا.

المطابقة الثلاثية على الشاشة وفي كشف CSV: المستحق من كل فاتورة
هو الأصغر من الكمية المطلوبة والمستلمة بأذون واقفة والمفوترة،
بسعر أمر الشراء، وبيتوزع فاتورة فاتورة بترتيب التسجيل فمجموع
المستحق ما يعدّيش قيمة الأمر أبدًا. فرق سعر الفاتورة عن سعر
الأمر والكمية المفوترة زيادة عن المطلوب أو المستلم بيظهروا
«غير مستحق» بالرقم ومابيتدفعوش في صمت؛ والاستلام الزيادة عن
المطلوب والمستلم لسه ما اتفوترش واللي لسه هيتسلّم باينين لكل
بند. تاريخ استحقاق الفاتورة = تاريخها + أيام الشروط المكتوبة
على الأمر. إلغاء إذن استلام أو فاتورة أو أمر واسترجاعه وتصحيح
الشروط كلها من الشاشة بسبب مكتوب والتاريخ محفوظ، والمطابقة
بتتحسب من جديد عند خطوة المستحق فإلغاء إذن بينزّل المستحق
فورًا. كل فعل شراء مقبول (بند أو إذن استلام أو فاتورة أو إلغاء
أو استرجاع أو تصحيح شروط أو استيراد بنود) بيكتب سطر واحد في
سجل التعديلات على صفحة العقد، والمرفوض مابيكتبش حاجة. الفلوس
والكميات Decimal من أولها لآخرها. كشف المطابقة المصدّر بيرجع
استيراد بنود زي ما هو في أمر جديد (قسم الفواتير والإجماليات
تقرير مش بنود، وإعادة استيراده في نفس الأمر بتترفض صفر
دخل)، وتصدير موقف التكلفة شايل تقسيم الالتزامات
باطن/شراء/أخرى جنب إجماليها عشان الموقف يتعاد إدخاله من
التصدير لوحده.
(A purchase line's identity on an order is its description and unit: reimporting the same lines file, or a corrected file for a recorded line, is refused naming the line with 0 imported, and adding the same line again on the screen is refused naming the recorded line, so the order total never doubles. Purchase orders with user-entered payment terms in days, partial
delivery notes and supplier invoices; payable per invoice is the
smallest of ordered, received and invoiced quantity at the order
price, allocated in recorded order so the total never passes the
order total. Variance and excess are named not payable; due date
is invoice date plus the entered terms. No rule here comes from a
published source: the terms are the user's own agreement, entered
by name, and the match rule is stated above in full. Every accepted
purchase action — line, delivery, invoice, cancel, restore, terms
correction, lines import — writes one audit-trail row on the
contract page; a refused action writes none. The exported
match statement imports back unchanged as lines into a fresh
order (its invoice and totals sections are a report, never
lines, and importing it again into the same order is refused
with 0 imported), and the cost-position export carries the
commitments split — subcontract, purchase, other — beside
its total, so the position can be re-entered from the export
alone.)

## الكفالات والضمانات — Bonds and guarantees

من صفحة العقد: **الكفالات والضمانات**. سجل واحد بيجمع الضمانات
المسجلة أصلًا: ضمان الأداء GCC 54.1، ضمان الدفعة المقدمة GCC 53.1،
وضمان استبدال المحتجز GCC 50.2، من غير ما يتعمل سجل تاني. كل ضمان
بيظهر بمبلغه Decimal وعملته وتاريخ انتهائه وآخر ميعاد مطالبة،
والميعاد ده بتنقله انت من صياغة الضمان وبيتسجل على نفس السجل
بسبب مكتوب — البرنامج ما بيخترعش ميعاد مطالبة ولا أفق تنبيه:
انت تكتب تاريخ اليوم وأفق التنبيه بالأيام، والصفحة تسمّي المنتهي
والمستحق خلال الأفق واللي لسه من غير ميعاد مسجل، والإجماليات لكل
عملة لوحدها (قائم/منتهي/مستحق خلال الأفق) ومابتتخلطش، والملغي
بره الإجماليات. ضمان استبدال المحتجز بياخد تاريخ انتهائه من نفس
الصفحة. تصدير CSV بنفس الأرقام، والعقد المؤرشف بيرفض تسجيل ميعاد.
المصدر: World Bank SPD Small Works GCC 50.2 و53.1 و54.1
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(One register over the performance, advance and
retention-substitution guarantees already recorded. The claim
deadline is copied by you from the bond wording and stored on the
existing record with a written reason; the as-of date and alert
horizon in days are entered by you, never defaulted. Totals per
currency: standing, expired, due within horizon. CSV export carries
the same figures.)

## النسخ الاحتياطي والاسترجاع — Backup and restore

من الشاشة الرئيسية: **نسخة احتياطية** بتنزّل نسخة قاعدة البيانات
كاملة باسم فيه تاريخها وساعتها وأجزاء الثانية
(`claimward-backup-YYYYMMDD-HHMMSS-ffffff.sqlite3`) فنسختين ورا بعض
ما يكتبوش فوق بعض، و**استرجاع** بيرفع نسخة، بيتحقق `integrity_check` وإن مفيش صف بيشاور على سجل مش موجود (`foreign_key_check`)، وتحذير الرجوع بيعدّ سجلات الخمسة (مواد/يومية/سجل/تكلفة/شراء) في النسخة والحالي عشان تتحقق قبل التأكيد،
وبيحذّر ويرفض لو النسخة أقدم من شغل معتمد حالي (rollback صامت ممنوع)
إلا بتأكيد صريح، وكل رفض استرجاع بيسمّي الملف اللي اخترته، ونسخة
تالفة أو مقطوعة تترفض باسمها ومفيش حاجة
تتاسترجع والقاعدة الحالية سليمة. يدويًا: وقّف البرنامج وانسخ ملف القاعدة؛ الاسترجاع
اليدوي بنسخ الملف فوقه وانت موقّف، وبعدها شغّل وطابق الإجماليات.
لو ملف القاعدة نفسه تالف أو مش قاعدة Claimward أصلًا، البرنامج
بيرفض يبدأ برسالة مسمّية وبيخرج بكود 1 من غير ما يغيّر حاجة:
شيل الملف على جنب واسترجع نسخة احتياطية وحاول تاني. (If the
database file itself is corrupt or not a Claimward database, the
program refuses to start with a named message and exit code 1,
changing nothing: set the file aside, restore a backup copy, and
try again.)


## الاختبارات — Tests

```bash
.venv/bin/python -m unittest discover -s tests
```

تشمل المشروع المحسوب بالإيد من ملفات `fixtures/` نفسها رقمًا برقم
(ثلاثة مستخلصات وختامي، بند تجاوز المقايسة، أمر تغيير معتمد، خصم
استشاري، غرامة تأخير، صرف نصف المحتجز)، وسنة كاملة محسوبة بالإيد
(12 مستخلصًا ورا بعض، مستخلص مرتجع ونسخته المعادة، عقد FAR موازٍ
بعملة وتقريب مختلفين، وتقرير ربع سنوي/سنوي يطابق جمع المستخلصات
المعتمدة المذكورة)، وأخطاء الاستيراد الستة، ومسارات العكس
والتصحيح، ويوم المهندس عبر مسارات الويب نفسها.

## Not connected

كل موديولات البرنامج (`claimward/__main__.py`، `web.py`، `store.py`،
`domain.py`، `importing.py`، `money.py`) موصولة بيوم المهندس من
الشاشة. غير الموصول بيوم المستخدم: `fixtures/make_xlsx.py` — مولّد
ملفات الاختبار التجريبية فقط، لا يستخدمه البرنامج ولا الشاشة.
(Every program module is reached from the screen in the engineer's
day; only the test-fixture generator is not connected.)
