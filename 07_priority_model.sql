-- 07_priority_model.sql  |  المرحلة 5: نموذج أولويات المحفظة (نسخة معدّلة) كعرض قابل لإعادة الاستخدام في Power BI
-- المعادلة: 100 × (0.4 × القيمة الاستراتيجية/10 + 0.3 × الأداء + 0.3 × (1 - الخطر/25))
-- القرار: قاعدة إلزامية أولاً (الأداء < 0.85 = مراجعة/تدخل مهما كانت الدرجة)، ثم عتبات الدرجة.
USE PMO_Analytics;
GO

CREATE OR ALTER VIEW dbo.vw_portfolio_priority AS
SELECT t.project_id, t.project_code, t.project_name, t.strategic_score, t.perf_index, t.avg_open_risk, t.priority_score,
       CASE WHEN t.perf_index < 0.85 THEN N'مراجعة / تدخل'
            WHEN t.priority_score >= 75 THEN N'تعزيز'
            WHEN t.priority_score >= 60 THEN N'استمرار مع متابعة'
            ELSE N'مراجعة / تدخل' END AS decision,
       CASE WHEN t.perf_index < 0.85 THEN N'قاعدة إلزامية: الأداء أحمر'
            WHEN t.priority_score >= 75 THEN N'درجة عالية'
            WHEN t.priority_score >= 60 THEN N'درجة متوسطة'
            ELSE N'درجة منخفضة' END AS decision_reason
FROM (SELECT p.project_id, p.project_code, p.project_name, p.strategic_score,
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
      WHERE p.status = N'جارٍ') t;
GO

SELECT * FROM dbo.vw_portfolio_priority ORDER BY priority_score DESC;

SELECT decision, COUNT(*) AS projects FROM dbo.vw_portfolio_priority GROUP BY decision;
