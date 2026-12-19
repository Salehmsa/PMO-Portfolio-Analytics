"""
load_to_sql.py  -  تحميل ملفات output/*.csv كما هي (بما فيها الأخطاء) إلى SQL Server
الهدف: قاعدة PMO_Analytics، مخطط raw (بيانات خام بلا تنظيف). التنظيف يكون في المرحلة التالية.
الاستخدام:  python load_to_sql.py            (أو:  python load_to_sql.py --dry  لفحص الملفات فقط)
"""
import sys
from pathlib import Path

import pandas as pd

DB = "PMO_Analytics"
OUT = Path("output")
SERVERS = [r"localhost", r".\SQLEXPRESS", r"(localdb)\MSSQLLocalDB"]   # يجرّبها بالترتيب
# لتحديد الخادم يدوياً:  python load_to_sql.py --server "اسم_الخادم"

# الجدول -> (العمود، نوع SQL) بنفس ترتيب أعمدة ملف CSV
SCHEMA = {
    "dim_date": [("date_key", "INT"), ("full_date", "DATE"), ("year", "INT"), ("quarter", "INT"), ("month_num", "INT"),
                 ("month_name_ar", "NVARCHAR(20)"), ("month_name_en", "NVARCHAR(20)"), ("is_ramadan", "BIT"),
                 ("is_hajj_season", "BIT"), ("is_month_end", "BIT")],
    "dim_client": [("client_id", "INT"), ("client_name", "NVARCHAR(100)"), ("client_sector", "NVARCHAR(30)"),
                   ("client_size", "NVARCHAR(10)"), ("region", "NVARCHAR(30)"), ("is_government", "BIT")],
    "dim_category": [("category_id", "INT"), ("category_name", "NVARCHAR(60)"), ("typical_change_rate", "DECIMAL(4,2)")],
    "dim_employee": [("employee_id", "INT"), ("employee_name", "NVARCHAR(80)"), ("role", "NVARCHAR(40)"), ("is_pm", "BIT"),
                     ("is_saudi", "BIT"), ("hourly_cost_sar", "DECIMAL(8,2)"), ("monthly_capacity_hours", "INT")],
    "dim_project": [("project_id", "INT"), ("project_code", "NVARCHAR(12)"), ("project_name", "NVARCHAR(150)"),
                    ("category_id", "INT"), ("client_id", "INT"), ("pm_id", "INT"), ("start_date", "DATE"),
                    ("planned_end_date", "DATE"), ("actual_end_date", "DATE"), ("bac_sar", "DECIMAL(14,2)"),
                    ("strategic_score", "INT"), ("vision2030_theme", "NVARCHAR(40)"), ("status", "NVARCHAR(15)")],
    "fact_project_snapshot": [("snapshot_id", "INT"), ("project_id", "INT"), ("date_key", "INT"),
                              ("planned_pct", "DECIMAL(6,2)"), ("actual_pct", "DECIMAL(6,2)"), ("pv_sar", "DECIMAL(16,2)"),
                              ("ev_sar", "DECIMAL(16,2)"), ("ac_sar", "DECIMAL(16,2)"), ("cpi", "DECIMAL(7,3)"),
                              ("spi", "DECIMAL(7,3)"), ("eac_sar", "DECIMAL(18,2)"), ("rag_status", "NVARCHAR(10)"),
                              ("client_satisfaction", "DECIMAL(3,1)"), ("team_size", "INT")],
    "fact_milestone": [("milestone_id", "INT"), ("project_id", "INT"), ("milestone_name", "NVARCHAR(80)"),
                       ("planned_date", "DATE"), ("actual_date", "DATE"), ("delay_days", "INT"), ("is_critical", "BIT")],
    "fact_risk": [("risk_id", "INT"), ("project_id", "INT"), ("owner_id", "INT"), ("risk_category", "NVARCHAR(30)"),
                  ("root_cause", "NVARCHAR(60)"), ("probability", "INT"), ("impact", "INT"), ("risk_score", "INT"),
                  ("identified_date", "DATE"), ("closed_date", "DATE"), ("status", "NVARCHAR(15)"),
                  ("exposure_sar", "DECIMAL(16,2)")],
    "fact_timesheet": [("timesheet_id", "INT"), ("employee_id", "INT"), ("project_id", "INT"), ("date_key", "INT"),
                       ("hours_logged", "DECIMAL(6,1)"), ("overtime_hours", "DECIMAL(6,1)"), ("cost_sar", "DECIMAL(12,2)")],
    "fact_change_request": [("cr_id", "INT"), ("project_id", "INT"), ("request_date", "DATE"), ("decision_date", "DATE"),
                            ("change_type", "NVARCHAR(20)"), ("requested_by", "NVARCHAR(20)"),
                            ("cost_impact_sar", "DECIMAL(14,2)"), ("schedule_impact_days", "INT"), ("decision", "NVARCHAR(10)")],
    "fact_quality": [("quality_id", "INT"), ("project_id", "INT"), ("deliverable_name", "NVARCHAR(80)"),
                     ("delivered_date", "DATE"), ("accepted_first_time", "BIT"), ("rework_hours", "DECIMAL(6,1)"),
                     ("defects_found", "INT"), ("defect_severity", "NVARCHAR(10)")],
}


def read_csv(name):
    """يقرأ CSV ويجهّز القيم: الأعمدة الصحيحة INT/BIT تصبح Int64 (تقبل الفراغ)."""
    df = pd.read_csv(OUT / f"{name}.csv")
    cols = [c for c, _ in SCHEMA[name]]
    if list(df.columns) != cols:
        sys.exit(f"[خطأ] أعمدة {name} لا تطابق التعريف:\n  CSV: {list(df.columns)}\n  SQL: {cols}")
    for c, t in SCHEMA[name]:
        if t in ("INT", "BIT"):
            df[c] = pd.to_numeric(df[c], errors="coerce").round().astype("Int64")
    return df


def main(dry):
    frames = {n: read_csv(n) for n in SCHEMA}
    print("[ok] قُرئت", len(frames), "ملفات CSV وتطابقت أعمدتها مع التعريف")
    for n, d in frames.items():
        print(f"   {n}: {len(d)} صف")
    if dry:
        return

    import pyodbc
    drivers = [d for d in pyodbc.drivers() if "SQL Server" in d]
    if not drivers:
        sys.exit("[خطأ] لا يوجد تعريف ODBC لـ SQL Server. ثبّت: ODBC Driver 18 for SQL Server")
    modern = [d for d in drivers if "ODBC Driver" in d]
    driver = sorted(modern)[-1] if modern else sorted(drivers)[-1]   # نفضّل ODBC Driver 17/18
    if not modern:
        print("تنبيه: التعريف القديم 'SQL Server' قد لا يدعم أنواع DATE جيداً. يُفضّل تثبيت ODBC Driver 18.")
    print("تعريف ODBC:", driver)

    servers = SERVERS
    if "--server" in sys.argv:
        servers = [sys.argv[sys.argv.index("--server") + 1]]
    conn = None
    for srv in servers:
        try:
            cs = f"DRIVER={{{driver}}};SERVER={srv};DATABASE=master;Trusted_Connection=yes;TrustServerCertificate=yes;"
            conn = pyodbc.connect(cs, autocommit=True, timeout=5)
            print("اتصال ناجح بالخادم:", srv)
            break
        except pyodbc.Error as e:
            print(f"   فشل {srv}: {str(e)[:160]}")
    if conn is None:
        sys.exit("[خطأ] لم أستطع الاتصال. أرسل لي اسم الخادم الظاهر في SSMS عند الدخول.")

    cur = conn.cursor()
    cur.execute(f"IF DB_ID('{DB}') IS NULL CREATE DATABASE {DB} COLLATE Arabic_100_CI_AS")
    cur.execute(f"USE {DB}")
    cur.execute("IF SCHEMA_ID('raw') IS NULL EXEC('CREATE SCHEMA raw')")
    cur.fast_executemany = True

    for name, cols in SCHEMA.items():
        ddl = ", ".join(f"[{c}] {t} NULL" for c, t in cols)
        cur.execute(f"IF OBJECT_ID('raw.{name}') IS NOT NULL DROP TABLE raw.{name}")
        cur.execute(f"CREATE TABLE raw.{name} ({ddl})")
        obj = frames[name].astype(object).where(frames[name].notna(), None)
        rows = list(obj.itertuples(index=False, name=None))
        ph = ",".join("?" * len(cols))
        cur.executemany(f"INSERT INTO raw.{name} VALUES ({ph})", rows)
        print(f"[ok] raw.{name}: {len(rows)} صف")

    print("\n--- تحقق: عدد الصفوف في SQL مقابل CSV ---")
    bad = 0
    for name, d in frames.items():
        n = cur.execute(f"SELECT COUNT(*) FROM raw.{name}").fetchone()[0]
        flag = "✓" if n == len(d) else "✗"
        bad += n != len(d)
        print(f" {flag} raw.{name}: SQL={n} | CSV={len(d)}")
    print("\nالنتيجة:", "كل الجداول مطابقة" if bad == 0 else f"{bad} جدول غير مطابق")


if __name__ == "__main__":
    main("--dry" in sys.argv)
