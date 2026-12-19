-- 04_data_quality_checks.sql  |  المرحلة 4 - الخطوة 1: اكتشاف الأخطاء في البيانات الخام (raw)
-- شغّل الملف كاملاً في SSMS، ثم الصق لي جدول النتائج.
USE PMO_Analytics;
GO

SELECT * FROM (
    SELECT 1 AS check_no, N'snapshot: ac_sar فارغة' AS check_name, COUNT(*) AS rows_found
    FROM raw.fact_project_snapshot WHERE ac_sar IS NULL
  UNION ALL
    SELECT 2, N'snapshot: actual_pct خارج 0-100', COUNT(*)
    FROM raw.fact_project_snapshot WHERE actual_pct < 0 OR actual_pct > 100
  UNION ALL
    SELECT 3, N'timesheet: صفوف مكررة (فائض عن الصف الأول)', COALESCE(SUM(cnt - 1), 0)
    FROM (SELECT COUNT(*) AS cnt FROM raw.fact_timesheet
          GROUP BY employee_id, project_id, date_key HAVING COUNT(*) > 1) d
  UNION ALL
    SELECT 4, N'timesheet: hours_logged > 300', COUNT(*)
    FROM raw.fact_timesheet WHERE hours_logged > 300
  UNION ALL
    SELECT 5, N'milestone: actual_date قبل بداية المشروع', COUNT(*)
    FROM raw.fact_milestone m JOIN raw.dim_project p ON p.project_id = m.project_id
    WHERE m.actual_date < p.start_date
  UNION ALL
    SELECT 6, N'risk: status أو risk_category غير قياسية', COUNT(*)
    FROM raw.fact_risk
    WHERE status COLLATE Arabic_100_BIN2 NOT IN (N'تحقق', N'مفتوح', N'مُخفَّف', N'مُغلق')
       OR DATALENGTH(status) <> DATALENGTH(LTRIM(RTRIM(status)))
       OR risk_category COLLATE Arabic_100_BIN2 NOT IN (N'الأمني', N'الامتثال', N'العميل', N'الفني', N'الموارد', N'النطاق', N'سلسلة الإمداد')
       OR DATALENGTH(risk_category) <> DATALENGTH(LTRIM(RTRIM(risk_category)))
  UNION ALL
    SELECT 7, N'client: client_sector غير قياسي', COUNT(*)
    FROM raw.dim_client
    WHERE client_sector COLLATE Arabic_100_BIN2 NOT IN (N'اتصالات', N'تعليم', N'حكومي', N'صحي', N'طاقة', N'مالي')
       OR DATALENGTH(client_sector) <> DATALENGTH(LTRIM(RTRIM(client_sector)))
  UNION ALL
    SELECT 8, N'change_request: decision_date قبل request_date', COUNT(*)
    FROM raw.fact_change_request WHERE decision_date < request_date
  UNION ALL
    SELECT 9, N'فحص تحكم: risk closed_date قبل identified_date', COUNT(*)
    FROM raw.fact_risk WHERE closed_date < identified_date
  UNION ALL
    SELECT 10, N'فحص تحكم: صفوف لقطات بمشروع غير موجود', COUNT(*)
    FROM raw.fact_project_snapshot s
    WHERE NOT EXISTS (SELECT 1 FROM raw.dim_project p WHERE p.project_id = s.project_id)
) q
ORDER BY check_no;
