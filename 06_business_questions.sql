-- 06_business_questions.sql  |  المرحلة 5: الإجابة عن أسئلة العمل الـ 12 بـ SQL
-- شغّل الملف كاملاً في SSMS. ينتج 14 جدول نتائج، أول عمود في كل جدول (q) يحدد رقم السؤال.
USE PMO_Analytics;
GO

-- عرض مساعد: آخر لقطة لكل مشروع (يُستخدم أيضاً لاحقاً في Power BI)
CREATE OR ALTER VIEW dbo.vw_last_snapshot AS
SELECT snapshot_id, project_id, date_key, planned_pct, actual_pct, pv_sar, ev_sar, ac_sar, cpi, spi, eac_sar, rag_status, team_size
FROM (SELECT s.*, ROW_NUMBER() OVER (PARTITION BY project_id ORDER BY date_key DESC) AS rn
      FROM dbo.fact_project_snapshot s) x
WHERE rn = 1;
GO

-- Q1a: حالة RAG الحالية للمشاريع الجارية
SELECT 'Q1a' AS q, l.rag_status, COUNT(*) AS projects
FROM dbo.vw_last_snapshot l JOIN dbo.dim_project p ON p.project_id = l.project_id
WHERE p.status = N'جارٍ'
GROUP BY l.rag_status;

-- Q1b: تطور RAG خلال آخر 12 شهراً (كل المشاريع النشطة في كل شهر)
SELECT 'Q1b' AS q, date_key,
       SUM(CASE WHEN rag_status = N'أخضر' THEN 1 ELSE 0 END) AS green,
       SUM(CASE WHEN rag_status = N'أصفر' THEN 1 ELSE 0 END) AS yellow,
       SUM(CASE WHEN rag_status = N'أحمر' THEN 1 ELSE 0 END) AS red
FROM dbo.fact_project_snapshot
WHERE date_key >= 20251201
GROUP BY date_key ORDER BY date_key;

-- Q2a: تأخر المعالم حسب قطاع العميل
SELECT 'Q2a' AS q, c.client_sector, COUNT(*) AS milestones,
       ROUND(AVG(1.0 * m.delay_days), 1) AS avg_delay_days,
       ROUND(100.0 * SUM(CASE WHEN m.delay_days > 7 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_late_over_7d
FROM dbo.fact_milestone m
JOIN dbo.dim_project p ON p.project_id = m.project_id
JOIN dbo.dim_client c ON c.client_id = p.client_id
WHERE m.delay_days IS NOT NULL
GROUP BY c.client_sector ORDER BY avg_delay_days DESC;

-- Q2b: تأخر المعالم حسب فئة المشروع
SELECT 'Q2b' AS q, k.category_name, COUNT(*) AS milestones,
       ROUND(AVG(1.0 * m.delay_days), 1) AS avg_delay_days,
       ROUND(100.0 * SUM(CASE WHEN m.delay_days > 7 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_late_over_7d
FROM dbo.fact_milestone m
JOIN dbo.dim_project p ON p.project_id = m.project_id
JOIN dbo.dim_category k ON k.category_id = p.category_id
WHERE m.delay_days IS NOT NULL
GROUP BY k.category_name ORDER BY avg_delay_days DESC;

-- Q3: المشاريع الجارية المرشحة للتأخر (SPI/CPI ضعيف أو معالم متأخرة مفتوحة)
SELECT 'Q3' AS q, p.project_code, p.project_name, l.spi, l.cpi, l.rag_status,
       COALESCE(od.overdue_open, 0) AS overdue_open_milestones
FROM dbo.vw_last_snapshot l
JOIN dbo.dim_project p ON p.project_id = l.project_id
LEFT JOIN (SELECT project_id, COUNT(*) AS overdue_open
           FROM dbo.fact_milestone WHERE actual_date IS NULL AND delay_days > 0
           GROUP BY project_id) od ON od.project_id = p.project_id
WHERE p.status = N'جارٍ' AND (l.spi < 0.97 OR l.cpi < 0.95 OR COALESCE(od.overdue_open, 0) > 0)
ORDER BY l.spi;

-- Q4a: إجمالي الميزانية مقابل التقدير النهائي (آخر لقطة لكل مشروع)
SELECT 'Q4a' AS q,
       ROUND(SUM(p.bac_sar) / 1000000.0, 1) AS total_bac_m,
       ROUND(SUM(l.eac_sar) / 1000000.0, 1) AS total_eac_m,
       ROUND(SUM(l.eac_sar - p.bac_sar) / 1000000.0, 1) AS total_overrun_m,
       ROUND(100.0 * SUM(l.eac_sar - p.bac_sar) / SUM(p.bac_sar), 1) AS overrun_pct
FROM dbo.vw_last_snapshot l JOIN dbo.dim_project p ON p.project_id = l.project_id;

-- Q4b: أكبر 5 مساهمين في التجاوز
SELECT 'Q4b' AS q, project_code, project_name, category_name, client_name, bac_m, overrun_m, overrun_pct
FROM (SELECT p.project_code, p.project_name, k.category_name, c.client_name,
             ROUND(p.bac_sar / 1000000.0, 2) AS bac_m,
             ROUND((l.eac_sar - p.bac_sar) / 1000000.0, 2) AS overrun_m,
             ROUND(100.0 * (l.eac_sar - p.bac_sar) / p.bac_sar, 1) AS overrun_pct,
             ROW_NUMBER() OVER (ORDER BY (l.eac_sar - p.bac_sar) DESC) AS rn
      FROM dbo.vw_last_snapshot l
      JOIN dbo.dim_project p ON p.project_id = l.project_id
      JOIN dbo.dim_category k ON k.category_id = p.category_id
      JOIN dbo.dim_client c ON c.client_id = p.client_id) t
WHERE rn <= 5 ORDER BY rn;

-- Q5a: هل يتفاقم التجاوز مع حجم الميزانية؟ (4 شرائح)
SELECT 'Q5a' AS q, quartile, COUNT(*) AS projects,
       ROUND(MIN(bac_sar) / 1000000.0, 2) AS min_bac_m, ROUND(MAX(bac_sar) / 1000000.0, 2) AS max_bac_m,
       ROUND(AVG(overrun_pct), 1) AS avg_overrun_pct
FROM (SELECT p.bac_sar, 100.0 * (l.eac_sar - p.bac_sar) / p.bac_sar AS overrun_pct,
             NTILE(4) OVER (ORDER BY p.bac_sar) AS quartile
      FROM dbo.vw_last_snapshot l JOIN dbo.dim_project p ON p.project_id = l.project_id) t
GROUP BY quartile ORDER BY quartile;

-- Q5b: التجاوز حسب فئة المشروع
SELECT 'Q5b' AS q, k.category_name, COUNT(*) AS projects,
       ROUND(AVG(100.0 * (l.eac_sar - p.bac_sar) / p.bac_sar), 1) AS avg_overrun_pct
FROM dbo.vw_last_snapshot l
JOIN dbo.dim_project p ON p.project_id = l.project_id
JOIN dbo.dim_category k ON k.category_id = p.category_id
GROUP BY k.category_name ORDER BY avg_overrun_pct DESC;

-- Q6: أعلى 10 مخاطر مفتوحة قيمةً
SELECT 'Q6' AS q, risk_id, project_code, risk_category, root_cause, risk_score, exposure_m, owner
FROM (SELECT r.risk_id, p.project_code, r.risk_category, r.root_cause, r.risk_score,
             ROUND(r.exposure_sar / 1000000.0, 2) AS exposure_m, e.employee_name AS owner,
             ROW_NUMBER() OVER (ORDER BY r.exposure_sar DESC) AS rn
      FROM dbo.fact_risk r
      JOIN dbo.dim_project p ON p.project_id = r.project_id
      JOIN dbo.dim_employee e ON e.employee_id = r.owner_id
      WHERE r.status IN (N'مفتوح', N'مُخفَّف')) t
WHERE rn <= 10 ORDER BY rn;

-- Q7: Pareto للأسباب الجذرية (بالقيمة المعرّضة)
WITH rc AS (SELECT root_cause, COUNT(*) AS risks, SUM(exposure_sar) AS exposure
            FROM dbo.fact_risk GROUP BY root_cause)
SELECT 'Q7' AS q, root_cause, risks, ROUND(exposure / 1000000.0, 2) AS exposure_m,
       ROUND(100.0 * SUM(exposure) OVER (ORDER BY exposure DESC ROWS UNBOUNDED PRECEDING)
             / SUM(exposure) OVER (), 1) AS cumulative_pct
FROM rc ORDER BY exposure DESC;

-- Q8: استغلال الموارد حسب الدور
WITH m AS (SELECT employee_id, date_key, SUM(hours_logged) AS hrs
           FROM dbo.fact_timesheet GROUP BY employee_id, date_key)
SELECT 'Q8' AS q, e.role, COUNT(DISTINCT e.employee_id) AS employees,
       ROUND(AVG(100.0 * m.hrs / e.monthly_capacity_hours), 1) AS avg_util_pct,
       ROUND(100.0 * SUM(CASE WHEN m.hrs > e.monthly_capacity_hours THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_months_over_100,
       ROUND(100.0 * SUM(CASE WHEN m.hrs < 0.6 * e.monthly_capacity_hours THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_months_under_60
FROM m JOIN dbo.dim_employee e ON e.employee_id = m.employee_id
GROUP BY e.role ORDER BY avg_util_pct DESC;

-- Q9: هل إعادة العمل مرتبطة بتأخر المعالم؟
WITH q AS (SELECT project_id, AVG(1.0 * accepted_first_time) AS acc, SUM(rework_hours) AS rework
           FROM dbo.fact_quality GROUP BY project_id),
     d AS (SELECT project_id, AVG(1.0 * delay_days) AS avg_delay
           FROM dbo.fact_milestone WHERE delay_days IS NOT NULL GROUP BY project_id)
SELECT 'Q9' AS q,
       CASE WHEN q.acc < 0.6 THEN N'قبول أقل من 60%' WHEN q.acc < 0.8 THEN N'قبول 60-80%' ELSE N'قبول 80% فأكثر' END AS first_time_acceptance,
       COUNT(*) AS projects, ROUND(AVG(q.rework), 0) AS avg_rework_hours,
       ROUND(AVG(d.avg_delay), 1) AS avg_milestone_delay_days
FROM q JOIN d ON d.project_id = q.project_id
GROUP BY CASE WHEN q.acc < 0.6 THEN N'قبول أقل من 60%' WHEN q.acc < 0.8 THEN N'قبول 60-80%' ELSE N'قبول 80% فأكثر' END
ORDER BY MIN(q.acc);

-- Q10: طلبات التغيير وأثرها حسب العميل
SELECT 'Q10' AS q, c.client_name, COUNT(*) AS requests,
       SUM(CASE WHEN r.decision = N'معتمد' THEN 1 ELSE 0 END) AS approved,
       ROUND(SUM(CASE WHEN r.decision = N'معتمد' THEN r.cost_impact_sar ELSE 0 END) / 1000000.0, 2) AS approved_cost_m,
       SUM(CASE WHEN r.decision = N'معتمد' THEN r.schedule_impact_days ELSE 0 END) AS approved_days
FROM dbo.fact_change_request r
JOIN dbo.dim_project p ON p.project_id = r.project_id
JOIN dbo.dim_client c ON c.client_id = p.client_id
GROUP BY c.client_name ORDER BY approved_cost_m DESC;

-- Q11: رضا العميل حسب حالة RAG
SELECT 'Q11' AS q, rag_status, COUNT(*) AS surveys, ROUND(AVG(client_satisfaction), 2) AS avg_satisfaction
FROM dbo.fact_project_snapshot
WHERE client_satisfaction IS NOT NULL
GROUP BY rag_status ORDER BY avg_satisfaction DESC;

-- Q12: ترتيب أولويات المحفظة (المشاريع الجارية): 40% قيمة استراتيجية + 30% أداء + 30% (1 - خطر)
SELECT 'Q12' AS q, project_code, project_name, strategic_score, perf_index, avg_open_risk,
       priority_score,
       CASE WHEN priority_score >= 70 THEN N'تعزيز'
            WHEN priority_score >= 55 THEN N'استمرار مع متابعة'
            ELSE N'مراجعة / تدخل' END AS decision
FROM (SELECT p.project_code, p.project_name, p.strategic_score,
             ROUND(x.perf, 2) AS perf_index,
             ROUND(COALESCE(rk.avg_risk, 0), 1) AS avg_open_risk,
             ROUND(100.0 * (0.4 * p.strategic_score / 10.0 + 0.3 * x.perf + 0.3 * (1 - COALESCE(rk.avg_risk, 0) / 25.0)), 1) AS priority_score
      FROM dbo.dim_project p
      JOIN (SELECT project_id,
                   CASE WHEN (CASE WHEN cpi < spi THEN cpi ELSE spi END) > 1 THEN 1.0
                        ELSE (CASE WHEN cpi < spi THEN cpi ELSE spi END) END AS perf
            FROM dbo.vw_last_snapshot) x ON x.project_id = p.project_id
      LEFT JOIN (SELECT project_id, AVG(1.0 * risk_score) AS avg_risk
                 FROM dbo.fact_risk WHERE status IN (N'مفتوح', N'مُخفَّف') GROUP BY project_id) rk
             ON rk.project_id = p.project_id
      WHERE p.status = N'جارٍ') t
ORDER BY priority_score DESC;
