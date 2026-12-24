# تمرین ۴: طراحی و مستندسازی کامل یک سرویس نمونه (Library Catalog & Reservation Service)

این تمرین بر اساس **فصل ۱۹ کتاب مهندسی نرم‌افزار سامرویل (ویرایش ۹)، بخش `19.2 Service engineering`** طراحی، پیاده‌سازی و مستندسازی شده است.

- **دانشجو:** محمدمهدی قاسمی | **شماره دانشجویی:** `405119251` | **کلاس:** چهارشنبه
- **نام سرویس:** `LibraryCatalogAndReservationService`
- **نسخه:** `1.0.0` (مسیر پایه: `/api/v1`)
- **نوع سرویس (طبق طبقه‌بندی اسلایدهای ۲۳–۲۵ سامرویل):**
  - **رده:** `Business Service` (مرتبط با فرآیند کسب‌وکار کتابخانه دانشگاه)
  - **الگو:** ترکیبی از `Entity-oriented` (عملیات‌های روی موجودیت کتاب) و `Task-oriented` (عملیات‌های رزرو و لغو رزرو)

---

## ساختار فایل‌ها

```text
exercises/exercise-4-service-design/
├── README.md              # مستندات کامل سرویس مطابق فصل ۱۹ سامرویل
├── library_service.py     # پیاده‌سازی سرویس با Python + FastAPI + SQLite
├── service.wsdl           # قرارداد رسمی WSDL 2.0 (بخش‌های types / interface / binding / service)
├── openapi.json           # قرارداد رسمی OpenAPI 3.x (تولیدشده از FastAPI)
├── test_client.py         # کلاینت تست Black-box (حالت‌های معتبر و خطاها)
├── run_demo.ps1           # اسکریپت اجرای خودکار سرور، تست و پاک‌سازی
├── requirements.txt       # وابستگی‌های پایتون
└── .gitignore
```

---

## ۱. شناسایی کاندید سرویس و نیازمندی‌ها (`Sommerville 19.2.1`)

### ۱.۱. پاسخ به ۶ سؤال شناسایی سرویس (اسلاید ۲۸)

| # | سؤال سامرویل | پاسخ برای سرویس کتابخانه |
| :-: | --- | --- |
| ۱ | آیا به یک موجودیت منطقی واحد در فرآیندهای مختلف مرتبط است؟ | بله؛ موجودیت **کتاب و رزرو امانت** در پرتال دانشجویی، اپ موبایل و سیستم میز امانت استفاده می‌شود. |
| ۲ | آیا کاری است که افراد/بخش‌های مختلف انجام می‌دهند؟ | بله؛ دانشجویان، کتابداران و سیستم‌های جستجو به بررسی موجودی و رزرو نیاز دارند. |
| ۳ | آیا سرویس مستقل است (بدون `requires` interface)؟ | بله؛ مستقل اجرا می‌شود و به کامپوننت یا سرویس بیرونی دیگری وابستگی اجباری ندارد. |
| ۴ | آیا نیاز به نگهداری حالت (`state`) یا دیتابیس دارد؟ | **واسط سرویس بی‌حالت (`Stateless`)** است (در هر درخواست تمام اطلاعات لازم مثل `studentId` ارسال می‌شود) و داده‌های پایدار کتاب و رزرو در دیتابیس **SQLite** نگهداری می‌شوند. |
| ۵ | آیا می‌تواند توسط کلاینت‌های بیرون از سازمان هم استفاده شود؟ | بله؛ با پروتکل استاندارد HTTP/JSON و قرارداد WSDL/OpenAPI قابل استفاده در هر زبان و سیستمی است. |
| ۶ | آیا کاربران مختلف نیازمندی‌های غیرعملکردی متفاوتی دارند؟ | بله؛ جستجو می‌تواند عمومی و سریع باشد، اما رزرو/لغو نیاز به بررسی هویت `studentId` و محدودیت تعداد نسخه دارد. |

### ۱.۲. نیازمندی‌های عملکردی (`Functional Requirements`)
1. کاربر/سیستم باید بتواند کتاب‌ها را بر اساس کلیدواژه (عنوان، نویسنده یا ISBN) و دسته‌بندی جستجو کند.
2. کاربر/سیستم باید بتواند مشخصات کامل یک کتاب را با `isbn` دریافت کند.
3. کاربر/سیستم باید بتواند تعداد نسخه‌های موجود و در صورت نبود نسخه، نزدیک‌ترین تاریخ در دسترس شدن کتاب را بررسی کند.
4. دانشجو باید بتواند یک کتاب موجود را برای **۱ تا ۱۴ روز** رزرو کند و کد پیگیری (`reservationId`) دریافت کند.
5. دانشجو باید بتواند رزرو فعال خود را لغو کند تا نسخه مجدداً به موجودی کتابخانه بازگردد.
6. سرویس باید برای کشف و پایش خود، مسیرهای `GET /health`، `GET /service-info` و `GET /wsdl` را ارائه دهد.

### ۱.۳. نیازمندی‌های غیرعملکردی (`Non-Functional Requirements`)
- **استقلال از زبان و پلتفرم:** تبادل داده با JSON روی HTTP (و قرارداد معادل XML/WSDL).
- **امنیت ورودی:** تمام پرس‌وجوهای SQL با پارامتر `?` اجرا می‌شوند تا از **SQL Injection** جلوگیری شود.
- **محدودیت مالکیت در لغو رزرو:** فقط همان `studentId` که رزرو را ثبت کرده مجاز به لغو آن است (`HTTP 403`).
- **یکپارچگی داده:** تعداد نسخه‌های موجود (`available_copies`) هیچ‌گاه منفی یا بیشتر از کل نسخه‌ها (`total_copies`) نمی‌شود.
- **عملکرد و دسترس‌پذیری هدف (نمونه طراحی):** پاسخ‌گویی زیر `200ms` برای عملیات‌های خواندنی در بار سبک محلی (تا `20` درخواست بر ثانیه).
- **عدم وجود UI اختصاصی:** این سرویس برای فراخوانی برنامه‌به‌برنامه طراحی شده و رابط تعاملی Swagger (`/docs`) صرفاً برای تست و بررسی مستندات فراهم است.

### ۱.۴. توصیف عملکردی عملیات‌ها (الگوی اسلایدهای ۳۲–۳۳ سامرویل)

| Operation | Description |
| --- | --- |
| `SearchBooks` | کتاب‌ها را بر اساس کلیدواژه (`query`) و/یا دسته‌بندی (`category`) جستجو می‌کند و فهرست نتایج به همراه تعداد کل را برمی‌گرداند. |
| `LookupBook` | تمام مشخصات یک کتاب (عنوان، نویسنده، دسته، سال انتشار، تعداد کل و موجودی) را بر اساس `isbn` نمایش می‌دهد. |
| `CheckAvailability` | وضعیت موجود بودن کتاب، تعداد نسخه‌های آزاد و در صورت ناموجود بودن، نزدیک‌ترین تاریخ در دسترس شدن را اعلام می‌کند. |
| `ReserveBook` | برای دانشجو یک رزرو فعال ثبت می‌کند، یک نسخه از موجودی کم می‌کند و تاریخ سررسید (`dueDate`) برمی‌گرداند. |
| `CancelReservation` | رزرو فعال متعلق به دانشجو را لغو می‌کند و نسخه را به موجودی کتابخانه برمی‌گرداند. |

---

## ۲. طراحی واسط و قرارداد سرویس (`Sommerville 19.2.2`)

در این طراحی دو اصل کلیدی سامرویل (صفحه ۵۲۲) رعایت شده است:
- **حداقل‌سازی تعداد پیام‌ها:** هر عملیات تمام اطلاعات مورد نیاز را در یک رفت‌وبرگشت پیام (`in-out`) مبادله می‌کند.
- **مدیریت خطا بر عهده مصرف‌کننده:** سرویس سیاست رسیدگی به خطا را تحمیل نمی‌کند و فقط Exceptionها را با کد و پیام استاندارد گزارش می‌دهد (صفحه ۵۲۳).

### ۲.۱. طراحی واسط منطقی (`Logical Interface Design` — الگوی شکل `19.9`)

| Operation | HTTP Binding | Inputs (`*In`) | Outputs (`*Out`) | Exceptions (`*Fault`) |
| --- | --- | --- | --- | --- |
| `SearchBooks` | `GET /api/v1/books` | `SearchBooksIn`: `query?`, `category?` | `SearchBooksOut`: `total`, `items[]` | `INVALID_QUERY` (`1`) |
| `LookupBook` | `GET /api/v1/books/{isbn}` | `LookupBookIn`: `isbn` | `LookupBookOut`: مشخصات کامل کتاب | `INVALID_ISBN` (`2`), `BOOK_NOT_FOUND` (`3`) |
| `CheckAvailability` | `GET /api/v1/books/{isbn}/availability` | `CheckAvailabilityIn`: `isbn` | `CheckAvailabilityOut`: `isbn`, `availableCopies`, `isAvailable`, `nextAvailableDate?` | `INVALID_ISBN` (`2`), `BOOK_NOT_FOUND` (`3`) |
| `ReserveBook` | `POST /api/v1/reservations` | `ReserveBookIn`: `studentId`, `isbn`, `days` | `ReserveBookOut`: `reservationId`, `studentId`, `isbn`, `title`, `reservedAt`, `dueDate`, `status` | `INVALID_ISBN` (`2`), `BOOK_NOT_FOUND` (`3`), `INVALID_STUDENT_ID` (`4`), `INVALID_DAYS` (`5`), `NO_COPIES_AVAILABLE` (`6`), `DUPLICATE_ACTIVE_RESERVATION` (`7`) |
| `CancelReservation` | `DELETE /api/v1/reservations/{reservationId}?studentId=...` | `CancelReservationIn`: `reservationId`, `studentId` | `CancelReservationOut`: `reservationId`, `isbn`, `status`, `cancelledAt` | `INVALID_STUDENT_ID` (`4`), `RESERVATION_NOT_FOUND` (`8`), `UNAUTHORIZED_STUDENT` (`9`), `ALREADY_CANCELLED` (`10`) |

#### قالب یکپارچه خطاها و جدول کدهای خطا (`FaultEnvelope`)

```json
{
  "error": {
    "errCode": 6,
    "code": "NO_COPIES_AVAILABLE",
    "message": "No available copies left for this book.",
    "details": "isbn=9780133943030"
  }
}
```

| `errCode` | `code` | HTTP | توضیح |
| :-: | --- | :-: | --- |
| `1` | `INVALID_QUERY` | `400` | عبارت جستجو یا دسته‌بندی خالی/بیش‌ازحد طولانی است. |
| `2` | `INVALID_ISBN` | `400` | فرمت ISBN باید دقیقاً ۱۰ یا ۱۳ رقم باشد. |
| `3` | `BOOK_NOT_FOUND` | `404` | کتابی با این ISBN ثبت نشده است. |
| `4` | `INVALID_STUDENT_ID` | `400` | شماره دانشجویی باید دقیقاً ۹ رقم باشد. |
| `5` | `INVALID_DAYS` | `400` | مدت رزرو باید بین `1` تا `14` روز باشد. |
| `6` | `NO_COPIES_AVAILABLE` | `409` | نسخه آزادی از کتاب موجود نیست. |
| `7` | `DUPLICATE_ACTIVE_RESERVATION` | `409` | دانشجو همین حالا رزرو فعال برای این کتاب دارد. |
| `8` | `RESERVATION_NOT_FOUND` | `404` | رزروی با این شناسه وجود ندارد. |
| `9` | `UNAUTHORIZED_STUDENT` | `403` | رزرو متعلق به این شماره دانشجویی نیست. |
| `10` | `ALREADY_CANCELLED` | `409` | رزرو قبلاً لغو شده است. |
| `11` | `VALIDATION_ERROR` | `400` | ساختار JSON یا پارامترهای درخواست با قرارداد سرویس منطبق نیست. |
| `12` | `WSDL_NOT_FOUND` | `404` | فایل `service.wsdl` در مسیر استقرار پیدا نشد. |

### ۲.۲. طراحی پیام‌ها با UML و قیود (`Message Design` — الگوی شکل `19.10` سامرویل)

```mermaid
classDiagram
    class ReserveBookIn {
        +studentId: string
        +isbn: string
        +days: integer
    }
    class ReserveBookOut {
        +reservationId: string
        +studentId: string
        +isbn: string
        +title: string
        +reservedAt: datetime
        +dueDate: date
        +status: string
    }
    class ReserveBookFault {
        +errCode: integer
        +code: string
        +message: string
        +details: string?
    }

    note for ReserveBookIn "size(studentId) = 9 digits\nsize(isbn) = 10 or 13 digits\n1 <= days <= 14"
    note for ReserveBookOut "status = 'ACTIVE'\ndueDate > today"
    note for ReserveBookFault "INVALID_ISBN -> errCode = 2\nBOOK_NOT_FOUND -> errCode = 3\nINVALID_STUDENT_ID -> errCode = 4\nINVALID_DAYS -> errCode = 5\nNO_COPIES_AVAILABLE -> errCode = 6\nDUPLICATE_ACTIVE -> errCode = 7"

    ReserveBookIn --> ReserveBookOut : success (201)
    ReserveBookIn --> ReserveBookFault : error (400 / 404 / 409)
```

#### مدل داده و سناریوی تعامل (Sequence)

```mermaid
erDiagram
    BOOKS {
        TEXT isbn PK
        TEXT title
        TEXT author
        TEXT category
        INTEGER published_year
        INTEGER total_copies
        INTEGER available_copies
    }
    RESERVATIONS {
        TEXT reservation_id PK
        TEXT student_id
        TEXT isbn FK
        TEXT reserved_at
        TEXT due_date
        TEXT status
        TEXT cancelled_at
    }
    BOOKS ||--o{ RESERVATIONS : "has"
```

```mermaid
sequenceDiagram
    participant C as Client App
    participant S as Library Service
    participant DB as SQLite DB
    C->>S: GET /api/v1/books/9780137035151/availability
    S->>DB: SELECT book by ISBN
    DB-->>S: availableCopies = 3
    S-->>C: 200 OK (isAvailable: true)
    C->>S: POST /api/v1/reservations {studentId, isbn, days: 7}
    S->>DB: INSERT reservation + decrement available_copies
    DB-->>S: committed
    S-->>C: 201 Created (reservationId, dueDate, status: ACTIVE)
    C->>S: DELETE /api/v1/reservations/{id}?studentId=...
    S->>DB: UPDATE status=CANCELLED + increment available_copies
    DB-->>S: committed
    S-->>C: 200 OK (status: CANCELLED)
```

### ۲.۳. توصیف رسمی قرارداد (`WSDL` + `OpenAPI`)
- **[service.wsdl](./service.wsdl)** (قابل دریافت در مسیر `GET /wsdl`): مطابق ساختار ۳ بخشی اسلایدهای ۱۵–۱۹ سامرویل:
  - **What (`<types>` + `<interface>`):** انواع XML Schema با قیود `pattern`/`minInclusive`/`maxInclusive`، ۵ عملیات `in-out` و `LibraryFault`.
  - **How (`<binding>`):** نگاشت به پروتکل HTTP/JSON (`whttp:method`, `whttp:location`).
  - **Where (`<service>`):** آدرس فیزیکی سرویس (`http://127.0.0.1:8000`).
- **[openapi.json](./openapi.json)** (و رابط تعاملی `GET /docs` و `GET /redoc`): قرارداد استاندارد RESTful (موضوع اسلاید ۹ سامرویل).

---

## ۳. پیاده‌سازی، تست و انتشار (`Sommerville 19.2.3`)

### ۳.۱. توصیف سرویس برای انتشار (`Service Description` — ۴ بند اسلاید ۳۹ سامرویل)

*(نسخه ساختاریافته‌ی ماشین‌خوان این ۴ بند در مسیر `GET /service-info` نیز برگردانده می‌شود.)*

1. **اطلاعات کسب‌وکار و تماس ارائه‌دهنده (برای اعتمادسازی / Trust):**
   - ارائه‌دهنده: درس مهندسی نرم‌افزار پیشرفته، دانشگاه آزاد اسلامی (کلاس چهارشنبه)
   - طراح و توسعه‌دهنده: محمدمهدی قاسمی (`405119251`)
   - مخزن رسمی: `https://github.com/mahdigsm/advanced-software-eng/tree/exercise-4`
2. **توصیف غیررسمی قابلیت‌های سرویس (زبان طبیعی):**
   - این سرویس امکان جستجو و مشاهده کتاب‌های کتابخانه دانشگاه، بررسی تعداد نسخه‌های آزاد، رزرو موقت ۱ تا ۱۴ روزه و لغو رزرو را برای سیستم‌های پرتال دانشجویی و کلاینت‌های نرم‌افزاری فراهم می‌کند.
3. **توصیف دقیق انواع واسط و معنای آن‌ها:**
   - تمام نوع‌های داده، قیود، کدهای خطا و مثال‌ها در فایل‌های [service.wsdl](./service.wsdl)، [openapi.json](./openapi.json) و جدول بخش ۲ همین سند مشخص شده‌اند. *(یادآوری سامرویل، صفحه ۵۲۵: توصیف زبان طبیعی ممکن است مبهم باشد؛ برای معناشناسی دقیق ماشین‌خوان در سیستم‌های بزرگ از آنتولوژی‌هایی مثل `OWL-S` استفاده می‌شود.)*
4. **اطلاعات اشتراک و به‌روزرسانی (`Subscription Information`):**
   - نسخه‌بندی بر اساس `Semantic Versioning` (`v1.0.0`) انجام می‌شود و تغییرات ناسازگار (breaking changes) در مسیر جدید `/api/v2` منتشر می‌شوند.
   - اطلاع‌رسانی تغییرات و نسخه‌های جدید از طریق تاریخچه برنچ‌های گیت‌هاب انجام می‌شود و برای حذف هر عملیات حداقل ۳۰ روز قبل اعلان داده می‌شود.

### ۳.۲. استراتژی تست Black-box و محدودیت‌های آن (اسلایدهای ۵۱–۵۲)
- فایل [test_client.py](./test_client.py) بر اساس **دسته‌بندی ورودی‌ها (`Input Partitioning`)** تمام سرویس را به‌صورت **جعبه سیاه (Black-box)** از طریق HTTP تست می‌کند:
  - بررسی مسیرهای کشف سرویس (`/health`, `/service-info`, و صحت ساختار XML فایل `/wsdl`)
  - سناریوهای موفق (جستجو، مشاهده، موجودی، رزرو، کاهش موجودی، لغو، بازیابی موجودی)
  - سناریوهای خطا با بررسی دقیق `HTTP status` و `errCode` (از `errCode = 1` تا `errCode = 10`)
- **چالش‌های تست سرویس (مطابق اسلاید ۵۲ سامرویل):** تغییر ناگهانی سرویس توسط ارائه‌دهنده بیرونی، اتصال پویا (`dynamic binding`)، غیرقابل پیش‌بینی بودن رفتار غیرعملکردی تحت بار، هزینه فراخوانی سرویس‌های پولی، و دشواری شبیه‌سازی عملیات‌های جبرانی (`compensating actions`) در سیستم‌های چندسرویسی.

---

## ۴. راهنمای نصب، اجرا و تست

### نصب پیش‌نیازها
```powershell
pip install -r requirements.txt
```

### روش ۱: اجرای خودکار دمو و تست‌ها (پیشنهادی)
```powershell
pwsh -File run_demo.ps1
```
این اسکریپت با یک دیتابیس موقت سرور را روی پورت `8000` بالا می‌آورد، همه تست‌های Black-box را اجرا می‌کند و در پایان سرور و دیتابیس موقت را تمیز می‌بندد.

### روش ۲: اجرای دستی سرور و مشاهده مستندات تعاملی
```powershell
python -m uvicorn library_service:app --reload
```
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- قرارداد WSDL: `http://127.0.0.1:8000/wsdl`
- شناسنامه سرویس: `http://127.0.0.1:8000/service-info`
- سلامت سرویس: `http://127.0.0.1:8000/health`

اجرای کلاینت تست در ترمینال دوم:
```powershell
python test_client.py
```

### مثال‌های آماده `curl`
```powershell
# جستجو
curl "http://127.0.0.1:8000/api/v1/books?query=Sommerville"

# ثبت رزرو
curl -X POST "http://127.0.0.1:8000/api/v1/reservations" `
  -H "Content-Type: application/json" `
  -d '{"studentId":"405119251","isbn":"9780137035151","days":7}'

# لغو رزرو (reservationId را با خروجی بالا جایگزین کنید)
curl -X DELETE "http://127.0.0.1:8000/api/v1/reservations/RES-XXXXXXXX?studentId=405119251"
```
