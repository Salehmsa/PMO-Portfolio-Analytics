-- 05_clean_data.sql  |  المرحلة 4 - الخطوة 2: التنظيف
-- يبني الجداول النظيفة في المخطط dbo انطلاقاً من raw (التي تبقى كما هي)، ثم يضيف المفاتيح والعلاقات.
-- قابل لإعادة التشغيل أكثر من مرة.
USE PMO_Analytics;
GO

-- 0) حذف النسخ السابقة (الحقائق أولاً ثم الأبعاد)
IF OBJECT_ID('dbo.dq_fix_log') IS NOT NULL DROP TABLE dbo.dq_fix_log;
IF OBJECT_ID('dbo.fact_quality') IS NOT NULL DROP TABLE dbo.fact_quality;
IF OBJECT_ID('dbo.fact_change_request') IS NOT NULL DROP TABLE dbo.fact_change_request;
IF OBJECT_ID('dbo.fact_timesheet') IS NOT NULL DROP TABLE dbo.fact_timesheet;
IF OBJECT_ID('dbo.fact_risk') IS NOT NULL DROP TABLE dbo.fact_risk;
IF OBJECT_ID('dbo.fact_milestone') IS NOT NULL DROP TABLE dbo.fact_milestone;
IF OBJECT_ID('dbo.fact_project_snapshot') IS NOT NULL DROP TABLE dbo.fact_project_snapshot;
IF OBJECT_ID('dbo.dim_project') IS NOT NULL DROP TABLE dbo.dim_project;
IF OBJECT_ID('dbo.dim_employee') IS NOT NULL DROP TABLE dbo.dim_employee;
IF OBJECT_ID('dbo.dim_category') IS NOT NULL DROP TABLE dbo.dim_category;
IF OBJECT_ID('dbo.dim_client') IS NOT NULL DROP TABLE dbo.dim_client;
IF OBJECT_ID('dbo.dim_date') IS NOT NULL DROP TABLE dbo.dim_date;
GO

CREATE TABLE dbo.dq_fix_log (rule_no INT, table_name NVARCHAR(50), fix_description NVARCHAR(250), rows_affected INT);
GO

-- 1) الأبعاد
SELECT * INTO dbo.dim_date FROM raw.dim_date;
SELECT * INTO dbo.dim_category FROM raw.dim_category;
SELECT * INTO dbo.dim_employee FROM raw.dim_employee;
SELECT * INTO dbo.dim_project FROM raw.dim_project;

-- القاعدة 1: client_sector: حذف المسافات وتوحيد (ى -> ي)
SELECT client_id, client_name,
       REPLACE(LTRIM(RTRIM(client_sector)), N'ى', N'ي') AS client_sector,
       client_size, region, is_government
INTO dbo.dim_client FROM raw.dim_client;
INSERT dbo.dq_fix_log SELECT 1, N'dim_client', N'توحيد client_sector (مسافات، ى/ي)', COUNT(*)
FROM raw.dim_client r JOIN dbo.dim_client c ON c.client_id = r.client_id
WHERE r.client_sector COLLATE Arabic_100_BIN2 <> c.client_sector COLLATE Arabic_100_BIN2
   OR DATALENGTH(r.client_sector) <> DATALENGTH(c.client_sector);
GO

-- 2) fact_project_snapshot
-- القاعدة 2: ac_sar الفارغة = ev_sar / cpi (تقريب: دقة CPI ثلاث خانات، أقل من 0.1%)
-- القاعدة 3: actual_pct خارج 0-100 = ev_sar / bac_sar * 100 (استرجاع دقيق)
SELECT s.snapshot_id, s.project_id, s.date_key, s.planned_pct,
       CASE WHEN s.actual_pct < 0 OR s.actual_pct > 100
            THEN CAST(ROUND(s.ev_sar / p.bac_sar * 100, 2) AS DECIMAL(6,2)) ELSE s.actual_pct END AS actual_pct,
       s.pv_sar, s.ev_sar,
       CASE WHEN s.ac_sar IS NULL
            THEN CAST(ROUND(s.ev_sar / NULLIF(s.cpi, 0), 2) AS DECIMAL(16,2)) ELSE s.ac_sar END AS ac_sar,
       s.cpi, s.spi, s.eac_sar, s.rag_status, s.client_satisfaction, s.team_size
INTO dbo.fact_project_snapshot
FROM raw.fact_project_snapshot s JOIN raw.dim_project p ON p.project_id = s.project_id;
INSERT dbo.dq_fix_log SELECT 2, N'fact_project_snapshot', N'تعويض ac_sar الفارغة = ev/cpi', COUNT(*) FROM raw.fact_project_snapshot WHERE ac_sar IS NULL;
INSERT dbo.dq_fix_log SELECT 3, N'fact_project_snapshot', N'تصحيح actual_pct خارج 0-100 = ev/bac', COUNT(*) FROM raw.fact_project_snapshot WHERE actual_pct < 0 OR actual_pct > 100;
GO

-- 3) fact_timesheet
-- القاعدة 4: حذف التكرار (نبقي أصغر timesheet_id لكل موظف/مشروع/شهر)
-- القاعدة 5: hours_logged > 300 = cost_sar / hourly_cost_sar (استرجاع دقيق)
WITH d AS (
    SELECT t.*, ROW_NUMBER() OVER (PARTITION BY employee_id, project_id, date_key ORDER BY timesheet_id) AS rn
    FROM raw.fact_timesheet t)
SELECT d.timesheet_id, d.employee_id, d.project_id, d.date_key,
       CASE WHEN d.hours_logged > 300
            THEN CAST(ROUND(d.cost_sar / e.hourly_cost_sar, 1) AS DECIMAL(6,1)) ELSE d.hours_logged END AS hours_logged,
       d.overtime_hours, d.cost_sar
INTO dbo.fact_timesheet
FROM d JOIN raw.dim_employee e ON e.employee_id = d.employee_id
WHERE d.rn = 1;
INSERT dbo.dq_fix_log SELECT 4, N'fact_timesheet', N'حذف الصفوف المكررة',
       (SELECT COUNT(*) FROM raw.fact_timesheet) - (SELECT COUNT(*) FROM dbo.fact_timesheet);
INSERT dbo.dq_fix_log SELECT 5, N'fact_timesheet', N'تصحيح hours_logged الشاذة = cost/hourly_cost', COUNT(*) FROM raw.fact_timesheet WHERE hours_logged > 300;
GO

-- 4) fact_milestone
-- القاعدة 6: actual_date قبل بداية المشروع = planned_date + delay_days (delay_days سليم)
SELECT m.milestone_id, m.project_id, m.milestone_name, m.planned_date,
       CASE WHEN m.actual_date < p.start_date THEN DATEADD(DAY, m.delay_days, m.planned_date) ELSE m.actual_date END AS actual_date,
       m.delay_days, m.is_critical
INTO dbo.fact_milestone
FROM raw.fact_milestone m JOIN raw.dim_project p ON p.project_id = m.project_id;
INSERT dbo.dq_fix_log SELECT 6, N'fact_milestone', N'استرجاع actual_date = planned + delay_days', COUNT(*)
FROM raw.fact_milestone m JOIN raw.dim_project p ON p.project_id = m.project_id WHERE m.actual_date < p.start_date;
GO

-- 5) fact_risk
-- القاعدة 7: توحيد status وrisk_category (مسافات + تهجئات) إلى القيم القياسية
SELECT r.risk_id, r.project_id, r.owner_id,
       CASE c.cat COLLATE Arabic_100_BIN2
          WHEN N'الفنى' THEN N'الفني'
          WHEN N'الامني' THEN N'الأمني'
          WHEN N'سلسله الامداد' THEN N'سلسلة الإمداد'
          WHEN N'سلسلة الامداد' THEN N'سلسلة الإمداد'
          ELSE c.cat END AS risk_category,
       r.root_cause, r.probability, r.impact, r.risk_score, r.identified_date, r.closed_date,
       CASE c.st COLLATE Arabic_100_BIN2
          WHEN N'مغلق' THEN N'مُغلق'
          WHEN N'مخفف' THEN N'مُخفَّف'
          WHEN N'مُخفف' THEN N'مُخفَّف'
          WHEN N'تحقّق' THEN N'تحقق'
          ELSE c.st END AS status,
       r.exposure_sar
INTO dbo.fact_risk
FROM raw.fact_risk r
CROSS APPLY (SELECT LTRIM(RTRIM(r.risk_category)) AS cat, LTRIM(RTRIM(r.status)) AS st) c;
INSERT dbo.dq_fix_log SELECT 7, N'fact_risk', N'توحيد status وrisk_category', COUNT(*)
FROM raw.fact_risk r JOIN dbo.fact_risk c ON c.risk_id = r.risk_id
WHERE r.status COLLATE Arabic_100_BIN2 <> c.status COLLATE Arabic_100_BIN2 OR r.risk_category COLLATE Arabic_100_BIN2 <> c.risk_category COLLATE Arabic_100_BIN2
   OR DATALENGTH(r.status) <> DATALENGTH(c.status) OR DATALENGTH(r.risk_category) <> DATALENGTH(c.risk_category);
GO

-- 6) fact_change_request
-- القاعدة 8: decision_date قبل request_date: لا يمكن استرجاعه، فيُفرَّغ (NULL) بدل اختراع قيمة
SELECT cr_id, project_id, request_date,
       CASE WHEN decision_date < request_date THEN NULL ELSE decision_date END AS decision_date,
       change_type, requested_by, cost_impact_sar, schedule_impact_days, decision
INTO dbo.fact_change_request FROM raw.fact_change_request;
INSERT dbo.dq_fix_log SELECT 8, N'fact_change_request', N'تفريغ decision_date غير المنطقي (غير قابل للاسترجاع)', COUNT(*)
FROM raw.fact_change_request WHERE decision_date < request_date;
GO

-- 7) fact_quality (لا أخطاء)
SELECT * INTO dbo.fact_quality FROM raw.fact_quality;
GO

-- 8) المفاتيح الأساسية والعلاقات
ALTER TABLE dbo.dim_date ALTER COLUMN date_key INT NOT NULL;
ALTER TABLE dbo.dim_client ALTER COLUMN client_id INT NOT NULL;
ALTER TABLE dbo.dim_category ALTER COLUMN category_id INT NOT NULL;
ALTER TABLE dbo.dim_employee ALTER COLUMN employee_id INT NOT NULL;
ALTER TABLE dbo.dim_project ALTER COLUMN project_id INT NOT NULL;
ALTER TABLE dbo.fact_project_snapshot ALTER COLUMN snapshot_id INT NOT NULL;
ALTER TABLE dbo.fact_milestone ALTER COLUMN milestone_id INT NOT NULL;
ALTER TABLE dbo.fact_risk ALTER COLUMN risk_id INT NOT NULL;
ALTER TABLE dbo.fact_timesheet ALTER COLUMN timesheet_id INT NOT NULL;
ALTER TABLE dbo.fact_change_request ALTER COLUMN cr_id INT NOT NULL;
ALTER TABLE dbo.fact_quality ALTER COLUMN quality_id INT NOT NULL;
GO
ALTER TABLE dbo.dim_date ADD CONSTRAINT pk_dim_date PRIMARY KEY (date_key);
ALTER TABLE dbo.dim_client ADD CONSTRAINT pk_dim_client PRIMARY KEY (client_id);
ALTER TABLE dbo.dim_category ADD CONSTRAINT pk_dim_category PRIMARY KEY (category_id);
ALTER TABLE dbo.dim_employee ADD CONSTRAINT pk_dim_employee PRIMARY KEY (employee_id);
ALTER TABLE dbo.dim_project ADD CONSTRAINT pk_dim_project PRIMARY KEY (project_id);
ALTER TABLE dbo.fact_project_snapshot ADD CONSTRAINT pk_fact_snapshot PRIMARY KEY (snapshot_id);
ALTER TABLE dbo.fact_milestone ADD CONSTRAINT pk_fact_milestone PRIMARY KEY (milestone_id);
ALTER TABLE dbo.fact_risk ADD CONSTRAINT pk_fact_risk PRIMARY KEY (risk_id);
ALTER TABLE dbo.fact_timesheet ADD CONSTRAINT pk_fact_timesheet PRIMARY KEY (timesheet_id);
ALTER TABLE dbo.fact_change_request ADD CONSTRAINT pk_fact_cr PRIMARY KEY (cr_id);
ALTER TABLE dbo.fact_quality ADD CONSTRAINT pk_fact_quality PRIMARY KEY (quality_id);
-- يمنع عودة التكرار مستقبلاً
ALTER TABLE dbo.fact_timesheet ADD CONSTRAINT uq_timesheet_emp_proj_month UNIQUE (employee_id, project_id, date_key);
GO
ALTER TABLE dbo.dim_project ADD CONSTRAINT fk_project_category FOREIGN KEY (category_id) REFERENCES dbo.dim_category(category_id);
ALTER TABLE dbo.dim_project ADD CONSTRAINT fk_project_client FOREIGN KEY (client_id) REFERENCES dbo.dim_client(client_id);
ALTER TABLE dbo.dim_project ADD CONSTRAINT fk_project_pm FOREIGN KEY (pm_id) REFERENCES dbo.dim_employee(employee_id);
ALTER TABLE dbo.fact_project_snapshot ADD CONSTRAINT fk_snap_project FOREIGN KEY (project_id) REFERENCES dbo.dim_project(project_id);
ALTER TABLE dbo.fact_project_snapshot ADD CONSTRAINT fk_snap_date FOREIGN KEY (date_key) REFERENCES dbo.dim_date(date_key);
ALTER TABLE dbo.fact_milestone ADD CONSTRAINT fk_ms_project FOREIGN KEY (project_id) REFERENCES dbo.dim_project(project_id);
ALTER TABLE dbo.fact_risk ADD CONSTRAINT fk_risk_project FOREIGN KEY (project_id) REFERENCES dbo.dim_project(project_id);
ALTER TABLE dbo.fact_risk ADD CONSTRAINT fk_risk_owner FOREIGN KEY (owner_id) REFERENCES dbo.dim_employee(employee_id);
ALTER TABLE dbo.fact_timesheet ADD CONSTRAINT fk_ts_employee FOREIGN KEY (employee_id) REFERENCES dbo.dim_employee(employee_id);
ALTER TABLE dbo.fact_timesheet ADD CONSTRAINT fk_ts_project FOREIGN KEY (project_id) REFERENCES dbo.dim_project(project_id);
ALTER TABLE dbo.fact_timesheet ADD CONSTRAINT fk_ts_date FOREIGN KEY (date_key) REFERENCES dbo.dim_date(date_key);
ALTER TABLE dbo.fact_change_request ADD CONSTRAINT fk_cr_project FOREIGN KEY (project_id) REFERENCES dbo.dim_project(project_id);
ALTER TABLE dbo.fact_quality ADD CONSTRAINT fk_q_project FOREIGN KEY (project_id) REFERENCES dbo.dim_project(project_id);
GO

-- 9) النتائج: سجل الإصلاحات + إعادة الفحوصات على dbo (كلها يجب أن تكون صفراً)
SELECT * FROM dbo.dq_fix_log ORDER BY rule_no;

SELECT * FROM (
    SELECT 1 AS check_no, N'snapshot: ac_sar فارغة' AS check_name, COUNT(*) AS rows_found FROM dbo.fact_project_snapshot WHERE ac_sar IS NULL
  UNION ALL SELECT 2, N'snapshot: actual_pct خارج 0-100', COUNT(*) FROM dbo.fact_project_snapshot WHERE actual_pct < 0 OR actual_pct > 100
  UNION ALL SELECT 3, N'timesheet: صفوف مكررة', COALESCE(SUM(cnt - 1), 0)
            FROM (SELECT COUNT(*) AS cnt FROM dbo.fact_timesheet GROUP BY employee_id, project_id, date_key HAVING COUNT(*) > 1) d
  UNION ALL SELECT 4, N'timesheet: hours_logged > 300', COUNT(*) FROM dbo.fact_timesheet WHERE hours_logged > 300
  UNION ALL SELECT 5, N'milestone: actual_date قبل بداية المشروع', COUNT(*)
            FROM dbo.fact_milestone m JOIN dbo.dim_project p ON p.project_id = m.project_id WHERE m.actual_date < p.start_date
  UNION ALL SELECT 6, N'risk: قيم غير قياسية', COUNT(*) FROM dbo.fact_risk
            WHERE status COLLATE Arabic_100_BIN2 NOT IN (N'تحقق', N'مفتوح', N'مُخفَّف', N'مُغلق') OR DATALENGTH(status) <> DATALENGTH(LTRIM(RTRIM(status)))
               OR risk_category COLLATE Arabic_100_BIN2 NOT IN (N'الأمني', N'الامتثال', N'العميل', N'الفني', N'الموارد', N'النطاق', N'سلسلة الإمداد') OR DATALENGTH(risk_category) <> DATALENGTH(LTRIM(RTRIM(risk_category)))
  UNION ALL SELECT 7, N'client: client_sector غير قياسي', COUNT(*) FROM dbo.dim_client
            WHERE client_sector COLLATE Arabic_100_BIN2 NOT IN (N'اتصالات', N'تعليم', N'حكومي', N'صحي', N'طاقة', N'مالي') OR DATALENGTH(client_sector) <> DATALENGTH(LTRIM(RTRIM(client_sector)))
  UNION ALL SELECT 8, N'change_request: decision_date قبل request_date', COUNT(*) FROM dbo.fact_change_request WHERE decision_date < request_date
) q ORDER BY check_no;

SELECT N'fact_timesheet' AS table_name, (SELECT COUNT(*) FROM raw.fact_timesheet) AS raw_rows, (SELECT COUNT(*) FROM dbo.fact_timesheet) AS clean_rows
UNION ALL SELECT N'fact_project_snapshot', (SELECT COUNT(*) FROM raw.fact_project_snapshot), (SELECT COUNT(*) FROM dbo.fact_project_snapshot)
UNION ALL SELECT N'fact_risk', (SELECT COUNT(*) FROM raw.fact_risk), (SELECT COUNT(*) FROM dbo.fact_risk)
UNION ALL SELECT N'fact_milestone', (SELECT COUNT(*) FROM raw.fact_milestone), (SELECT COUNT(*) FROM dbo.fact_milestone);
