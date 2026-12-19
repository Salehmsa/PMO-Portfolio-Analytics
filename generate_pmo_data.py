"""
generate_pmo_data.py  -  PMO Portfolio Analytics (synthetic data)
الجزء 1: الإعدادات + جداول الأبعاد (dim_date, dim_client, dim_category, dim_employee)
كل البيانات اصطناعية بالكامل.
"""
import random
from pathlib import Path

import numpy as np
import pandas as pd

# ------------------------------------------------------------------
# 0) الإعدادات العامة
# ------------------------------------------------------------------
SEED = 2026
random.seed(SEED)
rng = np.random.default_rng(SEED)

OUT = Path("output")
OUT.mkdir(exist_ok=True)

DATE_START = "2023-01-01"
DATE_END = "2026-12-31"

# فترات رمضان وموسم الحج (تقريبية، للمحاكاة فقط)
RAMADAN = [("2024-03-11", "2024-04-09"), ("2025-03-01", "2025-03-29"), ("2026-02-18", "2026-03-19")]
HAJJ = [("2024-06-14", "2024-06-19"), ("2025-06-04", "2025-06-09"), ("2026-05-25", "2026-05-30")]


def in_periods(d, periods):
    """هل التاريخ d داخل أي فترة من الفترات؟"""
    return any(pd.Timestamp(a) <= d <= pd.Timestamp(b) for a, b in periods)


def save(df, name):
    # utf-8-sig لتظهر العربية سليمة في Excel وSSMS
    df.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8-sig")
    print(f"[ok] {name}: {len(df)} صف، {df.shape[1]} عمود")


# ------------------------------------------------------------------
# 1) dim_date
# ------------------------------------------------------------------
days = pd.date_range(DATE_START, DATE_END, freq="D")
AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
             "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]

dim_date = pd.DataFrame({
    "date_key": days.strftime("%Y%m%d").astype(int),
    "full_date": days.date,
    "year": days.year,
    "quarter": days.quarter,
    "month_num": days.month,
    "month_name_ar": [AR_MONTHS[m - 1] for m in days.month],
    "month_name_en": days.strftime("%B"),
    "is_ramadan": [int(in_periods(d, RAMADAN)) for d in days],
    "is_hajj_season": [int(in_periods(d, HAJJ)) for d in days],
    "is_month_end": days.is_month_end.astype(int),
})
save(dim_date, "dim_date")

# ------------------------------------------------------------------
# 2) dim_client  (12 عميلاً وهمياً بالكامل)
# ------------------------------------------------------------------
clients = [
    # (الاسم, القطاع, الحجم, المنطقة, حكومي؟)
    ("الهيئة الوطنية للخدمات الرقمية", "حكومي", "كبير", "الرياض", 1),
    ("وزارة الخدمات المجتمعية", "حكومي", "كبير", "الرياض", 1),
    ("الهيئة العامة للمرافق", "حكومي", "متوسط", "جدة", 1),
    ("مجموعة الرعاية الصحية المتكاملة", "صحي", "كبير", "الرياض", 0),
    ("مستشفيات الأفق التخصصية", "صحي", "متوسط", "الدمام", 0),
    ("بنك الواحة", "مالي", "كبير", "الرياض", 0),
    ("شركة تأمين الأمان", "مالي", "متوسط", "جدة", 0),
    ("شركة الطاقة المتجددة الوطنية", "طاقة", "كبير", "الدمام", 0),
    ("شركة المنارة للبترول", "طاقة", "كبير", "الدمام", 0),
    ("شركة الاتصالات المتحدة", "اتصالات", "كبير", "الرياض", 0),
    ("جامعة الريادة", "تعليم", "متوسط", "الرياض", 1),
    ("معهد التقنية التطبيقية", "تعليم", "متوسط", "جدة", 1),
]
dim_client = pd.DataFrame(clients, columns=["client_name", "client_sector", "client_size", "region", "is_government"])
dim_client.insert(0, "client_id", range(1, len(dim_client) + 1))
save(dim_client, "dim_client")

# ------------------------------------------------------------------
# 3) dim_category  (6 فئات تقنية)
# ------------------------------------------------------------------
cats = [
    ("مراكز البيانات والبنية التحتية", 0.15),
    ("الحوسبة السحابية والترحيل", 0.25),
    ("الأنظمة المؤسسية (ERP/CRM)", 0.45),
    ("الأمن السيبراني", 0.10),
    ("التحول الرقمي والتطبيقات", 0.30),
    ("البيانات والذكاء الاصطناعي", 0.20),
]
dim_category = pd.DataFrame(cats, columns=["category_name", "typical_change_rate"])
dim_category.insert(0, "category_id", range(1, len(dim_category) + 1))
save(dim_category, "dim_category")

# ------------------------------------------------------------------
# 4) dim_employee  (45 موظفاً: 8 مديري مشاريع + 37 فريق)
# ------------------------------------------------------------------
FIRST = ["محمد", "عبدالله", "فهد", "سعد", "خالد", "سلطان", "ناصر", "تركي", "بدر", "ماجد",
         "يوسف", "إبراهيم", "عمر", "أحمد", "راكان", "منصور", "نواف", "فيصل", "سامي", "هاني",
         "طارق", "وليد", "زياد", "أنس", "ياسر"]
LAST = ["العتيبي", "القحطاني", "الدوسري", "الغامدي", "الشهري", "الحربي", "المطيري", "الزهراني",
        "السبيعي", "العنزي", "الشمري", "البلوي", "الخالدي", "المالكي", "الجهني", "الراشد",
        "السالم", "البراك", "التميمي", "الحارثي"]

# (الدور, العدد, تكلفة الساعة الدنيا, العليا)
roles = [
    ("مدير مشروع", 8, 280, 380),
    ("محلل أعمال", 5, 170, 240),
    ("مهندس بنية تحتية", 6, 190, 260),
    ("مهندس سحابة", 6, 230, 320),
    ("محلل أمن", 5, 240, 330),
    ("مطور", 7, 180, 270),
    ("مهندس بيانات", 4, 220, 300),
    ("ضمان جودة", 4, 150, 210),
]

rows, used = [], set()
for role, n, lo, hi in roles:
    for _ in range(n):
        while True:  # نضمن عدم تكرار الاسم
            name = f"{random.choice(FIRST)} {random.choice(LAST)}"
            if name not in used:
                used.add(name)
                break
        rows.append({
            "employee_name": name,
            "role": role,
            "is_pm": int(role == "مدير مشروع"),
            "is_saudi": int(rng.random() < 0.55),
            "hourly_cost_sar": round(float(rng.uniform(lo, hi)), 2),
            "monthly_capacity_hours": 160,
        })
dim_employee = pd.DataFrame(rows)
dim_employee.insert(0, "employee_id", range(1, len(dim_employee) + 1))
save(dim_employee, "dim_employee")

# ------------------------------------------------------------------
# 5) dim_project  (60 مشروعاً)  +  project_params (معاملات داخلية للمولّد)
# ------------------------------------------------------------------
AS_OF = pd.Timestamp("2026-11-30")      # تاريخ "اليوم" في عالم البيانات
N_TROUBLED = 11                          # حوالي 18% من 60

# عدد المشاريع لكل فئة، ونطاق (أدنى مدة، أقصى مدة بالأشهر، أدنى ميزانية، أقصى ميزانية بالمليون)
cat_counts = {1: 8, 2: 12, 3: 11, 4: 9, 5: 12, 6: 8}
cat_spec = {1: (6, 24, 5, 80), 2: (4, 14, 1, 25), 3: (6, 18, 1, 30),
            4: (3, 12, 0.5, 15), 5: (4, 14, 0.5, 20), 6: (3, 12, 0.5, 12)}
templates = {
    1: ["تجهيز مركز بيانات", "ترقية شبكة مركز البيانات", "بنية تحتية للتعافي من الكوارث", "تحديث أنظمة التبريد والطاقة"],
    2: ["ترحيل الأنظمة إلى السحابة", "بنية سحابية هجينة", "تحديث التطبيقات للسحابة", "منصة حاويات سحابية"],
    3: ["تطبيق نظام موارد مؤسسية", "تطبيق نظام إدارة علاقات العملاء", "ترقية نظام الموارد البشرية", "أتمتة دورة المشتريات"],
    4: ["مركز عمليات أمنية", "الامتثال لضوابط الأمن السيبراني", "إدارة الهويات والصلاحيات", "اختبار الاختراق وتقييم الثغرات"],
    5: ["بوابة الخدمات الإلكترونية", "تطبيق جوال للخدمات", "أتمتة الإجراءات الداخلية", "منصة التحول الرقمي"],
    6: ["منصة بيانات مؤسسية", "لوحات تنفيذية للقيادة", "نموذج تنبؤي للطلب", "حوكمة البيانات"],
}
theme_by_cat = {1: ["الاقتصاد الرقمي", "البنية التحتية الرقمية"], 2: ["التحول الرقمي", "الاقتصاد الرقمي"],
                3: ["كفاءة الأداء المؤسسي", "التحول الرقمي"], 4: ["الأمن السيبراني الوطني", "التحول الرقمي"],
                5: ["التحول الرقمي", "جودة الحياة"], 6: ["الاقتصاد الرقمي", "جودة الحياة"]}

start_pool = pd.date_range("2023-10-01", "2026-06-01", freq="MS")
# أوزان تميل للبدايات الأحدث: تجعل المحفظة تحوي عدداً واقعياً من المشاريع الجارية
start_w = np.linspace(1, 10, len(start_pool)) ** 2
start_w = start_w / start_w.sum()
raw = []
for cid, n in cat_counts.items():
    dmin, dmax, bmin, bmax = cat_spec[cid]
    for _ in range(n):
        dur = int(rng.integers(dmin, dmax + 1))
        frac = rng.beta(1.2, 3.0)                       # توزيع منحرف: معظم المشاريع صغيرة
        bac = bmin * (bmax / bmin) ** frac * 1_000_000   # مقياس لوغاريتمي
        raw.append({"category_id": cid, "dur_m": dur, "bac_sar": round(bac, -4),
                    "start_date": rng.choice(start_pool, p=start_w)})
df = pd.DataFrame(raw)
df["start_date"] = pd.to_datetime(df["start_date"])
df = df.sort_values("start_date").reset_index(drop=True)
df.insert(0, "project_id", range(1, len(df) + 1))
df["project_code"] = df.project_id.map(lambda i: f"PRJ-{i:03d}")

# العميل: العملاء الحكوميون أكثر حظاً
w = np.where(dim_client.is_government == 1, 1.6, 1.0)
df["client_id"] = rng.choice(dim_client.client_id, size=len(df), p=w / w.sum())

# مدير المشروع: توزيع متوازن على 8 مديرين
pm_ids = dim_employee.loc[dim_employee.is_pm == 1, "employee_id"].to_numpy()
cycle = np.tile(pm_ids, len(df) // len(pm_ids) + 1)[:len(df)]
df["pm_id"] = rng.permutation(cycle)

# اسم المشروع (فريد)
client_name = dim_client.set_index("client_id").client_name
seen, names = {}, []
for cid, cl in zip(df.category_id, df.client_id):
    base = f"{random.choice(templates[cid])} - {client_name[cl]}"
    seen[base] = seen.get(base, 0) + 1
    names.append(base if seen[base] == 1 else f"{base} (المرحلة {seen[base]})")
df["project_name"] = names

df["planned_end_date"] = df.start_date + pd.to_timedelta((df.dur_m * 30.44).round(), unit="D")

# المشاريع المتعثرة: الأكبر والأطول والأنظمة المؤسسية/السحابة أرجح، بشرط أن تكون بدأت مبكراً
eligible = df.start_date <= pd.Timestamp("2026-03-01")
score = (df.bac_sar.rank(pct=True) + df.dur_m.rank(pct=True)
         + 0.3 * df.category_id.isin([2, 3]) + rng.normal(0, 0.35, len(df)))
score[~eligible] = -9
df["is_troubled"] = 0
# 3 مشاريع متعثرة حديثة (تبقى جارية فتظهر في اللوحة كمخاطر حالية) + البقية من كل المحفظة
recent = ((df.start_date >= pd.Timestamp("2025-12-01")) & (df.start_date <= pd.Timestamp("2026-04-01"))
          & (df.planned_end_date >= pd.Timestamp("2027-01-01")))
recent_pick = score[recent].nlargest(3).index
rest_pick = score.drop(recent_pick).nlargest(N_TROUBLED - 3).index
df.loc[recent_pick.union(rest_pick), "is_troubled"] = 1

# معاملات التأخر والتكلفة (داخلية)
t = df.is_troubled == 1
df["delay_factor"] = np.where(t, rng.uniform(0.25, 0.60, len(df)),
                              np.clip(rng.normal(0.03, 0.07, len(df)), -0.05, 0.22))
df["cost_factor"] = np.where(t, rng.uniform(1.15, 1.45, len(df)),
                             np.clip(rng.normal(1.01, 0.05, len(df)), 0.93, 1.16))

# التواريخ والحالة
df["planned_end_date"] = df.start_date + pd.to_timedelta((df.dur_m * 30.44).round(), unit="D")
actual_end = df.start_date + pd.to_timedelta((df.dur_m * (1 + df.delay_factor) * 30.44).round(), unit="D")
done = actual_end <= AS_OF
df["status"] = np.where(done, "مكتمل", "جارٍ")
df["actual_end_date"] = actual_end.where(done)

# متوقف/ملغى: من المتعثرة الجارية فقط (حتى 3 مشاريع)
df["stop_date"] = pd.NaT
cand = df[(df.is_troubled == 1) & (df.status == "جارٍ") & (df.start_date <= pd.Timestamp("2025-12-01"))].index.to_list()
random.shuffle(cand)
for k, idx in enumerate(cand[:3]):
    df.loc[idx, "status"] = "متوقف" if k < 2 else "ملغى"
    df.loc[idx, "stop_date"] = AS_OF - pd.DateOffset(months=int(rng.integers(1, 4)))

# القيمة الاستراتيجية ومحور الرؤية
sector = df.client_id.map(dim_client.set_index("client_id").client_sector)
gov = df.client_id.map(dim_client.set_index("client_id").is_government)
df["strategic_score"] = np.clip(np.round(rng.normal(6, 1.6, len(df)) + gov), 3, 10).astype(int)
df["vision2030_theme"] = [
    "الخدمات الصحية" if s == "صحي" else "تنمية القدرات" if s == "تعليم" else random.choice(theme_by_cat[c])
    for s, c in zip(sector, df.category_id)]

dim_project = df[["project_id", "project_code", "project_name", "category_id", "client_id", "pm_id",
                  "start_date", "planned_end_date", "actual_end_date", "bac_sar",
                  "strategic_score", "vision2030_theme", "status"]].copy()
for c in ["start_date", "planned_end_date", "actual_end_date"]:
    dim_project[c] = dim_project[c].dt.date
save(dim_project, "dim_project")

# معاملات داخلية: تُستخدم في المولّد فقط ولا تدخل SQL أو Power BI
project_params = df[["project_id", "is_troubled", "delay_factor", "cost_factor", "stop_date"]].copy()
project_params["stop_date"] = project_params["stop_date"].dt.date
save(project_params, "project_params")

# ------------------------------------------------------------------
# 6) fact_project_snapshot  (لقطة شهرية لكل مشروع: قلب نموذج EVM)
# ------------------------------------------------------------------
def smooth(x):
    """منحنى S: 3x^2 - 2x^3 يبدأ بطيئاً ثم يتسارع ثم يتباطأ، ويعطي 0 عند 0 و1 عند 1."""
    x = np.clip(x, 0, 1)
    return 3 * x ** 2 - 2 * x ** 3


ram_days = dim_date.groupby(["year", "month_num"]).is_ramadan.sum()   # أيام رمضان في كل شهر
bac_rank = df.bac_sar.rank(pct=True)                                  # ترتيب حجم الميزانية (0-1)

snap_parts = []
for i, p in df.iterrows():
    # أول لقطة: أول نهاية شهر بعد 15 يوماً من البدء. آخر لقطة حسب حالة المشروع
    first = (p.start_date + pd.Timedelta(days=15)) + pd.offsets.MonthEnd(0)
    if p.status in ("متوقف", "ملغى"):
        last_day = p.stop_date
    elif p.status == "مكتمل":
        last_day = p.actual_end_date
    else:
        last_day = AS_OF
    last = min(last_day + pd.offsets.MonthEnd(0), AS_OF)
    months = pd.date_range(first, last, freq="ME")
    if len(months) == 0:
        continue
    n = len(months)

    # --- الجدول الزمني ---
    t = (months - p.start_date).days.to_numpy().astype(float)   # الأيام المنقضية
    Dp = p.dur_m * 30.44                                        # المدة المخططة بالأيام
    d = p.delay_factor
    T = Dp * (1 + d)                                            # المدة الفعلية الإجمالية
    pl = smooth(t / Dp)                                         # الإنجاز المخطط (منحنى S)

    # التأخر يتراكم تدريجياً (أس 2): المشروع يبدأ قريباً من الخطة ثم ينحرف
    lag = d * Dp * np.minimum(1, t / T) ** 2
    act_raw = smooth(np.maximum(0, t - lag) / Dp)

    # ضوضاء، مع تباطؤ في أشهر رمضان، ثم نمنع التراجع (الإنجاز لا ينقص)
    is_ram = np.array([ram_days.get((m.year, m.month), 0) >= 15 for m in months])
    noise = rng.normal(0, 0.012, n) - 0.02 * is_ram
    act = np.maximum.accumulate(np.clip(act_raw * (1 + noise), 0, 1))
    act = np.minimum(act, 0.995)
    if p.status == "مكتمل":
        act[-1] = 1.0                                           # آخر لقطة للمكتمل = 100%
    else:
        act = np.minimum(act, 0.99)

    # --- التكلفة ---
    bac = p.bac_sar
    c = p.cost_factor
    ratio = 1 + (c - 1) * act ** 1.2 + rng.normal(0, 0.012, n)  # AC/EV: يقترب من c عند الإتمام، ويتدرج
    ev = bac * act
    ac = np.maximum.accumulate(ev * np.maximum(ratio, 0.85))
    if p.status == "مكتمل":
        ac[-1] = max(bac * c, ac[-1])
    pv = bac * pl
    cpi = ev / ac
    spi = ev / pv
    eac = bac / cpi
    worst = np.minimum(cpi, spi)
    rag = np.where(worst >= 0.95, "أخضر", np.where(worst >= 0.85, "أصفر", "أحمر"))

    # --- رضا العميل (ربع سنوي فقط) ---
    sat = 4.5 - 4 * np.maximum(0, 1 - spi) - 3 * np.maximum(0, 1 - cpi) + rng.normal(0, 0.25, n)
    sat = np.round(np.clip(sat, 1, 5), 1)
    sat = np.where(months.month.isin([3, 6, 9, 12]), sat, np.nan)

    # --- حجم الفريق: يتصاعد ثم يستقر ثم يتناقص ---
    base = 3 + 22 * bac_rank[i]
    phase = np.interp(np.clip(t / Dp, 0, 1), [0, 0.2, 0.8, 1.0], [0.6, 1, 1, 0.7])
    team = np.clip(np.round(base * phase + rng.normal(0, 1, n)), 3, 25).astype(int)

    snap_parts.append(pd.DataFrame({
        "project_id": p.project_id,
        "date_key": months.strftime("%Y%m%d").astype(int),
        "planned_pct": np.round(pl * 100, 2),
        "actual_pct": np.round(act * 100, 2),
        "pv_sar": np.round(pv, 2), "ev_sar": np.round(ev, 2), "ac_sar": np.round(ac, 2),
        "cpi": np.round(cpi, 3), "spi": np.round(spi, 3), "eac_sar": np.round(eac, 2),
        "rag_status": rag, "client_satisfaction": sat, "team_size": team,
    }))

fact_snapshot = pd.concat(snap_parts, ignore_index=True)
fact_snapshot.insert(0, "snapshot_id", range(1, len(fact_snapshot) + 1))
save(fact_snapshot, "fact_project_snapshot")

# ------------------------------------------------------------------
# 7) fact_milestone  (7 معالم لكل مشروع)
# ------------------------------------------------------------------
MS_NAMES = ["التخطيط", "التحليل", "التصميم", "التنفيذ", "الاختبار", "الإطلاق", "التسليم"]
MS_FRAC = np.array([0.08, 0.20, 0.35, 0.65, 0.85, 0.95, 1.00])   # موقع كل معلم من المدة المخططة
MS_CRITICAL = [0, 0, 0, 1, 1, 1, 1]                                # المسار الحرج: التنفيذ فما بعد

ms_rows = []
for _, p in df.iterrows():
    Dp = p.dur_m * 30.44
    d = p.delay_factor
    T = Dp * (1 + d)
    t_plan = MS_FRAC * Dp
    # الموعد الفعلي: اليوم الذي يبلغ فيه الإنجاز الفعلي ما كان مخططاً (نحل المعادلة بالتكرار)
    t_act = t_plan.copy()
    for _ in range(8):
        t_act = t_plan + d * Dp * np.minimum(1, t_act / T) ** 2
    if p.category_id == 2:                      # ترحيل السحابة: يتأخر في الاختبار وما بعده
        t_act = t_act + np.array([0, 0, 0, 0, 0.08, 0.08, 0.08]) * Dp
    t_act = t_act + rng.normal(0, 0.015 * Dp, len(t_act))
    t_act = np.maximum.accumulate(t_act)
    t_act = t_act + np.arange(len(t_act)) * 0.5   # نضمن تسلسلاً صارماً
    # حد المعلومات المتاحة: آخر يوم يمكن فيه تسجيل إنجاز
    if p.status in ("متوقف", "ملغى"):
        cutoff = p.stop_date
    elif p.status == "مكتمل":
        cutoff = p.actual_end_date
    else:
        cutoff = AS_OF
    for k in range(7):
        planned = p.start_date + pd.Timedelta(days=round(t_plan[k]))
        actual = p.start_date + pd.Timedelta(days=round(t_act[k]))
        if p.status == "مكتمل" and k == 6:
            actual = p.actual_end_date                 # التسليم = تاريخ الإنهاء الفعلي
        if actual > cutoff:
            actual = pd.NaT                            # لم يتحقق بعد
        if pd.notna(actual):
            delay = (actual - planned).days
        elif planned < cutoff:
            delay = (cutoff - planned).days            # معلم متأخر ومفتوح: الأيام حتى الآن
        else:
            delay = np.nan
        ms_rows.append({"project_id": p.project_id, "milestone_name": MS_NAMES[k],
                        "planned_date": planned, "actual_date": actual,
                        "delay_days": delay, "is_critical": MS_CRITICAL[k]})

fact_milestone = pd.DataFrame(ms_rows)
fact_milestone.insert(0, "milestone_id", range(1, len(fact_milestone) + 1))
fm_save = fact_milestone.copy()
for c in ["planned_date", "actual_date"]:
    fm_save[c] = fm_save[c].dt.date
save(fm_save, "fact_milestone")

# ------------------------------------------------------------------
# 8) fact_risk
# ------------------------------------------------------------------
RISK_CATS = ["سلسلة الإمداد", "الموارد", "النطاق", "الفني", "الأمني", "العميل", "الامتثال"]
# أوزان فئة الخطر لكل فئة مشروع (الترتيب كما في RISK_CATS)
cat_risk_w = {1: [0.35, 0.15, 0.05, 0.25, 0.05, 0.05, 0.10], 2: [0.05, 0.20, 0.10, 0.35, 0.10, 0.10, 0.10],
              3: [0.03, 0.20, 0.35, 0.15, 0.04, 0.18, 0.05], 4: [0.03, 0.20, 0.07, 0.20, 0.35, 0.05, 0.10],
              5: [0.03, 0.20, 0.25, 0.20, 0.07, 0.20, 0.05], 6: [0.03, 0.20, 0.15, 0.30, 0.10, 0.12, 0.10]}
# الأسباب الجذرية لكل فئة خطر، بأوزان منحرفة (ينتج منحنى Pareto)
ROOT = {
    "سلسلة الإمداد": ["تأخر توريد المعدات", "نقص المخزون لدى المورد", "تغير أسعار المكونات"],
    "الموارد": ["نقص الكفاءات المتخصصة", "تعارض أولويات الفريق", "استقالة عنصر رئيسي"],
    "النطاق": ["متطلبات غير واضحة", "طلبات تغيير متأخرة", "اتساع النطاق بلا اعتماد"],
    "الفني": ["تعقيد التكامل مع الأنظمة القائمة", "جودة بيانات الترحيل", "أداء النظام تحت الحمل"],
    "الأمني": ["ثغرات مكتشفة متأخراً", "صلاحيات وصول غير محكمة", "عدم اكتمال اختبار الاختراق"],
    "العميل": ["تأخر اعتماد المخرجات", "تغير أصحاب القرار", "ضعف جاهزية فريق العميل"],
    "الامتثال": ["تعارض مع ضوابط تنظيمية", "تأخر الموافقات الرسمية", "متطلبات توطين المحتوى"],
}
ROOT_W = [0.55, 0.30, 0.15]

non_pm_ids = dim_employee.loc[dim_employee.is_pm == 0, "employee_id"].to_numpy()
risk_rows = []
for i, p in df.iterrows():
    n_risk = int(np.clip(2 + round(6 * bac_rank[i]) + (3 if p.is_troubled else 0) + rng.integers(-1, 2), 2, 14))
    if p.status == "مكتمل":
        end_b = p.actual_end_date
    elif p.status in ("متوقف", "ملغى"):
        end_b = p.stop_date
    else:
        end_b = AS_OF
    span = max((end_b - p.start_date).days, 20)
    for _ in range(n_risk):
        cat = rng.choice(RISK_CATS, p=cat_risk_w[p.category_id])
        cause = rng.choice(ROOT[cat], p=ROOT_W)
        mean_p = 3.5 if p.is_troubled else 2.6
        prob = int(np.clip(round(rng.normal(mean_p, 1.0)), 1, 5))
        imp = int(np.clip(round(rng.normal(mean_p + 0.2, 1.0)), 1, 5))
        ident = p.start_date + pd.Timedelta(days=int(rng.integers(3, max(span - 7, 5))))
        owner = p.pm_id if rng.random() < 0.6 else int(rng.choice(non_pm_ids))
        # الحالة: المشاريع المنتهية تُغلق مخاطرها كلها، والجارية يبقى نصفها مفتوحاً
        is_closed = (p.status == "مكتمل") or (rng.random() < 0.45)
        if is_closed:
            closed = ident + pd.Timedelta(days=int(rng.gamma(2.0, 35)) + 5)
            closed = min(closed, end_b)
            if closed <= ident:
                closed = ident + pd.Timedelta(days=1)
            status = "تحقق" if rng.random() < 0.08 + 0.05 * prob else "مُغلق"
        else:
            closed = pd.NaT
            status = "مُخفَّف" if rng.random() < 0.3 else "مفتوح"
        exposure = (prob / 5) * (imp / 5) * 0.06 * p.bac_sar
        risk_rows.append({"project_id": p.project_id, "owner_id": owner, "risk_category": cat,
                          "root_cause": cause, "probability": prob, "impact": imp,
                          "risk_score": prob * imp, "identified_date": ident, "closed_date": closed,
                          "status": status, "exposure_sar": round(exposure, 2)})

fact_risk = pd.DataFrame(risk_rows)
fact_risk.insert(0, "risk_id", range(1, len(fact_risk) + 1))
fr_save = fact_risk.copy()
for c in ["identified_date", "closed_date"]:
    fr_save[c] = fr_save[c].dt.date
save(fr_save, "fact_risk")

# ------------------------------------------------------------------
# 9) fact_timesheet  (موظف × مشروع × شهر)
# ------------------------------------------------------------------
NON_PM_CAPACITY = 37 * 160         # السعة الشهرية للفريق غير مديري المشاريع (ساعة)
TEAM_ROLES = ["محلل أعمال", "مهندس بنية تحتية", "مهندس سحابة", "محلل أمن", "مطور", "مهندس بيانات", "ضمان جودة"]
# توزيع أدوار الفريق لكل فئة مشروع (بنفس ترتيب TEAM_ROLES)
role_mix = {1: [0.08, 0.45, 0.10, 0.10, 0.04, 0.03, 0.20], 2: [0.08, 0.15, 0.40, 0.10, 0.12, 0.05, 0.10],
            3: [0.25, 0.04, 0.06, 0.04, 0.35, 0.06, 0.20], 4: [0.08, 0.12, 0.10, 0.50, 0.05, 0.03, 0.12],
            5: [0.22, 0.03, 0.08, 0.05, 0.40, 0.07, 0.15], 6: [0.15, 0.03, 0.07, 0.04, 0.12, 0.45, 0.14]}
emp_by_role = {r: dim_employee[dim_employee.role == r].employee_id.to_list() for r in TEAM_ROLES}
cost_of = dim_employee.set_index("employee_id").hourly_cost_sar
cat_of = df.set_index("project_id").category_id
pm_of = df.set_index("project_id").pm_id
hajj_days = dim_date.groupby(["year", "month_num"]).is_hajj_season.sum()

snap = fact_snapshot[["project_id", "date_key", "team_size"]].copy()
snap["month_end"] = pd.to_datetime(snap.date_key.astype(str))
ts_rows = []
for month_end, grp in snap.groupby("month_end"):
    # عامل الموسمية: رمضان وموسم الحج يخفضان الساعات
    season = 1.0
    if ram_days.get((month_end.year, month_end.month), 0) >= 15:
        season = 0.88
    elif hajj_days.get((month_end.year, month_end.month), 0) >= 3:
        season = 0.95
    month_load = {e: 0.0 for e in dim_employee.employee_id}
    # حمل الشهر: الطلب الكلي يُضبط على السعة الفعلية (متوسط 92% مع تذبذب)، فلا يتجاوز المنطق
    n_slots = int((grp.team_size - 1).sum())
    target = float(np.clip(rng.normal(0.92, 0.10), 0.70, 1.15))
    LOAD = min(0.9, target * NON_PM_CAPACITY / (n_slots * 160)) if n_slots else 0.5
    rows_m = {}
    for _, r in grp.sample(frac=1, random_state=int(month_end.strftime("%Y%m"))).iterrows():
        pid, n = r.project_id, int(r.team_size) - 1                  # واحد منهم مدير المشروع
        for _ in range(n):
            role = rng.choice(TEAM_ROLES, p=role_mix[cat_of[pid]])
            pool = emp_by_role[role]
            emp = min(pool, key=lambda e: (month_load[e], rng.random()))   # الأقل حملاً أولاً
            h = 160 * LOAD * season * rng.normal(1, 0.12)
            h = min(h, 216 - month_load[emp])          # سقف واقعي: لا يتجاوز الموظف 135% من سعته
            if h < 4:
                continue                                # لا طاقة متاحة: الطلب غير مغطى
            month_load[emp] += h
            rows_m[(emp, pid)] = rows_m.get((emp, pid), 0) + h
        # مدير المشروع: 25-45 ساعة شهرياً لكل مشروع
        pm = pm_of[pid]
        h = rng.uniform(25, 45) * season
        month_load[pm] += h
        rows_m[(pm, pid)] = rows_m.get((pm, pid), 0) + h
    for (emp, pid), h in rows_m.items():
        total = month_load[emp]
        ot = max(0.0, total - 160) * (h / total)                    # الساعات الإضافية موزعة بنسبة الساعات
        ot = min(ot, 40.0, h)
        ts_rows.append({"employee_id": emp, "project_id": pid, "date_key": int(month_end.strftime("%Y%m%d")),
                        "hours_logged": round(h, 1), "overtime_hours": round(ot, 1),
                        "cost_sar": round(h * cost_of[emp], 2)})

fact_timesheet = pd.DataFrame(ts_rows)
fact_timesheet.insert(0, "timesheet_id", range(1, len(fact_timesheet) + 1))
save(fact_timesheet, "fact_timesheet")

# ------------------------------------------------------------------
# 10) fact_change_request
# ------------------------------------------------------------------
cat_change_rate = dim_category.set_index("category_id").typical_change_rate
cr_rows = []
for _, p in df.iterrows():
    cutoff = (p.actual_end_date if p.status == "مكتمل" else p.stop_date if p.status in ("متوقف", "ملغى") else AS_OF)
    lam = cat_change_rate[p.category_id] * p.dur_m * 0.6 + (2 if p.is_troubled else 0)
    for _ in range(int(rng.poisson(lam))):
        span = max((cutoff - p.start_date).days, 20)
        req = p.start_date + pd.Timedelta(days=int(rng.integers(10, max(span - 5, 12))))
        ctype = rng.choice(["نطاق", "جدول", "ميزانية", "فني"], p=[0.40, 0.20, 0.20, 0.20])
        by = rng.choice(["العميل", "الفريق الداخلي"], p=[0.65, 0.35])
        dec_date = req + pd.Timedelta(days=int(rng.integers(5, 31)))
        if dec_date > cutoff or dec_date > AS_OF:
            decision, dec_date = "معلق", pd.NaT
        else:
            decision = rng.choice(["معتمد", "مرفوض"], p=[0.75, 0.25])
        scale = 1.5 if ctype == "نطاق" else 1.0
        cr_rows.append({"project_id": p.project_id, "request_date": req, "decision_date": dec_date,
                        "change_type": ctype, "requested_by": by,
                        "cost_impact_sar": round(p.bac_sar * rng.uniform(0.005, 0.04) * scale, -2),
                        "schedule_impact_days": int(rng.integers(3, 31) * scale), "decision": decision})
fact_cr = pd.DataFrame(cr_rows)
fact_cr.insert(0, "cr_id", range(1, len(fact_cr) + 1))
fc_save = fact_cr.copy()
for c in ["request_date", "decision_date"]:
    fc_save[c] = fc_save[c].dt.date
save(fc_save, "fact_change_request")

# ------------------------------------------------------------------
# 11) fact_quality  (تسليمات المشروع)
# ------------------------------------------------------------------
DELIV = ["وثيقة المتطلبات", "التصميم المعماري", "الإصدار التجريبي", "تقرير اختبار القبول",
         "دليل المستخدم", "خطة التشغيل", "وثيقة التسليم النهائي"]
q_rows = []
for i, p in df.iterrows():
    cutoff = (p.actual_end_date if p.status == "مكتمل" else p.stop_date if p.status in ("متوقف", "ملغى") else AS_OF)
    n_del = int(np.clip(3 + round(3 * bac_rank[i]), 3, 6))
    p_accept = float(np.clip(0.85 - 0.30 * p.is_troubled - 0.05 * (p.category_id == 3) + rng.normal(0, 0.03), 0.3, 0.95))
    for name in DELIV[:n_del]:
        lo = p.start_date + pd.Timedelta(days=int(0.3 * p.dur_m * 30.44))
        if lo >= cutoff:
            continue
        dlv = lo + pd.Timedelta(days=int(rng.integers(0, max((cutoff - lo).days, 1))))
        ok = rng.random() < p_accept
        rework = 0.0 if ok else round(float(rng.gamma(2.0, 25) * (bac_rank[i] + 0.5)), 1)
        defects = int(rng.poisson(1.2 if ok else 6))
        sev = rng.choice(["حرج", "عالٍ", "متوسط", "منخفض"], p=[0.08, 0.22, 0.40, 0.30]) if defects > 0 else None
        q_rows.append({"project_id": p.project_id, "deliverable_name": name, "delivered_date": dlv,
                       "accepted_first_time": int(ok), "rework_hours": rework,
                       "defects_found": defects, "defect_severity": sev})
fact_quality = pd.DataFrame(q_rows)
fact_quality.insert(0, "quality_id", range(1, len(fact_quality) + 1))
fq_save = fact_quality.copy()
fq_save["delivered_date"] = fq_save["delivered_date"].dt.date
save(fq_save, "fact_quality")

# ------------------------------------------------------------------
# 12) الأخطاء المزروعة  (للتدريب على التنظيف)
#     النسخة النظيفة تُحفظ في output_clean، والمتسخة في output، وسجل الأخطاء في errors_log.csv
# ------------------------------------------------------------------
import shutil

CLEAN = Path("output_clean")
if CLEAN.exists():
    shutil.rmtree(CLEAN)
shutil.copytree(OUT, CLEAN)

err = []


def log(table, key, col, etype, orig, new):
    err.append({"table": table, "row_key": key, "column": col, "error_type": etype,
                "original_value": orig, "injected_value": new})


def load(name):
    return pd.read_csv(CLEAN / f"{name}.csv")


def dump(frame, name):
    frame.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8-sig")


def pick(frame, share, mask=None):
    """يختار نسبة share من صفوف الإطار (مع حد أدنى صف واحد) دون تكرار."""
    pool = frame.index if mask is None else frame.index[mask]
    return rng.choice(pool, size=max(1, round(len(frame) * share)), replace=False)


# 1) fact_project_snapshot: ac_sar فارغة (2%) + actual_pct خارج النطاق (0.5%)
d = load("fact_project_snapshot")
for i in pick(d, 0.02):
    log("fact_project_snapshot", d.at[i, "snapshot_id"], "ac_sar", "قيمة فارغة", d.at[i, "ac_sar"], "")
    d.at[i, "ac_sar"] = np.nan
for i in pick(d, 0.005):
    bad = round(float(rng.uniform(105, 130)), 2) if rng.random() < 0.6 else round(-float(rng.uniform(1, 10)), 2)
    log("fact_project_snapshot", d.at[i, "snapshot_id"], "actual_pct", "قيمة خارج النطاق", d.at[i, "actual_pct"], bad)
    d.at[i, "actual_pct"] = bad
dump(d, "fact_project_snapshot")

# 2) fact_timesheet: صفوف مكررة (1.5%) + ساعات شاذة (0.5%)
d = load("fact_timesheet")
dup_idx = pick(d, 0.015)
dups = d.loc[dup_idx].copy()
next_id = int(d.timesheet_id.max()) + 1
dups["timesheet_id"] = range(next_id, next_id + len(dups))
for old, new in zip(d.loc[dup_idx, "timesheet_id"], dups["timesheet_id"]):
    log("fact_timesheet", new, "(الصف كاملاً)", "صف مكرر", f"نسخة من timesheet_id={old}", "")
out_idx = pick(d, 0.005, mask=~d.index.isin(dup_idx))
for i in out_idx:
    bad = round(float(rng.uniform(300, 480)), 1)
    log("fact_timesheet", d.at[i, "timesheet_id"], "hours_logged", "قيمة شاذة", d.at[i, "hours_logged"], bad)
    d.at[i, "hours_logged"] = bad
d = pd.concat([d, dups], ignore_index=True).sample(frac=1, random_state=SEED).reset_index(drop=True)
dump(d, "fact_timesheet")

# 3) fact_milestone: actual_date قبل بداية المشروع (1%)
d = load("fact_milestone")
start_of = dim_project.set_index("project_id").start_date.astype(str)
for i in pick(d, 0.01, mask=d.actual_date.notna()):
    st = pd.Timestamp(start_of[d.at[i, "project_id"]])
    bad = (st - pd.Timedelta(days=int(rng.integers(30, 91)))).date().isoformat()
    log("fact_milestone", d.at[i, "milestone_id"], "actual_date", "تاريخ قبل بداية المشروع", d.at[i, "actual_date"], bad)
    d.at[i, "actual_date"] = bad
dump(d, "fact_milestone")

# 4) fact_risk: تهجئات وحالات حروف غير متسقة (3%)
d = load("fact_risk")
VARIANTS = {
    "status": {"مُغلق": ["مغلق", "مُغلق "], "مفتوح": ["مفتوح ", "مفتوح  "], "مُخفَّف": ["مخفف", "مُخفف"], "تحقق": ["تحقّق", " تحقق"]},
    "risk_category": {"الفني": ["الفنى", "الفني "], "الأمني": ["الامني", "الأمني "], "سلسلة الإمداد": ["سلسله الامداد", "سلسلة الامداد"],
                      "الامتثال": ["الامتثال "], "الموارد": ["الموارد "], "النطاق": ["النطاق "], "العميل": ["العميل "]},
}
for i in pick(d, 0.03):
    col = "status" if rng.random() < 0.5 else "risk_category"
    orig = d.at[i, col]
    new = random.choice(VARIANTS[col][orig])
    log("fact_risk", d.at[i, "risk_id"], col, "تهجئة/مسافة غير متسقة", orig, new)
    d.at[i, col] = new
dump(d, "fact_risk")

# 5) dim_client: مسافات وصيغ مختلفة للقطاع نفسه
d = load("dim_client")
a, b = rng.choice(d.index[d.client_sector.str.endswith("ي")], size=2, replace=False)
log("dim_client", d.at[a, "client_id"], "client_sector", "مسافة زائدة", d.at[a, "client_sector"], d.at[a, "client_sector"] + " ")
d.at[a, "client_sector"] = d.at[a, "client_sector"] + " "
log("dim_client", d.at[b, "client_id"], "client_sector", "صيغة مختلفة (ي/ى)", d.at[b, "client_sector"], d.at[b, "client_sector"].replace("ي", "ى"))
d.at[b, "client_sector"] = d.at[b, "client_sector"].replace("ي", "ى")
dump(d, "dim_client")

# 6) fact_change_request: decision_date قبل request_date (1%)
d = load("fact_change_request")
for i in pick(d, 0.01, mask=d.decision_date.notna()):
    bad = (pd.Timestamp(d.at[i, "request_date"]) - pd.Timedelta(days=int(rng.integers(3, 21)))).date().isoformat()
    log("fact_change_request", d.at[i, "cr_id"], "decision_date", "قرار قبل الطلب", d.at[i, "decision_date"], bad)
    d.at[i, "decision_date"] = bad
dump(d, "fact_change_request")

errors_log = pd.DataFrame(err)
dump(errors_log, "errors_log")
print("\n--- الأخطاء المزروعة ---")
print(errors_log.groupby(["table", "error_type"]).size().to_string())
print("المجموع:", len(errors_log), "| النسخة النظيفة في المجلد: output_clean")

# ------------------------------------------------------------------
# 13) فحوصات سريعة
# ------------------------------------------------------------------
print("\n--- فحوصات ---")
print("نسبة السعوديين:", round(dim_employee.is_saudi.mean() * 100, 1), "%")
print("عدد مديري المشاريع:", dim_employee.is_pm.sum())
print("أيام رمضان:", dim_date.is_ramadan.sum(), "| أيام الحج:", dim_date.is_hajj_season.sum())
print("نهايات الأشهر:", dim_date.is_month_end.sum())

print("\n--- فحوصات dim_project ---")
print("المشاريع حسب الفئة:\n", dim_project.category_id.value_counts().sort_index().to_string())
print("الحالات:\n", dim_project.status.value_counts().to_string())
print("المتعثرة:", int(df.is_troubled.sum()), "من", len(df))
print("إجمالي الميزانيات (مليون ريال):", round(dim_project.bac_sar.sum() / 1e6, 1))
print("الميزانية (مليون) - الوسيط / الأعلى / الأدنى:",
      round(dim_project.bac_sar.median() / 1e6, 1), round(dim_project.bac_sar.max() / 1e6, 1),
      round(dim_project.bac_sar.min() / 1e6, 1))
print("أول بداية:", dim_project.start_date.min(), "| آخر بداية:", dim_project.start_date.max())

print("\n--- فحوصات fact_project_snapshot ---")
fs = fact_snapshot
print("عدد الصفوف:", len(fs), "| عدد المشاريع:", fs.project_id.nunique())
print("نطاق التواريخ:", fs.date_key.min(), "->", fs.date_key.max())
print("توزيع RAG (كل اللقطات):\n", fs.rag_status.value_counts().to_string())
last_snap = fs.sort_values("date_key").groupby("project_id").tail(1).merge(
    df[["project_id", "is_troubled", "status"]], on="project_id")
print("RAG للمشاريع الجارية (آخر لقطة):\n",
      last_snap[last_snap.status == "جارٍ"].rag_status.value_counts().to_string())
print("متوسط آخر CPI/SPI - المتعثرة:", last_snap[last_snap.is_troubled == 1][["cpi", "spi"]].mean().round(2).to_dict())
print("متوسط آخر CPI/SPI - العادية:", last_snap[last_snap.is_troubled == 0][["cpi", "spi"]].mean().round(2).to_dict())
print("مكتملة وآخر إنجاز = 100:", int((last_snap[last_snap.status == "مكتمل"].actual_pct == 100).sum()), "من", int((last_snap.status == "مكتمل").sum()))
print("قيم فارغة في CPI/SPI:", int(fs[["cpi", "spi"]].isna().sum().sum()))

print("\n--- فحوصات fact_milestone ---")
fm = fact_milestone.merge(df[["project_id", "category_id"]], on="project_id")
print("المعالم المتحققة:", int(fm.actual_date.notna().sum()), "من", len(fm))
print("متأخرة (delay_days > 0):", int((fm.delay_days > 0).sum()), "| المعالم المتأخرة والمفتوحة:", int((fm.actual_date.isna() & (fm.delay_days > 0)).sum()))
print("متوسط التأخر (يوم) حسب الفئة:\n", fm.groupby("category_id").delay_days.mean().round(1).to_string())
print("\n--- فحوصات fact_risk ---")
print("عدد المخاطر:", len(fact_risk))
print("الحالات:\n", fact_risk.status.value_counts().to_string())
print("فئة الخطر:\n", fact_risk.risk_category.value_counts().to_string())
rc = fact_risk.root_cause.value_counts()
print("أعلى 3 أسباب جذرية:", (rc.head(3).sum() / rc.sum() * 100).round(1), "% | عدد الأسباب:", len(rc))
print("متوسط درجة الخطر:", round(fact_risk.risk_score.mean(), 1), "| درجة >= 15:", int((fact_risk.risk_score >= 15).sum()))

print("\n--- فحوصات fact_timesheet ---")
ts = fact_timesheet.merge(dim_employee[["employee_id", "role", "monthly_capacity_hours"]], on="employee_id")
util = ts.groupby(["employee_id", "role", "date_key"]).hours_logged.sum().reset_index()
util["util_pct"] = util.hours_logged / 160 * 100
print("متوسط الاستغلال %:", round(util.util_pct.mean(), 1), "| نسبة الأشهر فوق 100%:", round((util.util_pct > 100).mean() * 100, 1))
print("الاستغلال حسب الدور (متوسط %):\n", util.groupby("role").util_pct.mean().round(1).sort_values(ascending=False).to_string())
print("أعلى استغلال شهري:", round(util.util_pct.max(), 1), "% | ساعات إضافية (إجمالي):", round(fact_timesheet.overtime_hours.sum()))
print("\n--- فحوصات fact_change_request ---")
print("عدد الطلبات:", len(fact_cr), "\n", fact_cr.decision.value_counts().to_string())
print("\n--- فحوصات fact_quality ---")
print("عدد التسليمات:", len(fact_quality), "| القبول من أول مرة:", round(fact_quality.accepted_first_time.mean() * 100, 1), "%")
