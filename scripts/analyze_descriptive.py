"""Phân tích mô tả BRFSS 2015: tỷ lệ bệnh tim theo từng yếu tố.

Tỷ lệ trong biểu đồ có trọng số khảo sát (ước tính cho người trưởng thành ở Mỹ).
Chạy: .venv/bin/python scripts/analyze_descriptive.py
Đầu ra: reports/figures/*.png và reports/phan_tich_mo_ta.md
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pyspark.sql import Column
from pyspark.sql import functions as F

from heartrisk.config import FIGURES_DIR, PROCESSED_DIR, ROOT
from heartrisk.plotting import AXIS, BLUE, INK, INK_2, ORANGE, SURFACE, apply_style
from heartrisk.spark import get_spark

apply_style()

spark = get_spark("analyze-descriptive")
df = spark.read.parquet(str(PROCESSED_DIR / "brfss_2015_clean.parquet")).cache()
FIGURES_DIR.mkdir(parents=True, exist_ok=True)
report = ["# Phân tích mô tả: bệnh tim mạch theo lối sống và chỉ số sức khỏe (BRFSS 2015)", "",
          "File này do `scripts/analyze_descriptive.py` sinh ra, không sửa tay.", ""]


def rate_by(group: Column, label: str):
    """Số người và tỷ lệ bệnh tim (chưa và có trọng số) theo từng nhóm; bỏ nhóm thiếu dữ liệu."""
    w, y = F.col("survey_weight"), F.col("heart_disease")
    return (
        df.where(group.isNotNull())
        .groupBy(group.alias(label))
        .agg(F.count("*").alias("n"), F.avg(y).alias("rate"), (F.sum(w * y) / F.sum(w)).alias("rate_w"))
        .orderBy(label)
        .toPandas()
    )


def table(pdf, label: str, header: str) -> list[str]:
    rows = [f"| {header} | Số người | Tỷ lệ trên mẫu | Tỷ lệ có trọng số |", "|---|---:|---:|---:|"]
    rows += [f"| {getattr(r, label)} | {r.n:,} | {r.rate:.1%} | {r.rate_w:.1%} |" for r in pdf.itertuples()]
    return rows + [""]


def percent_axis(ax):
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))


# 1. Tỷ lệ chung -------------------------------------------------------------------------------
overall = df.agg(F.count("*").alias("n"), F.avg("heart_disease").alias("rate"),
                 (F.sum(F.col("survey_weight") * F.col("heart_disease")) / F.sum("survey_weight")).alias("rate_w")).first()
print(f"Tỷ lệ bệnh tim: {overall.rate:.1%} trên mẫu, {overall.rate_w:.1%} có trọng số ({overall.n:,} người)")
report += ["## 1. Tỷ lệ chung", "",
           f"- {overall.n:,} người có nhãn; {overall.rate:.1%} từng được chẩn đoán bệnh mạch vành hoặc nhồi máu cơ tim.",
           f"- Sau khi nhân trọng số khảo sát: **{overall.rate_w:.1%}** người trưởng thành ở Mỹ.",
           "- Chênh lệch vì BRFSS phỏng vấn nhiều người lớn tuổi hơn tỷ lệ thật trong dân số.", ""]

# 2. Theo nhóm tuổi 5 năm -----------------------------------------------------------------------
age_start = F.when(F.col("age") >= 80, 80).otherwise(F.floor((F.col("age") - 15) / 5) * 5 + 15)
age_group = F.when(age_start == 80, "80+").when(age_start == 15, "18-19").otherwise(
    F.concat(age_start.cast("string"), F.lit("-"), (age_start + 4).cast("string")))
by_age = rate_by(F.when(F.col("age") >= 20, age_group).otherwise("18-19"), "age_group")
by_age = by_age.sort_values("age_group", key=lambda s: s.str[:2].astype(int)).reset_index(drop=True)

fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(by_age.age_group, by_age.rate_w, color=BLUE, width=0.8, edgecolor=SURFACE, linewidth=2)
for i in (0, len(by_age) - 1):
    ax.annotate(f"{by_age.rate_w[i]:.1%}", (i, by_age.rate_w[i]), ha="center", va="bottom",
                xytext=(0, 3), textcoords="offset points", color=INK_2)
ax.set_title("Tỷ lệ từng bị bệnh tim mạch theo nhóm tuổi", loc="left", fontsize=12, color=INK)
ax.set_xlabel("Nhóm tuổi")
ax.grid(axis="x", visible=False)
percent_axis(ax)
fig.tight_layout()
fig.savefig(FIGURES_DIR / "01_ty_le_theo_tuoi.png", dpi=160)
plt.close(fig)
report += ["## 2. Theo nhóm tuổi", "", "![Tỷ lệ theo tuổi](figures/01_ty_le_theo_tuoi.png)", ""]
report += table(by_age, "age_group", "Nhóm tuổi")

# 3. Từng yếu tố có/không -------------------------------------------------------------------------
factors = {
    "Từng đột quỵ": F.col("stroke") == 1,
    "Bệnh thận": F.col("kidney_disease") == 1,
    "Khó đi lại": F.col("diff_walk") == 1,
    "Tiểu đường": F.col("diabetes") == 2,
    "Huyết áp cao": F.col("high_bp") == 1,
    "Mỡ máu cao": F.col("high_chol") == 1,
    "Không tập thể dục": F.col("physically_active") == 0,
    "Đang hút thuốc": F.col("smoking_status") == "current",
    "Nam giới": F.col("sex_male") == 1,
    "Không ăn rau mỗi ngày": F.col("veg_daily") == 0,
    "Không ăn trái cây mỗi ngày": F.col("fruit_daily") == 0,
    "Uống nhiều rượu bia": F.col("heavy_drinker") == 1,
}
source_col = {"Từng đột quỵ": "stroke", "Bệnh thận": "kidney_disease", "Khó đi lại": "diff_walk",
              "Tiểu đường": "diabetes", "Huyết áp cao": "high_bp", "Mỡ máu cao": "high_chol",
              "Không tập thể dục": "physically_active", "Đang hút thuốc": "smoking_status", "Nam giới": "sex_male",
              "Không ăn rau mỗi ngày": "veg_daily", "Không ăn trái cây mỗi ngày": "fruit_daily",
              "Uống nhiều rượu bia": "heavy_drinker"}
rows = []
for name, cond in factors.items():
    has = F.when(F.col(source_col[name]).isNotNull(), cond.cast("int"))
    pdf = rate_by(has, "has")
    yes, no = pdf[pdf.has == 1].iloc[0], pdf[pdf.has == 0].iloc[0]
    rows.append((name, yes.rate_w, no.rate_w, int(yes.n), int(no.n)))
rows.sort(key=lambda r: r[1] / r[2])

fig, ax = plt.subplots(figsize=(8, 5.6))
for i, (name, yes, no, _, _) in enumerate(rows):
    ax.plot([no, yes], [i, i], color=AXIS, linewidth=2, zorder=1)
    # Nhãn đặt ở phía không có chấm xanh để không đè lên nhau
    right = yes >= no
    ax.annotate(f"{yes:.1%}", (yes, i), xytext=(8 if right else -8, 0), textcoords="offset points",
                ha="left" if right else "right", va="center", color=INK_2)
ax.scatter([r[2] for r in rows], range(len(rows)), s=60, color=BLUE, marker="o", label="Không có yếu tố",
           zorder=2, edgecolor=SURFACE, linewidth=2)
ax.scatter([r[1] for r in rows], range(len(rows)), s=60, color=ORANGE, marker="s", label="Có yếu tố",
           zorder=3, edgecolor=SURFACE, linewidth=2)
ax.set_yticks(range(len(rows)), [r[0] for r in rows], color=INK_2)
ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
ax.set_xlim(0, max(r[1] for r in rows) * 1.15)
ax.grid(axis="y", visible=False)
ax.set_title("Tỷ lệ từng bị bệnh tim mạch: có và không có từng yếu tố", loc="left", fontsize=12, color=INK)
ax.legend(loc="lower right", frameon=False)
fig.tight_layout()
fig.savefig(FIGURES_DIR / "02_ty_le_theo_yeu_to.png", dpi=160)
plt.close(fig)
report += ["## 3. Có và không có từng yếu tố", "", "![Tỷ lệ theo yếu tố](figures/02_ty_le_theo_yeu_to.png)", "",
           "| Yếu tố | Có yếu tố | Không có | Gấp | Số người có / không |", "|---|---:|---:|---:|---:|"]
report += [f"| {n} | {y:.1%} | {o:.1%} | {y / o:.1f} lần | {ny:,} / {nn:,} |" for n, y, o, ny, nn in reversed(rows)]
report += [""]

# 4. Các biến nhiều mức (cùng thang trục y) -----------------------------------------------------
bmi_cat = (F.when(F.col("bmi") < 18.5, "1 Thiếu cân").when(F.col("bmi") < 25, "2 Bình thường")
           .when(F.col("bmi") < 30, "3 Thừa cân").when(F.col("bmi").isNotNull(), "4 Béo phì"))
smoking = (F.when(F.col("smoking_status") == "never", "1 Chưa từng").when(F.col("smoking_status") == "former", "2 Đã bỏ")
           .when(F.col("smoking_status") == "current", "3 Đang hút"))
health = F.concat(F.col("general_health").cast("string"), F.lit(" "), F.element_at(
    F.array(*[F.lit(s) for s in ["Rất tốt", "Tốt", "Khá", "Trung bình", "Kém"]]), F.col("general_health")))
diabetes = F.element_at(F.array(*[F.lit(s) for s in ["0 Không", "1 Tiền TĐ", "2 Tiểu đường"]]), F.col("diabetes") + 1)
panels = [("Hút thuốc", smoking), ("BMI (ngưỡng WHO)", bmi_cat), ("Tự đánh giá sức khỏe", health), ("Tiểu đường", diabetes)]

fig, axes = plt.subplots(2, 2, figsize=(9, 6.4), sharey=True)
for ax, (title, expr) in zip(axes.flat, panels):
    pdf = rate_by(expr, "level")
    labels = [lvl.split(" ", 1)[1] for lvl in pdf.level]
    ax.bar(labels, pdf.rate_w, color=BLUE, width=0.7, edgecolor=SURFACE, linewidth=2)
    ax.set_title(title, loc="left", fontsize=11, color=INK)
    ax.grid(axis="x", visible=False)
    ax.tick_params(axis="x", labelsize=9)
    percent_axis(ax)
    report += [f"### {title}", ""] + table(pdf.assign(level=labels), "level", "Mức")
fig.suptitle("Tỷ lệ từng bị bệnh tim mạch theo các biến nhiều mức", x=0.01, ha="left", fontsize=12, color=INK)
fig.tight_layout()
fig.savefig(FIGURES_DIR / "03_ty_le_theo_nhom.png", dpi=160)
plt.close(fig)
report[report.index("### Hút thuốc"):report.index("### Hút thuốc")] = [
    "## 4. Các biến nhiều mức", "", "![Tỷ lệ theo nhóm](figures/03_ty_le_theo_nhom.png)", ""]

# 5. Số yếu tố nguy cơ cộng dồn -------------------------------------------------------------------
risk_flags = [F.col("high_bp") == 1, F.col("high_chol") == 1, F.col("diabetes") == 2,
              F.col("smoking_status") == "current", F.col("bmi") >= 30, F.col("physically_active") == 0]
complete = F.lit(True)
for flag in risk_flags:
    complete = complete & flag.isNotNull()
n_risk = sum((flag.cast("int") for flag in risk_flags), F.lit(0))
by_risk = rate_by(F.when(complete, n_risk), "n_risk")

fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(by_risk.n_risk.astype(str), by_risk.rate_w, color=BLUE, width=0.75, edgecolor=SURFACE, linewidth=2)
for i in (0, len(by_risk) - 1):
    ax.annotate(f"{by_risk.rate_w[i]:.1%}", (i, by_risk.rate_w[i]), ha="center", va="bottom",
                xytext=(0, 3), textcoords="offset points", color=INK_2)
ax.set_title("Tỷ lệ từng bị bệnh tim mạch theo số yếu tố nguy cơ cùng lúc", loc="left", fontsize=12, color=INK)
ax.set_xlabel("Số yếu tố: huyết áp cao, mỡ máu cao, tiểu đường, đang hút thuốc, béo phì, không tập thể dục")
ax.grid(axis="x", visible=False)
percent_axis(ax)
fig.tight_layout()
fig.savefig(FIGURES_DIR / "04_ty_le_theo_so_yeu_to.png", dpi=160)
plt.close(fig)
report += ["## 5. Số yếu tố nguy cơ cùng lúc", "", "![Tỷ lệ theo số yếu tố](figures/04_ty_le_theo_so_yeu_to.png)", ""]
report += table(by_risk, "n_risk", "Số yếu tố")

out = ROOT / "reports" / "phan_tich_mo_ta.md"
out.write_text("\n".join(report) + "\n", encoding="utf-8")
print(f"Đã ghi 4 biểu đồ vào {FIGURES_DIR.relative_to(ROOT)} và báo cáo {out.relative_to(ROOT)}")
spark.stop()
