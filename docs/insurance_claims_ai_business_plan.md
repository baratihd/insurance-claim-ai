# بیزینس‌پلن جامع سامانه هوشمند تریاژ خسارت و غربال تقلب بیمه

> **الحاقیه اجرایی:** این مخزن سرویس خسارت را پیاده‌سازی نمی‌کند. سرویس tenant مالک
> پرونده، بیمه‌نامه، پرداخت و تصمیم نهایی است. این پروژه فقط context و اسناد موردنیاز را
> دریافت کرده و نوع سند، جزئیات سند و کامل‌بودن مدارک درمانی را تحلیل می‌کند. قرارداد اجرایی
> به‌روزشده در [`foundation_and_claim_intake.md`](foundation_and_claim_intake.md) در تعارض‌ها بر نسخه قدیمی claim-centric اولویت دارد.

> نسخه: 1.0  
> بازار اولیه: ایران  
> بنیان‌گذار هدف: توسعه‌دهنده Python با تیم کوچک  
> نقطه ورود پیشنهادی: خسارت درمان تکمیلی — کنترل کامل‌بودن مدارک، استخراج داده و اولویت‌بندی کارشناسی  
> اصل بنیادین: سامانه «تصمیم‌یار» است، نه تصمیم‌گیر نهایی؛ هیچ خسارتی صرفاً توسط AI رد نمی‌شود.

---

## 1. خلاصه مدیریتی

### مسئله

شرکت‌های بیمه در رشته‌های پرتراکنش، به‌ویژه درمان، با چهار هزینه اصلی مواجه‌اند:

1. ورود و بازبینی دستی تعداد زیادی سند، فاکتور، نسخه، رسید و فرم خسارت؛
2. رفت‌وبرگشت مکرر پرونده به‌دلیل نقص مدارک یا ناخوانایی؛
3. توزیع غیربهینه پرونده‌ها بین کارشناسان و تشکیل صف؛
4. دشواری کشف الگوهای تکراری، مغایرت‌ها و پرونده‌های مشکوک در مقیاس بالا.

در هشت‌ماهه ۱۴۰۳، بیش از ۵۶.۸ میلیون مورد خسارت پرداخت شده و درمان ۹۲.۹٪ از تعداد موارد خسارت بازار را تشکیل داده است. آمار اولیه کل سال ۱۴۰۳ نیز حدود ۴۴۰ همت حق‌بیمه تولیدی و ۲۵۸ همت خسارت پرداختی را گزارش می‌کند. این ارقام نشان می‌دهد حتی کاهش بسیار کوچک در هزینه پردازش یا نشتی خسارت، ارزش اقتصادی قابل‌توجهی دارد.

### راه‌حل

یک پلتفرم B2B/B2B2E برای دریافت اسناد خسارت و انجام مراحل زیر:

- پاک‌سازی و کنترل کیفیت تصویر؛
- طبقه‌بندی نوع سند؛
- استخراج فیلدهای کلیدی؛
- تشخیص مدارک مفقود؛
- کنترل قواعد بیمه‌نامه و چک‌لیست‌های عملیاتی؛
- کشف موارد تکراری یا مشابه؛
- تولید امتیاز ریسک قابل‌توضیح؛
- خلاصه‌سازی پرونده برای کارشناس؛
- اولویت‌بندی و مسیردهی پرونده‌ها؛
- ثبت کامل ردپای تصمیم و بازخورد کارشناس.

### توصیه راهبردی

محصول اولیه را با عنوان «سامانه کشف تقلب» نفروشید. پیام فروش اولیه:

> «کاهش زمان رسیدگی، کاهش رفت‌وبرگشت نقص مدارک و افزایش ظرفیت کارشناسان خسارت.»

کشف تقلب باید در فاز دوم و به‌صورت **غربال پرونده‌های نیازمند بررسی بیشتر** اضافه شود. این موضع، ریسک حقوقی، مقاومت سازمانی و نیاز به داده برچسب‌خورده را کاهش می‌دهد.

### حکم سرمایه‌گذاری

- **جذابیت بازار:** بالا
- **سرعت رسیدن به MVP:** متوسط
- **پیچیدگی فروش سازمانی:** بالا
- **نیاز به سخت‌افزار:** پایین تا متوسط
- **نیاز به نیروی انسانی:** متوسط
- **دفاع‌پذیری محصول:** بالا پس از ایجاد داده، قواعد و یکپارچگی
- **پیشنهاد نهایی:** Go مشروط، فقط با دسترسی به شریک پایلوت و داده واقعی

---

## 2. تز اصلی کسب‌وکار

این شرکت نباید صرفاً یک «OCR فارسی» باشد. OCR به‌تنهایی کالایی و قابل جایگزینی است. دارایی واقعی کسب‌وکار باید ترکیبی از موارد زیر باشد:

1. **Insurance Workflow Engine**  
   موتور گردش کار متناسب با رشته، شرکت بیمه و نوع قرارداد.

2. **Rules + ML Decision Support**  
   ترکیب قواعد شفاف با مدل‌های آماری، نه اتکای کامل به LLM.

3. **Claim Knowledge Graph**  
   ارتباط بیمه‌شده، ارائه‌دهنده خدمت، شماره حساب، پزشک، مرکز درمانی، فاکتور، تاریخ و مبلغ.

4. **Feedback Data Flywheel**  
   یادگیری از اصلاحات و تصمیم‌های کارشناسان.

5. **Auditability**  
   ثبت نسخه مدل، ورودی، خروجی، قواعد فعال، علت پرچم‌گذاری و تصمیم انسانی.

6. **Local Deployment and Data Residency**  
   قابلیت استقرار On-Premise یا Private Cloud در ایران.

7. **Integration Moat**  
   اتصال به سامانه خسارت، بایگانی، CRM، مالی و در صورت مجازبودن سرویس‌های بیرونی.

---

## 3. تحلیل بازار ایران

### 3.1 اندازه و شدت مسئله

بر مبنای گزارش‌های منتشرشده از آمار بیمه مرکزی:

- حق‌بیمه تولیدی سال ۱۴۰۳ حدود ۴۴۰ همت بوده است.
- خسارت پرداختی سال ۱۴۰۳ حدود ۲۵۸ همت بوده است.
- در هشت‌ماهه ۱۴۰۳ بیش از ۵۶.۸ میلیون مورد خسارت پرداخت شده است.
- درمان حدود ۹۲.۹٪ تعداد موارد خسارت در آن دوره را تشکیل داده است.
- درمان، شخص ثالث و بدنه از مهم‌ترین رشته‌ها از نظر مبلغ یا تعداد خسارت هستند.
- نسبت خسارت بدنه اتومبیل در هشت‌ماهه ۱۴۰۳ حدود ۸۳.۵٪ گزارش شده است.

### 3.2 نتیجه بازار

دو بازار اولیه جذاب وجود دارد:

#### بازار A — درمان تکمیلی

مزایا:

- حجم بسیار بالا؛
- اسناد عمدتاً متنی و جدولی؛
- امکان شروع با نقص مدارک و استخراج داده؛
- امکان اثبات صرفه‌جویی عملیاتی؛
- نیاز کمتر به بینایی ماشین پیچیده.

معایب:

- تنوع قالب‌ها؛
- حساسیت شدید داده سلامت؛
- تعرفه، کد خدمت و قراردادهای متنوع؛
- عدم یکنواختی ثبت تعداد پرونده/حواله در آمار.

#### بازار B — بدنه خودرو

مزایا:

- ارزش متوسط هر پرونده بالاتر؛
- جذابیت بصری دمو؛
- کاربردهای قوی تشخیص آسیب و مشابهت تصویر؛
- نسبت خسارت بالا و انگیزه کنترل نشتی.

معایب:

- نیاز به دیتاست تصویری اختصاصی؛
- تغییرات نور، زاویه، مدل خودرو و کیفیت عکس؛
- امکان خطای بالا در تخمین شدت و هزینه؛
- وابستگی به شبکه ارزیاب و تعمیرگاه.

### 3.3 اولویت پیشنهادی

| رتبه | رشته | نقطه ورود | دلیل |
|---:|---|---|---|
| 1 | درمان تکمیلی | نقص مدارک + استخراج + تریاژ | سریع‌ترین ROI و کم‌ریسک‌ترین MVP |
| 2 | بدنه خودرو | تشخیص تکرار تصویر + کنترل مدارک | ارزش پرونده بالاتر و فروش جذاب |
| 3 | شخص ثالث مالی | کنترل اسناد و ارتباط پرونده‌ها | بازار بزرگ ولی فرایند و مسئولیت پیچیده‌تر |
| 4 | مسئولیت | خلاصه‌سازی و کنترل چک‌لیست | حجم کمتر و تنوع بالا |
| 5 | آتش‌سوزی/مهندسی | دستیار پرونده پیچیده | ACV بالا ولی دیتای کم و فروش کند |

---

## 4. مشتری هدف و بخش‌بندی

### 4.1 مشتری ایده‌آل اولیه

یک شرکت بیمه یا TPA با ویژگی‌های زیر:

- حداقل صدها هزار سند خسارت ماهانه؛
- تیم خسارت متمرکز؛
- درد آشکار در زمان رسیدگی یا نقص مدارک؛
- دسترسی به ۶ تا ۱۲ ماه داده تاریخی؛
- یک مدیر حامی در عملیات/خسارت/فناوری؛
- امکان اجرای پایلوت در یک شعبه، قرارداد گروهی یا نوع خدمت؛
- آمادگی برای استقرار خصوصی.

### 4.2 خریداران و ذی‌نفعان

| نقش | منفعت | نگرانی |
|---|---|---|
| معاون خسارت | کاهش زمان و backlog | خطای مدل و اعتراض |
| مدیر درمان | افزایش throughput | تفاوت قراردادها و تعرفه‌ها |
| مدیر مبارزه با تقلب | کشف شبکه و تکرار | false positive |
| مدیر فناوری | یکپارچگی و امنیت | نگهداری و Vendor lock-in |
| مدیر مالی | کاهش هزینه و نشتی | اثبات ROI |
| حقوقی/انطباق | ثبت شواهد و کنترل دسترسی | مسئولیت تصمیم |
| کارشناس خسارت | خلاصه و کاهش کار تکراری | ترس از حذف شغل |
| شبکه فروش/مشتری | پاسخ سریع‌تر | رد اشتباه یا تجربه نامناسب |

### 4.3 Beachhead Market

پیشنهاد:

> شرکت بیمه متوسط یا TPA، یک قرارداد درمان گروهی پرتراکنش، با اسناد سرپایی و پاراکلینیک.

از بستری‌های پیچیده، خسارت‌های با مبلغ بسیار بالا و تصمیم رد/قبول خودکار در MVP اجتناب شود.

---

## 5. ارزش پیشنهادی

### برای شرکت بیمه

- کاهش متوسط زمان لمس انسانی هر پرونده؛
- کاهش پرونده‌های برگشتی به‌علت نقص مدارک؛
- استانداردسازی بررسی بین شعب و کارشناسان؛
- اولویت‌بندی پرونده‌های ساده و پیچیده؛
- افزایش ظرفیت بدون رشد خطی نیروی انسانی؛
- کاهش duplicate payment و اشتباهات ورود داده؛
- گزارش‌پذیری و ردپای کامل؛
- شناسایی الگوهای غیرعادی.

### برای کارشناس

- خلاصه پرونده در یک صفحه؛
- نمایش فیلدها با لینک به محل متن روی تصویر؛
- چک‌لیست خودکار؛
- نمایش علت پرچم‌گذاری؛
- امکان اصلاح سریع خروجی؛
- عدم حذف اختیار تصمیم.

### برای بیمه‌شده

- اعلام سریع و دقیق مدارک ناقص؛
- کاهش رفت‌وبرگشت؛
- زمان پاسخ کوتاه‌تر؛
- شفافیت وضعیت پرونده.

---

## 6. تعریف دقیق محصول

### 6.1 ماژول‌های اصلی

1. **Document Intake**
   - API، پنل آپلود، SFTP یا اتصال به DMS؛
   - دریافت PDF، JPG، PNG و TIFF؛
   - checksum و جلوگیری از بارگذاری تکراری.

2. **Image Quality Gateway**
   - تشخیص تاری، چرخش، نور نامناسب، برش و رزولوشن؛
   - deskew، denoise و contrast enhancement؛
   - درخواست تصویر جایگزین در صورت کیفیت ناکافی.

3. **Document Classifier**
   - نسخه، فاکتور، رسید، گزارش پزشک، آزمایش، تصویر‌برداری، فرم خسارت و غیره.

4. **OCR & Layout Extraction**
   - متن، جدول، key-value و bounding box؛
   - پشتیبانی فارسی، انگلیسی و اعداد فارسی/لاتین.

5. **Field Extraction**
   - نام، کد ملی، تاریخ، شماره فاکتور، مبلغ، مرکز، پزشک، کد خدمت، شماره حساب و غیره.

6. **Completeness Engine**
   - بررسی حضور مدارک بر اساس نوع خسارت، قرارداد و خدمت؛
   - تولید فهرست دقیق نواقص.

7. **Rules Engine**
   - قواعد نسخه‌دار و قابل تنظیم؛
   - اعتبار تاریخ، سقف، فرانشیز، قرارداد، تکرار و مغایرت.

8. **Duplicate & Similarity Detection**
   - hash، perceptual hash، OCR fingerprint، entity match و similarity search.

9. **Risk Scoring**
   - امتیاز اولویت بررسی؛
   - خروجی احتمال/سطح ریسک همراه با دلایل؛
   - عدم استفاده مستقیم برای رد خسارت.

10. **Claim Summary**
    - خلاصه ساختاریافته و محافظت‌شده؛
    - ترجیحاً template-based و در مراحل بعد LLM محلی.

11. **Human Review Workbench**
    - صف کارشناسی، فیلتر، مشاهده سند، اصلاح فیلد، تصمیم و ثبت دلیل.

12. **Analytics**
    - زمان پردازش، نرخ نقص، نرخ اصلاح OCR، نرخ پرچم، precision، صرفه‌جویی و drift.

13. **Admin & Governance**
    - RBAC، tenant، retention، نسخه مدل، audit log و feature flags.

---

## 7. محدوده MVP

### 7.1 In Scope

- درمان تکمیلی؛
- ۳ تا ۵ نوع سند پرتکرار؛
- ۱۰ تا ۲۰ فیلد کلیدی؛
- کنترل کیفیت تصویر؛
- OCR و extraction؛
- طبقه‌بندی سند؛
- تشخیص نقص مدارک؛
- duplicate detection پایه؛
- خلاصه ساختاریافته؛
- پنل کارشناس؛
- API؛
- داشبورد عملیاتی؛
- audit log؛
- استقرار خصوصی.

### 7.2 Out of Scope

- رد یا تأیید خودکار خسارت؛
- کشف شبکه پیچیده تقلب؛
- تخمین خودکار مبلغ قابل پرداخت؛
- تشخیص پزشکی؛
- پردازش تمام رشته‌های بیمه؛
- اپلیکیشن عمومی بیمه‌شده؛
- مدل CV تخمین هزینه تعمیر خودرو؛
- استفاده از API مدل خارجی برای داده شخصی واقعی.

### 7.3 KPIهای MVP

| شاخص | حداقل قابل قبول | هدف خوب |
|---|---:|---:|
| دقت طبقه‌بندی سند | 90% | 95%+ |
| F1 استخراج فیلدهای Tier-1 | 85% | 92%+ |
| Recall تشخیص نقص مدارک | 90% | 95%+ |
| کاهش زمان لمس انسانی | 20% | 35%+ |
| کاهش رفت‌وبرگشت نقص مدارک | 15% | 30%+ |
| Precision پرچم duplicate | 80% | 90%+ |
| نرخ override کارشناس | <30% | <15% |
| دسترس‌پذیری پایلوت | 99% | 99.5% |
| پرونده فاقد audit trail | 0 | 0 |

---

## 8. طراحی هوش مصنوعی

### 8.1 اصل طراحی

ترتیب اولویت:

1. قواعد قطعی؛
2. مدل‌های کوچک و قابل سنجش؛
3. retrieval و similarity؛
4. LLM برای خلاصه‌سازی/توضیح؛
5. مدل چندوجهی فقط جایی که سود روشن دارد.

### 8.2 OCR

Baseline پیشنهادی:

- PaddleOCR یا docTR برای آزمایش؛
- OpenCV برای preprocessing؛
- مدل یا fine-tune اختصاصی برای اسناد پرتکرار؛
- ذخیره confidence در سطح token و field؛
- human correction برای ساخت دیتاست.

هر فیلد باید شامل موارد زیر باشد:

```json
{
  "name": "invoice_total",
  "value": 12500000,
  "normalized_value": 12500000,
  "confidence": 0.91,
  "source_page": 1,
  "bbox": [120, 420, 620, 510],
  "extractor_version": "field-extractor-0.3.0"
}
```

### 8.3 Document Classification

Baseline:

- OCR text + layout features؛
- مدل خطی/LightGBM روی TF-IDF و metadata برای شروع؛
- سپس LayoutLM/Donut یا مدل چندوجهی محلی در صورت نیاز.

### 8.4 Duplicate Detection

سطوح:

1. exact binary hash؛
2. perceptual image hash؛
3. normalized OCR text hash؛
4. key-field tuple match؛
5. embedding similarity؛
6. graph-based suspicious reuse.

### 8.5 Risk Scoring

مدل پیشنهادی MVP:

- LightGBM یا CatBoost؛
- featureهای قابل توضیح؛
- calibration؛
- خروجی سه‌سطحی: عادی، نیازمند کنترل، اولویت بالا؛
- SHAP یا reason codes؛
- threshold جداگانه برای هر مشتری.

نمونه feature:

- تعداد دفعات استفاده از شماره فاکتور؛
- مشابهت سند با پرونده‌های قبلی؛
- فاصله تاریخ خدمت تا ثبت؛
- انحراف مبلغ از همتایان همان خدمت؛
- تعداد اصلاحات دستی؛
- تکرار شماره حساب بین هویت‌های مختلف؛
- الگوی غیرعادی مرکز خدمت؛
- confidence پایین OCR در فیلد حساس؛
- مغایرت بین جمع اقلام و مبلغ نهایی.

### 8.6 LLM

کاربردهای مجاز در نسخه اول:

- خلاصه‌سازی ساختاریافته؛
- تولید توضیح از reason codeهای از پیش محاسبه‌شده؛
- تبدیل دستورالعمل داخلی به پیش‌نویس rule؛
- جست‌وجوی معنایی در SOPها.

کاربردهای ممنوع:

- تصمیم نهایی پوشش؛
- محاسبه مستقل خسارت بدون rule engine؛
- استنتاج پزشکی؛
- تولید علت رد بدون منبع؛
- ارسال داده حساس به سرویس عمومی خارجی.

---

## 9. داده و استراتژی یادگیری

### 9.1 حداقل داده پایلوت

- ۱۰ تا ۳۰ هزار پرونده تاریخی؛
- حداقل ۵۰ تا ۱۰۰ هزار صفحه سند؛
- تصمیم نهایی و علت؛
- وضعیت نقص مدارک؛
- اصلاحات کارشناسی در صورت وجود؛
- شناسه قرارداد، خدمت و ارائه‌دهنده؛
- نمونه‌ای از پرونده‌های تکراری/مشکوک.

### 9.2 سطوح برچسب

- Tier A: نوع سند؛
- Tier B: bounding box و فیلد؛
- Tier C: کامل/ناقص + علت؛
- Tier D: duplicate/non-duplicate؛
- Tier E: نیازمند بررسی تخصصی؛
- Tier F: تقلب تأییدشده، فقط با تعریف حقوقی/سازمانی روشن.

### 9.3 نشت داده

تقسیم train/test باید بر اساس زمان و entity باشد، نه تصادفی ساده. اسناد یک بیمه‌شده، مرکز یا الگوی مشابه نباید هم‌زمان در train و test قرار گیرند.

### 9.4 Active Learning

- نمونه‌های confidence پایین؛
- disagreement قواعد و مدل؛
- override کارشناس؛
- نمونه‌های جدید از مراکز پرتراکنش؛
- drift در قالب سند.

---

## 10. معماری فنی پیشنهادی

### 10.1 Stack

- Python 3.12
- FastAPI
- Pydantic v2
- PostgreSQL
- pgvector
- MinIO
- Redis
- Celery یا Dramatiq
- OpenCV
- PaddleOCR/docTR
- scikit-learn
- LightGBM/CatBoost
- PyTorch
- MLflow
- DVC یا lakeFS
- Prometheus + Grafana
- OpenTelemetry
- React/Next.js برای پنل
- Docker Compose برای MVP
- Kubernetes فقط پس از نیاز واقعی

### 10.2 معماری منطقی

```text
[Client Systems]
      |
[API Gateway / Auth]
      |
[Claim Intake Service] ---> [PostgreSQL]
      |                     [MinIO]
      v
[Async Job Queue]
      |
      +--> Image Quality
      +--> OCR/Layout
      +--> Document Classifier
      +--> Field Extractor
      +--> Completeness Rules
      +--> Duplicate Search
      +--> Risk Scoring
      +--> Summary
      |
[Review Workbench]
      |
[Human Decisions + Corrections]
      |
[Feedback Store / Model Training]
```

### 10.3 الگوی استقرار

#### گزینه 1 — On-Premise

مناسب مشتریان بزرگ و حساس.  
مزیت: کنترل داده.  
عیب: چرخه انتشار و پشتیبانی دشوار.

#### گزینه 2 — Private Cloud Dedicated

پیشنهاد تجاری بهتر برای مشتری متوسط.  
مزیت: مدیریت‌پذیری و جداسازی.  
عیب: نیاز به اعتماد و قرارداد داده.

#### گزینه 3 — Hybrid

اسناد و PII داخل مشتری؛ مدل/کنترل‌پلین در محیط جدا.  
پیچیده‌تر ولی مناسب مقیاس بعدی.

### 10.4 Sizing اولیه

برای MVP متن‌محور:

- API/worker CPU-based؛
- 16 تا 32 vCPU؛
- 64 تا 128GB RAM؛
- object storage متناسب با retention؛
- یک GPU کوچک 16 تا 24GB برای fine-tune/serving مدل‌های خاص، اختیاری؛
- batch processing خارج ساعات اوج.

---

## 11. امنیت، حریم خصوصی و حاکمیت

### 11.1 کنترل‌های الزامی

- رمزنگاری در انتقال؛
- رمزنگاری storage؛
- RBAC و اصل حداقل دسترسی؛
- tenant isolation؛
- audit log تغییرناپذیر؛
- masking در محیط غیرتولید؛
- ممنوعیت داده واقعی در لپ‌تاپ توسعه‌دهنده؛
- مدیریت کلید و secret؛
- retention و deletion policy؛
- backup رمزنگاری‌شده؛
- تست بازیابی؛
- کنترل export و download؛
- ثبت consent/authority در صورت نیاز؛
- قرارداد پردازش داده؛
- incident response.

### 11.2 Human-in-the-Loop

سامانه باید صریحاً نشان دهد:

- پیشنهاد AI چیست؛
- اعتماد مدل چقدر است؛
- کدام شواهد مؤثر بوده‌اند؛
- کدام rule فعال شده؛
- تصمیم نهایی با چه کسی بوده است.

### 11.3 Fairness

- عدم استفاده از ویژگی‌های حساس مگر ضرورت قانونی؛
- تحلیل نرخ پرچم و خطا بین گروه‌ها؛
- نمونه‌برداری تصادفی از low-riskها؛
- کنترل threshold بر اساس هزینه خطا؛
- امکان اعتراض و بازبینی.

### 11.4 نکته حقوقی

پیش از تولید، الزامات دقیق بیمه مرکزی، قراردادهای مشتری، قوانین داده و مقررات سلامت باید توسط مشاور حقوقی داخلی بررسی شود. این سند مشاوره حقوقی نیست.

---

## 12. مدل کسب‌وکار

### 12.1 مدل پیشنهادی قیمت‌گذاری

ترکیبی:

1. **هزینه راه‌اندازی و یکپارچه‌سازی**
2. **اشتراک سالانه پلتفرم**
3. **هزینه مصرف به‌ازای پرونده یا صفحه**
4. **ماژول‌های افزوده**
5. **پشتیبانی و SLA**
6. **Success Fee محدود و قابل حسابرسی**

### 12.2 چرا صرفاً Success Fee نه؟

- اختلاف بر سر تعریف تقلب یا صرفه‌جویی؛
- طولانی‌شدن وصول؛
- وابستگی به فرایند مشتری؛
- نوسان درآمد؛
- ریسک اخلاقی.

Success Fee فقط برای duplicate payment یا صرفه‌جویی کاملاً قابل اندازه‌گیری مناسب است.

### 12.3 بسته‌ها

#### Pilot

- یک جریان خسارت؛
- ۸ تا ۱۲ هفته؛
- سقف حجم؛
- داشبورد و گزارش ROI؛
- مبلغ ثابت.

#### Core

- intake، OCR، extraction، completeness، workbench؛
- اشتراک + مصرف.

#### Risk

- duplicate، anomaly و graph؛
- قیمت جداگانه.

#### Enterprise

- on-prem، SSO، HA، SLA، integration و مدل اختصاصی.

---

## 13. اقتصاد واحد

### 13.1 فرمول ارزش

```text
Annual Operational Saving =
Annual Claims
× Baseline Human Minutes per Claim
× Reduction Rate
÷ 60
× Fully Loaded Hourly Cost
```

```text
Leakage Saving =
Annual Paid Claim Value
× Addressable Leakage Rate
× Detection Precision
× Recovery/Prevention Rate
```

### 13.2 سناریوی نمونه

فرضیات صرفاً برای مدل‌سازی:

- 3,000,000 پرونده در سال؛
- 4 دقیقه لمس انسانی؛
- کاهش 25٪؛
- هزینه کامل هر ساعت کارشناس = C؛
- ارزش صرفه‌جویی عملیاتی = 250,000 × C.

اگر هزینه کامل هر ساعت کارشناس 4,000,000 ریال باشد:

- صرفه‌جویی سالانه: حدود 1,000 میلیارد ریال.

این عدد باید با داده واقعی مشتری اعتبارسنجی شود و نباید به‌عنوان رقم قطعی بازار استفاده شود.

### 13.3 معیار قیمت

هدف قیمت‌گذاری:

- هزینه سالانه محصول حدود 15٪ تا 30٪ ارزش قابل اثبات؛
- Payback مشتری کمتر از ۱۲ ماه؛
- Gross Margin نرم‌افزار پس از تثبیت بیش از 65٪؛
- هزینه inference کمتر از 10٪ درآمد مصرفی.

---

## 14. برنامه مالی سه‌ساله — مدل قابل تنظیم

> به‌علت تورم و نوسان ارز، مدل به «واحد قراردادی» نوشته شده است. در قرارداد واقعی، تعدیل دوره‌ای قیمت ضروری است.

### فرض پایه

- قرارداد پایلوت: 1 واحد
- تبدیل پایلوت به سالانه: 4 تا 8 واحد
- مشتری متوسط سالانه: 6 واحد
- مشتری بزرگ: 12 تا 20 واحد
- حاشیه ناخالص سال اول: 45٪
- حاشیه ناخالص سال سوم: 70٪

| سال | پایلوت | مشتری فعال پایان سال | درآمد | هزینه مستقیم | OPEX | EBITDA |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 3 | 1–2 | 8–14 واحد | 4–7 | 12–18 | منفی |
| 2 | 5 | 4–6 | 30–50 واحد | 12–20 | 22–32 | نزدیک سربه‌سر |
| 3 | 6 | 8–12 | 70–120 واحد | 21–36 | 35–50 | مثبت |

### Runway پیشنهادی

برای تیم مؤسس و MVP:

- ۱۲ تا ۱۸ ماه runway؛
- تیم 4 تا 6 نفر؛
- بودجه محافظه‌کارانه شامل امنیت، استقرار و فروش سازمانی؛
- دریافت پیش‌پرداخت پایلوت برای کاهش burn.

---

## 15. GTM و فروش

### 15.1 Motion فروش

Enterprise founder-led sales.

مراحل:

1. مصاحبه اکتشافی؛
2. NDA؛
3. workshop فرایند؛
4. نمونه داده محدود؛
5. baseline؛
6. پایلوت پولی؛
7. گزارش ROI؛
8. قرارداد سالانه؛
9. توسعه به رشته/شعبه دیگر.

### 15.2 پیام فروش

پیام ضعیف:

> «ما با AI تقلب بیمه را کشف می‌کنیم.»

پیام قوی:

> «در ۸ هفته، زمان بررسی و نرخ پرونده ناقص را روی یک جریان واقعی اندازه‌گیری و کاهش می‌دهیم؛ بدون حذف تصمیم انسانی و با استقرار خصوصی.»

### 15.3 Land and Expand

- Land: یک قرارداد درمانی یا یک نوع سند؛
- Expand 1: تمام درمان؛
- Expand 2: duplicate/anomaly؛
- Expand 3: بدنه؛
- Expand 4: پورتال شبکه درمان/ارزیاب؛
- Expand 5: benchmarking ناشناس در صورت مجوز.

### 15.4 کانال‌ها

- فروش مستقیم؛
- شرکت‌های نرم‌افزاری بیمه؛
- TPAها؛
- مشاوران تحول دیجیتال؛
- شرکت‌های ارزیابی خسارت؛
- قرارداد مشترک با DMS/BPM.

---

## 16. طراحی پایلوت

### 16.1 دامنه

- یک مشتری؛
- یک جریان؛
- 8 تا 12 هفته؛
- داده تاریخی + shadow mode؛
- بدون تصمیم خودکار.

### 16.2 مراحل

#### هفته 1–2

- mapping فرایند؛
- تعریف KPI؛
- دریافت نمونه؛
- DPIA و کنترل امنیت؛
- تعیین gold set.

#### هفته 3–5

- intake و OCR؛
- classifier؛
- extractor؛
- annotation.

#### هفته 6–7

- completeness rules؛
- workbench؛
- duplicate baseline.

#### هفته 8–9

- اجرای تاریخی؛
- error analysis؛
- threshold tuning.

#### هفته 10–12

- shadow mode؛
- A/B یا matched cohort؛
- گزارش ROI؛
- برنامه production.

### 16.3 Design آزمایش

دو گروه هم‌سطح:

- کنترل: فرایند فعلی؛
- آزمایش: AI assist.

اندازه‌گیری:

- cycle time؛
- touch time؛
- return rate؛
- throughput؛
- error/override؛
- رضایت کارشناس؛
- درصد پرونده‌های auto-prepared؛
- precision/recall.

---

## 17. تیم

### فاز صفر تا پایلوت

| نقش | تعداد | توضیح |
|---|---:|---|
| Founder/Product/Backend | 1 | مالک محصول و معماری |
| ML/Document AI | 1 | OCR، extraction و evaluation |
| Full-stack | 1 | workbench و API integration |
| Insurance SME | 0.5–1 | قرارداد پاره‌وقت یا مشاور |
| DevOps/Security | 0.25–0.5 | پاره‌وقت |
| Annotation/QA | 1–2 | قراردادی و کنترل‌شده |

تیم ۳ نفره نیز ممکن است، ولی دسترسی جدی به SME و data annotator لازم است.

### فاز Scale

- Customer success؛
- integration engineer؛
- security/compliance؛
- data/ML platform؛
- enterprise sales.

---

## 18. ریسک‌ها و کنترل

| ریسک | احتمال | اثر | کنترل |
|---|---|---|---|
| عدم دسترسی به داده | بالا | بحرانی | LOI و data sample پیش از توسعه سنگین |
| فروش طولانی | بالا | بالا | پایلوت پولی کوچک و sponsor اجرایی |
| OCR ضعیف | متوسط | بالا | quality gate، confidence و human correction |
| برچسب تقلب نامعتبر | بالا | بالا | شروع با anomaly/duplicate نه fraud label |
| false positive | متوسط | بالا | threshold محافظه‌کارانه و توضیح |
| نگرانی حذف شغل | بالا | متوسط | طراحی دستیار و مشارکت کارشناسان |
| تغییر قالب سند | بالا | متوسط | monitoring و active learning |
| نشت داده | پایین/متوسط | بحرانی | private deployment و controls |
| وابستگی به LLM | متوسط | متوسط | rule-first و مدل‌های کوچک |
| عدم اثبات ROI | متوسط | بالا | baseline و experiment از روز اول |
| پروژه سفارشی بی‌پایان | بالا | بالا | configuration layer و scope contract |
| وصول مطالبات | بالا | بالا | پیش‌پرداخت، milestone و تعدیل |
| تحریم/تأمین GPU | متوسط | متوسط | مدل CPU-first و vendor-neutral |
| مسئولیت حقوقی تصمیم | متوسط | بحرانی | human final decision و audit trail |

---

## 19. تحلیل رقابتی

رقبا در پنج گروه‌اند:

1. نرم‌افزارهای core insurance؛
2. شرکت‌های BPM/DMS؛
3. OCR و Document AI عمومی؛
4. تیم‌های داخلی داده شرکت بیمه؛
5. مشاوران مبارزه با تقلب.

### تمایز لازم

- تمرکز بر workflow خسارت؛
- مدل داده بیمه‌ای؛
- قواعد نسخه‌دار؛
- explainability؛
- استقرار خصوصی؛
- سرعت configuration؛
- KPI و ROI داخلی؛
- feedback loop.

### چیزی که نباید مزیت رقابتی فرض شود

- استفاده از Python؛
- استفاده از LLM؛
- داشبورد زیبا؛
- OCR عمومی؛
- عبارت «هوش مصنوعی بومی».

---

## 20. Moat

### سال اول

- سرعت اجرا؛
- شریک پایلوت؛
- ontology و rule library؛
- dataset اختصاصی.

### سال دوم

- integration adapters؛
- benchmarkهای عملکرد؛
- مدل‌های تخصصی؛
- داده اصلاحات کارشناس.

### سال سوم

- claim graph؛
- cross-line intelligence؛
- switching cost؛
- شبکه شرکای نرم‌افزاری؛
- استاندارد de facto برای audit و triage.

---

## 21. Roadmap هجده‌ماهه

### ماه 0–2: Discovery

- 20 مصاحبه؛
- 3 LOI؛
- 1 design partner؛
- data sample؛
- تعریف دقیق KPI.

### ماه 2–5: MVP

- intake؛
- OCR؛
- classification؛
- extraction؛
- completeness؛
- workbench؛
- audit.

### ماه 5–7: Pilot

- historical test؛
- shadow mode؛
- ROI report؛
- production hardening.

### ماه 7–10: V1

- multi-tenant/dedicated؛
- rules UI؛
- SSO؛
- analytics؛
- duplicate advanced.

### ماه 10–14: Risk Module

- anomaly score؛
- entity resolution؛
- graph؛
- case management.

### ماه 14–18: Second Line

- بدنه خودرو یا شخص ثالث مالی؛
- image similarity؛
- mobile capture SDK؛
- partner APIs.

---

## 22. Go/No-Go Gates

### Gate 1 — Problem

Go فقط اگر:

- حداقل 10 مشتری درد را تأیید کنند؛
- 3 مشتری حاضر به داده نمونه باشند؛
- 1 مشتری پایلوت پولی یا LOI جدی بدهد.

### Gate 2 — Data

Go فقط اگر:

- حداقل 10 هزار پرونده قابل استفاده؛
- کیفیت اسناد قابل قبول؛
- outcome یا feedback قابل اتصال؛
- مجوز قراردادی پردازش.

### Gate 3 — MVP

Go فقط اگر:

- کاهش touch time حداقل 20٪؛
- recall نقص بالای 90٪؛
- رضایت کارشناس مثبت؛
- audit و امنیت تأییدشده.

### Gate 4 — Commercial

Go فقط اگر:

- payback مشتری زیر 12 ماه؛
- gross margin مسیر رسیدن به 65٪؛
- سفارشی‌سازی کمتر از 30٪ effort هر مشتری.

---

## 23. پیشنهاد نهایی محصول

### نام دسته محصول

**Claims Intelligence & Operations Platform**

### Wedge

**Document Intake and Completeness Copilot for Health Claims**

### وعده محصول

> «اسناد خسارت را در چند ثانیه آماده بررسی می‌کنیم، نواقص را پیش از ورود به صف مشخص می‌کنیم و پرونده‌های نیازمند توجه را با دلیل اولویت می‌دهیم.»

### North Star Metric

**درصد پرونده‌هایی که با لمس انسانی کمتر و بدون افزایش خطا به تصمیم نهایی می‌رسند.**

---

# بخش دوم — سند اجرایی برای Codex

## 24. دستور اصلی Codex

```text
You are a senior Python architect and product engineer building a production-grade,
privacy-first insurance claims triage platform.

Core constraints:
- Python 3.12
- FastAPI, Pydantic v2, SQLAlchemy 2, PostgreSQL, Redis, MinIO
- Async job processing
- Modular monolith first
- Strict typing and mypy
- Ruff, pytest, Alembic
- OpenTelemetry
- No automatic claim rejection
- Every AI output must include confidence, evidence and model version
- Every human decision and override must be auditable
- PII must never appear in logs
- External LLM APIs are disabled for real customer data
- The system must run through Docker Compose
- APIs must be OpenAPI documented
- Use ports-and-adapters boundaries around OCR, storage, queues and ML models
- Favor rules and deterministic logic before generative AI
```

---

## 25. ساختار Repository

```text
claims-intelligence/
├── README.md
├── pyproject.toml
├── docker-compose.yml
├── .env.sample
├── Makefile
├── alembic.ini
├── apps/
│   ├── api/
│   │   ├── main.py
│   │   ├── dependencies.py
│   │   └── routers/
│   └── worker/
│       └── main.py
├── src/
│   └── claims_ai/
│       ├── domain/
│       │   ├── claims/
│       │   ├── documents/
│       │   ├── reviews/
│       │   ├── rules/
│       │   └── risk/
│       ├── application/
│       │   ├── commands/
│       │   ├── queries/
│       │   ├── services/
│       │   └── ports/
│       ├── infrastructure/
│       │   ├── db/
│       │   ├── object_store/
│       │   ├── queue/
│       │   ├── ocr/
│       │   ├── ml/
│       │   └── observability/
│       ├── interfaces/
│       │   ├── http/
│       │   └── tasks/
│       └── settings.py
├── models/
│   ├── registry/
│   └── artifacts/
├── rules/
│   └── health_claims/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── contract/
│   └── e2e/
├── scripts/
│   ├── seed_demo.py
│   ├── anonymize_dataset.py
│   └── evaluate_pipeline.py
└── docs/
    ├── architecture.md
    ├── threat-model.md
    ├── data-dictionary.md
    └── model-cards/
```

---

## 26. Domain Model

### Claim

```text
id: UUID
tenant_id: UUID
external_id: str
line_of_business: enum
status: enum
policy_id: str | None
insured_party_ref: str | None
submitted_at: datetime
service_date: date | None
claimed_amount: Decimal | None
currency: str
risk_level: enum | None
risk_score: float | None
created_at: datetime
updated_at: datetime
```

### Document

```text
id: UUID
claim_id: UUID
object_key: str
sha256: str
mime_type: str
page_count: int
quality_status: enum
document_type: enum | None
classification_confidence: float | None
ocr_status: enum
created_at: datetime
```

### ExtractedField

```text
id: UUID
document_id: UUID
field_name: str
raw_value: str | None
normalized_value: JSON
confidence: float
page_number: int
bounding_box: JSON
extractor_name: str
extractor_version: str
human_verified: bool
```

### RuleResult

```text
id: UUID
claim_id: UUID
rule_id: str
rule_version: str
outcome: pass | fail | unknown
severity: info | warning | high
reason_code: str
evidence: JSON
executed_at: datetime
```

### ModelPrediction

```text
id: UUID
claim_id: UUID
model_name: str
model_version: str
prediction_type: str
score: float
label: str
reason_codes: JSON
evidence: JSON
created_at: datetime
```

### HumanReview

```text
id: UUID
claim_id: UUID
reviewer_id: UUID
decision: str
reason_code: str
comment: str | None
overrode_ai: bool
created_at: datetime
```

---

## 27. State Machine

```text
RECEIVED
  -> VALIDATING
  -> QUALITY_CHECKED
  -> OCR_PROCESSING
  -> EXTRACTING
  -> RULES_EVALUATING
  -> RISK_SCORING
  -> READY_FOR_REVIEW
  -> IN_REVIEW
  -> REVIEWED
  -> EXPORTED
```

حالت‌های خطا:

```text
REJECTED_FILE_FORMAT
QUALITY_FAILED
PROCESSING_FAILED
MANUAL_INTERVENTION_REQUIRED
```

---

## 28. API اولیه

```http
POST   /v1/claims
GET    /v1/claims/{claim_id}
POST   /v1/claims/{claim_id}/documents
POST   /v1/claims/{claim_id}/process
GET    /v1/claims/{claim_id}/results
GET    /v1/review-queue
POST   /v1/claims/{claim_id}/reviews
POST   /v1/claims/{claim_id}/fields/{field_id}/verify
GET    /v1/analytics/operations
GET    /v1/models
GET    /v1/audit-events
```

### Idempotency

تمام endpointهای write باید `Idempotency-Key` را پشتیبانی کنند.

### Error format

```json
{
  "error": {
    "code": "DOCUMENT_QUALITY_TOO_LOW",
    "message": "Document quality is below processing threshold.",
    "details": {},
    "trace_id": "..."
  }
}
```

---

## 29. بک‌لاگ MVP

### Epic 1 — Foundation

- [ ] ایجاد pyproject و dependency groups
- [ ] تنظیم Ruff، mypy و pytest
- [ ] Docker Compose شامل API، worker، PostgreSQL، Redis و MinIO
- [ ] settings با pydantic-settings
- [ ] health/readiness endpoint
- [ ] OpenTelemetry tracing
- [ ] structured logging با PII redaction

### Epic 2 — Identity and Tenancy

- [ ] tenant model
- [ ] user و role
- [ ] JWT/OIDC adapter
- [ ] RBAC
- [ ] tenant-scoped repository
- [ ] audit event برای login و access

### Epic 3 — Claim Intake

- [ ] create claim
- [ ] upload سند با pre-signed URL
- [ ] MIME validation
- [ ] SHA-256
- [ ] duplicate binary detection
- [ ] antivirus adapter interface
- [ ] idempotent intake

### Epic 4 — Processing Pipeline

- [ ] orchestration
- [ ] retry policy
- [ ] dead-letter queue
- [ ] document quality adapter
- [ ] OCR adapter
- [ ] classifier adapter
- [ ] extractor adapter
- [ ] persist result with model metadata

### Epic 5 — Completeness Rules

- [ ] YAML/JSON rule schema
- [ ] rule versioning
- [ ] deterministic evaluator
- [ ] evidence collection
- [ ] unknown outcome
- [ ] unit test fixtures

### Epic 6 — Review Workbench API

- [ ] queue query
- [ ] claim detail aggregation
- [ ] field correction
- [ ] review decision
- [ ] override recording
- [ ] reviewer metrics

### Epic 7 — Duplicate Detection

- [ ] exact hash
- [ ] pHash
- [ ] normalized OCR fingerprint
- [ ] key tuple match
- [ ] reason codes

### Epic 8 — Analytics

- [ ] processing latency
- [ ] queue depth
- [ ] OCR confidence
- [ ] correction rate
- [ ] override rate
- [ ] completeness recall
- [ ] export CSV

### Epic 9 — Security

- [ ] threat model
- [ ] PII inventory
- [ ] encryption configuration
- [ ] secret management
- [ ] audit immutability strategy
- [ ] backup/restore test
- [ ] retention job

### Epic 10 — Evaluation

- [ ] gold dataset schema
- [ ] field-level precision/recall/F1
- [ ] document classification metrics
- [ ] completeness confusion matrix
- [ ] slice metrics
- [ ] regression threshold in CI

---

## 30. Acceptance Criteria نمونه

### Upload

```gherkin
Given an authenticated user in tenant A
When the user uploads a supported PDF under the configured size limit
Then the document is stored in the tenant-scoped object path
And a SHA-256 checksum is stored
And an audit event is created
And no PII is emitted to logs
And a processing job is enqueued exactly once
```

### Extracted Field

```gherkin
Given OCR has completed
When an invoice total is extracted
Then the raw and normalized values are stored
And confidence, page and bounding box are stored
And the model name and version are traceable
And the reviewer can correct the value
And the correction creates an immutable audit event
```

### AI Safety

```gherkin
Given a high risk score
When the pipeline completes
Then the claim is routed to high priority review
And the claim is not rejected automatically
And at least one reason code and evidence item are displayed
```

---

## 31. Rule Schema

```yaml
id: health.required_prescription_for_pharmacy
version: 1.0.0
enabled: true
scope:
  line_of_business: health
  service_types:
    - pharmacy
severity: high
when:
  all:
    - field: claim.service_type
      op: equals
      value: pharmacy
check:
  document_exists:
    type: prescription
outcomes:
  pass:
    reason_code: REQUIRED_DOCUMENT_PRESENT
  fail:
    reason_code: MISSING_PRESCRIPTION
  unknown:
    reason_code: DOCUMENT_CLASSIFICATION_UNCERTAIN
```

---

## 32. مدل Adapter

```python
from typing import Protocol


class OCRResult: ...


class DocumentInput: ...


class OCRProvider(Protocol):
    async def extract(self, document: DocumentInput) -> OCRResult: ...


class RiskModel(Protocol):
    async def score(self, claim_id: str) -> "RiskPrediction": ...


class ObjectStore(Protocol):
    async def put(self, key: str, content: bytes, content_type: str) -> None: ...
```

---

## 33. Definition of Done

هر Story فقط زمانی Done است که:

- کد type-safe باشد؛
- تست واحد داشته باشد؛
- مسیر خطا تست شود؛
- لاگ فاقد PII باشد؛
- audit event لازم ثبت شود؛
- مستندات API به‌روز باشد؛
- migration بازگشت‌پذیر باشد؛
- metric و trace لازم اضافه شود؛
- security review انجام شود؛
- acceptance criteria پاس شود.

---

## 34. تست

### Unit

- rule evaluator؛
- normalizers؛
- state transition؛
- permission checks؛
- reason code mapping.

### Integration

- PostgreSQL؛
- MinIO؛
- Redis/queue؛
- OCR mock؛
- migration.

### Contract

- API schema؛
- event payload؛
- adapter interface.

### E2E

- upload تا review؛
- correction؛
- duplicate؛
- failed OCR؛
- tenant isolation.

### ML Regression

- fixed gold set؛
- metric floor؛
- slice metrics؛
- latency ceiling؛
- model artifact checksum.

---

## 35. Observability

Metricهای الزامی:

```text
claims_received_total
documents_processed_total
processing_duration_seconds
ocr_failure_total
field_confidence_histogram
human_field_correction_total
rules_failed_total
risk_flag_total
human_override_total
queue_depth
api_error_total
```

Trace:

- claim intake؛
- upload؛
- each pipeline stage؛
- DB؛
- object store؛
- review submission.

---

## 36. امنیت توسعه

- pre-commit؛
- dependency scan؛
- secret scan؛
- SAST؛
- container scan؛
- SBOM؛
- branch protection؛
- signed release artifact؛
- non-production synthetic data؛
- separate credentials per environment.

---

## 37. اولین Promptهای عملی برای Codex

### Prompt 1 — Bootstrap

```text
Create the repository scaffold described in this document.
Implement a modular monolith using FastAPI, SQLAlchemy 2 async, PostgreSQL,
Redis and MinIO. Add Docker Compose, Alembic, pytest, Ruff and mypy.
Create /health/live and /health/ready.
Use strict typing, dependency injection and structured logging with a PII
redaction filter. Do not implement OCR yet. Include tests and a Makefile.
```

### Prompt 2 — Claim Intake

```text
Implement tenant-scoped Claim and Document entities, repositories and APIs.
Support idempotent claim creation and document registration.
Generate a pre-signed MinIO upload URL. Validate MIME type and size.
After upload confirmation, compute/store SHA-256 through an async worker and
enqueue document processing exactly once. Record immutable audit events.
Include migrations, unit/integration tests and OpenAPI examples.
```

### Prompt 3 — Processing Pipeline

```text
Implement a stateful asynchronous document pipeline with ports for quality
checking, OCR, classification and field extraction. Use fake deterministic
adapters first. Persist every output with confidence, evidence, provider name
and model version. Add retry with exponential backoff and a dead-letter state.
Do not allow invalid state transitions. Add full tests.
```

### Prompt 4 — Rules Engine

```text
Implement a versioned YAML rules engine for claim completeness.
Support all/any/not, field comparisons and document_exists.
Every result must be pass/fail/unknown and include reason_code and evidence.
Unknown must be used when source confidence is below a configurable threshold.
Validate rule schemas with Pydantic and add fixtures and tests.
```

### Prompt 5 — Review

```text
Implement review queue APIs, claim aggregation, field verification/correction
and final human review. A risk score can change priority but can never produce
an automatic rejection. Store overrides, reasons and immutable audit events.
Add RBAC and tenant isolation tests.
```

---

## 38. داده نمایشی

برای demo از داده مصنوعی استفاده شود:

- نام و کد ملی کاملاً ساختگی؛
- تصاویر سند تولیدشده؛
- watermark «نمونه»؛
- شماره حساب نامعتبر؛
- عدم استفاده از داده واقعی یا لو‌رفته.

سناریوهای demo:

1. پرونده کامل و کم‌ریسک؛
2. نسخه مفقود؛
3. فاکتور تکراری؛
4. مبلغ جمع اشتباه؛
5. OCR با confidence پایین؛
6. override توسط کارشناس.

---

## 39. چک‌لیست Discovery مشتری

- حجم ماهانه پرونده و صفحه؟
- رشته و نوع خدمت پرتکرار؟
- متوسط زمان رسیدگی؟
- متوسط لمس انسانی؟
- نرخ نقص مدارک؟
- نرخ برگشت؟
- backlog؟
- سیستم‌های فعلی؟
- API یا DB access؟
- تعریف داخلی تقلب؟
- داده outcome؟
- هزینه ساعتی fully loaded؟
- SLA؟
- استقرار مورد قبول؟
- retention؟
- نقش تصمیم نهایی؟
- معیار موفقیت پایلوت؟
- بودجه و صاحب بودجه؟
- فرایند خرید؟
- sponsor اجرایی؟

---

## 40. نتیجه نهایی

این ایده از نظر قابلیت ایجاد یک شرکت نرم‌افزاری دفاع‌پذیر و درآمد سازمانی، قوی است؛ اما «استارتاپ سریع و بدون وابستگی» نیست. گلوگاه اصلی کدنویسی نیست، بلکه دسترسی به داده، فروش سازمانی، انطباق و یکپارچگی است.

بهترین نسخه اجرایی:

1. درمان تکمیلی؛
2. کنترل کامل‌بودن مدارک؛
3. استخراج و pre-fill؛
4. اولویت‌بندی کارشناسی؛
5. پایلوت پولی در shadow mode؛
6. duplicate و anomaly پس از اثبات ارزش؛
7. گسترش به بدنه خودرو.

تصمیم پیشنهادی:

> فقط پس از گرفتن Design Partner و نمونه داده، ساخت جدی را شروع کنید. قبل از آن، یک prototype محدود و synthetic demo کافی است.

---

## منابع منتخب

1. گزارش تحلیلی آمار اولیه عملکرد سال ۱۴۰۳ بازار بیمه کشور، به نقل از بیمه مرکزی:  
   https://rasadbours.com/گوگل-نیوز-77/1744745312108-گزارش-تحلیلی-آمار-اولیه-عملكرد-سال-1403-بازار-بیمه-كشور

2. گزارش تحلیلی آمار عملکرد بازار بیمه در هشت‌ماهه سال ۱۴۰۳، به نقل از بیمه مرکزی:  
   https://www.tasnimnews.ir/fa/news/1403/09/20/3216920/

3. قانون برنامه پنج‌ساله هفتم، ماده ۶۹، الزامات داده و سلامت الکترونیکی:  
   https://deeplaw.ir/laws.php?id=4356&table=legal_articles_2025

4. آیین‌نامه ضوابط کاروران سلامت الکترونیکی:  
   https://nezamat.ir/آییننامه-اجرایی-جزء-4-بند-الف-ماده-69-قا/

> توجه: آمار بازار بر پایه گزارش‌های منتشرشده و در برخی موارد ارقام خوداظهاری شرکت‌ها در سنهاب است. پیش از ارائه به سرمایه‌گذار یا قیمت‌گذاری، نسخه رسمی و جدید آمار بیمه مرکزی را دوباره کنترل کنید.
