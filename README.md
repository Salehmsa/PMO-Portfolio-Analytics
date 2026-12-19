# PMO Portfolio Analytics

**End-to-end PMO analytics on a synthetic portfolio of 60 IT projects — SQL Server → Power BI.**
Earned Value, risk exposure, resource utilization, quality, change control, and an early-warning layer on top of RAG.

[العربية](#العربية) · [English](#english)

**[Live interactive dashboard](https://salehmsa.github.io/PMO-Portfolio-Analytics/)** — Arabic/English, light/dark, global filters (category, status, client sector, RAG).

> **Note on scope.** The project is *inspired by* the seven PMO service lines publicly listed by MIS (planning, resources, risk, budget, quality, change, stakeholders) plus portfolio governance. All data is **synthetic**. It does not reproduce any company's projects, clients, tools or methodology.

---

## English

### Business questions
- Is the portfolio on budget and on schedule, and where is the money going?
- Which projects need management attention **now**, and which look green but are already drifting?
- Where are the open risks concentrated, and how large is the exposure?
- Which roles are over- or under-utilized?
- Which projects should be continued, reviewed or stopped?

### Pipeline
```
generate_pmo_data.py  →  output/ (raw, with 162 injected errors)
load_to_sql.py        →  SQL Server (PMO_Analytics)
04_data_quality_checks.sql → 10 checks that match the injected errors exactly
05_clean_data.sql     →  fixes logged in a table; all checks return 0 afterwards
06_business_questions.sql  → 12 business questions
07_priority_model.sql →  priority score + decision per project
Power BI (PBIP)       →  star schema, 39 DAX measures, 4-page dashboard
```

### Data model (star schema)
- **Dimensions (5):** `dim_date`, `dim_client`, `dim_category`, `dim_employee`, `dim_project`
- **Facts (6):** `fact_project_snapshot`, `fact_milestone`, `fact_risk`, `fact_timesheet`, `fact_change_request`, `fact_quality`
- **Views (1:1 with project):** `vw_last_snapshot`, `vw_portfolio_priority`
- `dim_employee` plays three roles (timesheet resource, risk owner, project manager): one active relationship, the others inactive and used through `USERELATIONSHIP`.

### Mapping to PMO service lines
| PMO service | Fact table | Key KPIs | Dashboard page |
|---|---|---|---|
| Budget management | `fact_project_snapshot` | BAC, EAC, VAC, CPI, Overrun % | Executive Summary, Cost & Schedule |
| Planning & task management | `fact_milestone` | Avg delay days, Late milestones %, SPI | Cost & Schedule |
| Resource allocation | `fact_timesheet` | Utilization %, Overtime hours, Labor cost | Resources |
| Risk management | `fact_risk` | Open risks, Open exposure, High risks | Risk |
| Quality management | `fact_quality` | First-time acceptance % | Cost & Schedule |
| Change management | `fact_change_request` | Approved change cost | Cost & Schedule |
| Portfolio governance | `vw_portfolio_priority` | Priority score, Early warning, Decision | Executive Summary |

### Key KPI definitions
- **CPI = EV / AC**, **SPI = EV / PV** — portfolio values are ratios of sums, not averages of project ratios.
- **RAG** uses `min(CPI, SPI)`: green ≥ 0.95, yellow 0.85–0.95, red < 0.85.
- **Early warning** flags a green project with at least one signal: SPI < 0.97, CPI < 0.95, or an open milestone past its planned date.
- SPI converges to 1.0 at completion, so real delay is measured with milestone `delay_days`.

### Headline results (synthetic data)
| Metric | Value |
|---|---|
| Total budget (BAC) | 251.62 M SAR |
| Forecast variance (VAC) | −22.22 M SAR (8.8 % overrun) |
| Active projects | 15 (10 green / 3 yellow / 2 red) |
| Early-warning projects | 5 |
| Open risks / exposure | 62 / 16.97 M SAR (14 high) |
| Milestones late by more than 7 days | 34.1 % |
| Overall utilization | 87.4 % (QA 116.8 %, PM 58.5 %) |

Five projects account for 67 % of the net forecast overrun, and one of them holds seven of the ten largest open risks — attention should be targeted, not spread.

### Data quality
162 errors were injected on purpose (missing actual costs, duplicate timesheet rows, outlier hours, ...). Each was detected by a SQL check, fixed in `05_clean_data.sql`, and logged. Dashboard figures were reconciled against SQL results.

### Repository layout
```
04_data_quality_checks.sql … 07_priority_model.sql   SQL pipeline
generate_pmo_data.py    synthetic data generator
load_to_sql.py          CSV → SQL Server loader
output/                 raw CSVs (with injected errors)
output_clean/           cleaned CSVs used by the model
PMO_Portfolio.pbip      open this in Power BI Desktop
PMO_Portfolio.SemanticModel/   tables, relationships, measures (TMDL)
PMO_Portfolio.Report/          report pages (PBIR)
PMO_Executive_Report.docx      executive report (Arabic)
docs/index.html         interactive HTML dashboard (GitHub Pages)
docs/screenshots/       Power BI dashboard screenshots
```

### How to run
1. `python generate_pmo_data.py` then create a SQL Server database `PMO_Analytics`.
2. `python load_to_sql.py` to load the raw tables.
3. Run the SQL scripts `04` → `07` in order.
4. Open `PMO_Portfolio.pbip` in Power BI Desktop (June 2025 or later; PBIP/PBIR enabled) and refresh against your server.

### Dashboard
Interactive version: **[salehmsa.github.io/PMO-Portfolio-Analytics/](https://salehmsa.github.io/PMO-Portfolio-Analytics/)**. The screenshots below are from the Power BI report.

![Executive Summary](docs/screenshots/01_executive_summary.png)
![Cost and Schedule](docs/screenshots/02_cost_schedule.png)
![Risk](docs/screenshots/03_risk.png)
![Resources](docs/screenshots/04_resources.png)

### Limitations
- Synthetic data: findings demonstrate the method, not real performance.
- Project categories (ERP, cloud, data centers, cyber, data/AI, digital) are an assumption.
- Category overrun on the dashboard is budget-weighted; SQL question 5b uses a simple mean of project percentages, so the two differ by design.

---

<div dir="rtl">

## العربية

**تحليلات محفظة PMO من البداية للنهاية على محفظة اصطناعية من 60 مشروع تقني — من SQL Server إلى Power BI.**
القيمة المكتسبة، التعرض للمخاطر، استغلال الموارد، الجودة، التغيير، وطبقة إنذار مبكر فوق نظام الألوان RAG.

> **نطاق المشروع:** مشروع **مستوحى من** خدمات PMO السبع المعلنة لدى MIS (التخطيط، الموارد، المخاطر، الميزانية، الجودة، التغيير، أصحاب المصلحة) مع حوكمة المحافظ. جميع البيانات **اصطناعية**، ولا يحاكي مشاريع أي شركة أو عملاءها أو أدواتها أو منهجيتها.

**[اللوحة التفاعلية](https://salehmsa.github.io/PMO-Portfolio-Analytics/)** — عربي/إنجليزي، فاتح/داكن، مع فلاتر عامة (الفئة، الحالة، قطاع العميل، RAG).

### الأسئلة التي يجيب عنها
- هل المحفظة ضمن الميزانية والجدول، وأين تذهب الأموال؟
- أي المشاريع تحتاج تدخلاً **الآن**، وأيها يبدو أخضر لكنه بدأ ينحرف؟
- أين تتركز المخاطر المفتوحة وما حجم التعرض؟
- أي الأدوار مُفرَط أو ناقص الاستغلال؟
- أي المشاريع تستمر، وأيها يُراجع أو يتوقف؟

### مسار العمل
توليد البيانات (مع 162 خطأً مُدرَجاً عمداً) ← تحميلها إلى SQL Server ← 10 فحوصات جودة تطابق الأخطاء تماماً ← تنظيف موثّق ← 12 سؤالاً تجارياً ← نموذج أولوية ← نموذج نجمي في Power BI بـ 39 مقياس DAX ولوحة من 4 صفحات.

### نموذج البيانات
5 أبعاد (التاريخ، العميل، الفئة، الموظف، المشروع) و6 جداول حقائق (لقطة المشروع، المراحل، المخاطر، سجل الساعات، طلبات التغيير، الجودة). بُعد الموظف يؤدي ثلاثة أدوار: علاقة واحدة نشطة والباقي غير نشطة وتُستدعى بـ `USERELATIONSHIP`.

### ربط خدمات PMO بالمشروع
| الخدمة | جدول الحقائق | أهم المؤشرات | الصفحة |
|---|---|---|---|
| إدارة الميزانيات | `fact_project_snapshot` | BAC, EAC, VAC, CPI | الملخص التنفيذي، التكلفة والجدول |
| التخطيط والمهام | `fact_milestone` | متوسط التأخر، المراحل المتأخرة %، SPI | التكلفة والجدول |
| توزيع الموارد | `fact_timesheet` | الاستغلال %، الساعات الإضافية | الموارد |
| إدارة المخاطر | `fact_risk` | المخاطر المفتوحة والتعرض المالي | المخاطر |
| إدارة الجودة | `fact_quality` | القبول من أول مرة % | التكلفة والجدول |
| إدارة التغيير | `fact_change_request` | تكلفة التغييرات المعتمدة | التكلفة والجدول |
| حوكمة المحافظ | `vw_portfolio_priority` | درجة الأولوية، الإنذار المبكر، القرار | الملخص التنفيذي |

### تعريفات أساسية
- **CPI = EV / AC** و**SPI = EV / PV**، وعلى مستوى المحفظة هي نسبة مجاميع وليست متوسط نسب.
- **RAG** يعتمد `min(CPI, SPI)`: أخضر ≥ 0.95، أصفر 0.85–0.95، أحمر < 0.85.
- **الإنذار المبكر**: مشروع أخضر فيه إشارة واحدة على الأقل: SPI < 0.97 أو CPI < 0.95 أو مرحلة مفتوحة تجاوزت موعدها.
- يقترب SPI من 1.0 عند الاكتمال، لذلك يُقاس التأخر الفعلي بـ `delay_days` للمراحل.

### أبرز النتائج (بيانات اصطناعية)
- الميزانية 251.62 مليون ر.س، والانحراف المتوقع −22.22 مليون (تجاوز 8.8%).
- 15 مشروعاً نشطاً: 10 أخضر، 3 أصفر، 2 أحمر؛ و5 مشاريع في الإنذار المبكر.
- 62 خطراً مفتوحاً بتعرض 16.97 مليون، منها 14 عالية.
- 34.1% من المراحل تأخرت أكثر من 7 أيام.
- الاستغلال الكلي 87.4% (ضمان الجودة 116.8%، مديرو المشاريع 58.5%).
- خمسة مشاريع تمثل 67% من صافي التجاوز المتوقع، وأحدها يحمل سبعاً من أكبر عشرة مخاطر.

### التشغيل
1. شغّل `generate_pmo_data.py` وأنشئ قاعدة `PMO_Analytics` في SQL Server.
2. شغّل `load_to_sql.py`.
3. نفّذ سكربتات `04` إلى `07` بالترتيب.
4. افتح `PMO_Portfolio.pbip` في Power BI Desktop وحدّث الاتصال بخادمك.

### حدود المشروع
- البيانات اصطناعية، فالنتائج تُظهر المنهج لا أداءً حقيقياً.
- فئات المشاريع (ERP، سحابة، مراكز بيانات، أمن سيبراني، بيانات/ذكاء اصطناعي، رقمي) افتراض.
- تجاوز الفئة في اللوحة مرجّح بالميزانية، بينما السؤال 5b في SQL يستخدم متوسطاً بسيطاً، فالرقمان يختلفان عمداً.

</div>
