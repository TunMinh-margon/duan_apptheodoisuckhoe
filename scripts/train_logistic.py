"""Huấn luyện, đánh giá và diễn giải mô hình hồi quy logistic dự đoán bệnh tim (BRFSS 2015).

Hai mô hình, chọn bằng tham số dòng lệnh:
- screening (mặc định): mô hình sàng lọc, dùng mọi thông tin sức khỏe để ước tính nguy cơ chính xác nhất.
- lifestyle: mô hình lối sống cho mô phỏng "nếu… thì…", bỏ các biến trung gian để đo tổng tác động của thói quen.

Chạy: .venv/bin/python scripts/train_logistic.py [screening|lifestyle]
Đầu ra: models/<tên>.json (cho app), models/spark_<tên>/ (PipelineModel của Spark),
        reports/<báo cáo>.md và 3 biểu đồ trong reports/figures/
"""

import json
import math
import sys
from datetime import date

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, NullFormatter, PercentFormatter
from pyspark.ml.evaluation import BinaryClassificationEvaluator
from pyspark.ml.feature import VectorAssembler
from pyspark.ml.functions import vector_to_array
from pyspark.ml.regression import GeneralizedLinearRegression
from pyspark.ml.tuning import CrossValidator, ParamGridBuilder
from pyspark.sql import functions as F
from sklearn.metrics import precision_recall_curve, roc_curve

from heartrisk.config import FIGURES_DIR, MODELS_DIR, PROCESSED_DIR, ROOT, SEED
from heartrisk.model import LIFESTYLE_FEATURES, MODEL_FEATURES, build_pipeline, prepare_model_data
from heartrisk.plotting import AXIS, BLUE, INK, INK_2, ORANGE, RED, SURFACE, apply_style
from heartrisk.risk import predict_risk
from heartrisk.spark import get_spark

MIN_RECALL = 0.80  # ngưỡng sàng lọc phải phát hiện được ít nhất 80% người bệnh

VARIANTS = {
    "screening": {
        "features": MODEL_FEATURES,
        "model": "logistic_v1",
        "short": "Mô hình sàng lọc",
        "title": "Mô hình sàng lọc: hồi quy logistic dự đoán bệnh tim (BRFSS 2015)",
        "purpose": "Ước tính khả năng từng được chẩn đoán bệnh mạch vành hoặc nhồi máu cơ tim, dùng để sàng lọc",
        "report": "mo_hinh_logistic.md",
        "figures": ("05_odds_ratio", "06_roc_pr", "07_hieu_chuan"),
        "modifiable": [],
        "notes": ["Một số đặc trưng có thể là *hậu quả* của bệnh tim (sức khỏe tự đánh giá kém, khó đi lại, đã bỏ "
                  "thuốc), nên odds ratio của chúng không phải tác động của lối sống lên tim."],
    },
    "lifestyle": {
        "features": LIFESTYLE_FEATURES,
        "model": "lifestyle_v1",
        "short": "Mô hình lối sống",
        "title": "Mô hình lối sống cho mô phỏng \"nếu… thì…\" (BRFSS 2015)",
        "purpose": "Ước tính tổng tác động của thói quen sinh hoạt, dùng cho mô phỏng \"nếu… thì…\"; không dùng để sàng lọc",
        "report": "mo_hinh_loi_song.md",
        "figures": ("08_odds_ratio_loi_song", "09_roc_pr_loi_song", "10_hieu_chuan_loi_song"),
        "modifiable": ["underweight", "bmi_over25_5", "smoke_former", "smoke_current", "inactive",
                       "no_fruit_daily", "no_veg_daily"],
        "notes": ["Không chứa huyết áp, mỡ máu, tiểu đường (biến trung gian) và các biến là hậu quả của bệnh, "
                  "nên odds ratio của thói quen là tổng tác động đi qua cả các bệnh nền đó.",
                  "Không chứa rượu bia: người mắc bệnh tim thường bỏ rượu nên hệ số bị ngược chiều; "
                  "lời khuyên về rượu bia theo khuyến cáo y khoa, không theo mô hình."],
    },
}
variant = sys.argv[1] if len(sys.argv) > 1 else "screening"
V = VARIANTS[variant]
FEATURES = V["features"]
NAMES = [f.name for f in FEATURES]
FIG_OR, FIG_ROC, FIG_CALIB = V["figures"]

apply_style()
spark = get_spark(f"train-{variant}")
spark.sparkContext.setLogLevel("ERROR")
print(f"=== {V['short']} ({len(NAMES)} đặc trưng) ===")

# 1. Dữ liệu ---------------------------------------------------------------------------------------
clean = spark.read.parquet(str(PROCESSED_DIR / "brfss_2015_clean.parquet"))
data = prepare_model_data(clean, FEATURES).cache()
n_clean, n_data = clean.count(), data.count()
print(f"[1] Bảng sạch {n_clean:,} người; đủ dữ liệu cho mô hình {n_data:,} người ({n_data / n_clean:.1%})")

train, test = data.randomSplit([0.8, 0.2], seed=SEED)
train, test = train.cache(), test.cache()
n_train, n_test = train.count(), test.count()
test_prev = test.agg(F.avg("label")).first()[0]
print(f"    Chia {n_train:,} dòng huấn luyện / {n_test:,} dòng kiểm tra; tỷ lệ bệnh ở tập kiểm tra {test_prev:.1%}")

# 2. Kiểm định chéo 3 lần để chọn mức điều chuẩn ----------------------------------------------------
pipeline = build_pipeline(NAMES)
lr = pipeline.getStages()[-1]
grid = ParamGridBuilder().addGrid(lr.regParam, [0.0, 0.001, 0.01]).addGrid(lr.elasticNetParam, [0.0, 1.0]).build()
auc_eval = BinaryClassificationEvaluator(labelCol="label", metricName="areaUnderROC")
pr_eval = BinaryClassificationEvaluator(labelCol="label", metricName="areaUnderPR")
cv = CrossValidator(estimator=pipeline, estimatorParamMaps=grid, evaluator=auc_eval, numFolds=3, seed=SEED, parallelism=3)
cv_model = cv.fit(train)
cv_rows = [(p[lr.regParam], p[lr.elasticNetParam], auc) for p, auc in zip(grid, cv_model.avgMetrics)]
print("[2] Kiểm định chéo 3 lần (ROC-AUC trung bình):")
for reg, enet, auc in cv_rows:
    print(f"    regParam={reg:<6} elasticNetParam={enet:<4} AUC={auc:.4f}")
best = cv_model.bestModel
best_lr = best.stages[-1]
print(f"    Chọn regParam={best_lr.getRegParam()}, elasticNetParam={best_lr.getElasticNetParam()}")

# 3. Đánh giá trên tập kiểm tra, so với hai mô hình cơ sở ------------------------------------------
base = build_pipeline(["age_10", "male"]).fit(train)
pred, base_pred = best.transform(test), base.transform(test)
results = {
    "Đoán theo tỷ lệ chung": (0.5, test_prev),
    "Chỉ tuổi và giới tính": (auc_eval.evaluate(base_pred), pr_eval.evaluate(base_pred)),
    V["short"]: (auc_eval.evaluate(pred), pr_eval.evaluate(pred)),
}
print("[3] Tập kiểm tra:")
for name, (auc, ap) in results.items():
    print(f"    {name:<24} ROC-AUC={auc:.3f}  PR-AUC={ap:.3f}")


def scores(predictions) -> pd.DataFrame:
    """Nhãn và xác suất bệnh của từng người: kết quả đã nhỏ (vài chục nghìn dòng) nên đưa về pandas."""
    return predictions.select("label", vector_to_array("probability")[1].alias("p")).toPandas()


full_scores, base_scores = scores(pred), scores(base_pred)
y, p = full_scores.label.to_numpy(), full_scores.p.to_numpy()

# 4. Chọn ngưỡng sàng lọc --------------------------------------------------------------------------
def at_threshold(t: float) -> dict:
    flag = p >= t
    tp, fp = int(np.sum(flag & (y == 1))), int(np.sum(flag & (y == 0)))
    fn, tn = int(np.sum(~flag & (y == 1))), int(np.sum(~flag & (y == 0)))
    return {"threshold": t, "flagged": flag.mean(), "recall": tp / (tp + fn),
            "precision": tp / (tp + fp) if tp + fp else float("nan"), "specificity": tn / (tn + fp),
            "tp": tp, "fp": fp, "fn": fn, "tn": tn}


prec_curve, rec_curve, thr_curve = precision_recall_curve(y, p)
screen_t = math.floor(thr_curve[rec_curve[:-1] >= MIN_RECALL].max() * 1000) / 1000
thresholds = [at_threshold(t) for t in sorted({0.05, 0.10, screen_t, 0.20, 0.30, 0.50})]
screen = at_threshold(screen_t)
print(f"[4] Ngưỡng sàng lọc {screen_t:.3f}: phát hiện {screen['recall']:.1%} người bệnh, "
      f"cảnh báo {screen['flagged']:.1%} số người, precision {screen['precision']:.1%}")
default = at_threshold(0.5)
print(f"    So với ngưỡng mặc định 0.5: chỉ phát hiện {default['recall']:.1%} người bệnh")

# 5. Độ hiệu chuẩn: xác suất dự đoán có khớp tỷ lệ thật không ---------------------------------------
full_scores["decile"] = pd.qcut(full_scores.p, 10, labels=False, duplicates="drop")
calib = full_scores.groupby("decile").agg(pred=("p", "mean"), obs=("label", "mean"), n=("label", "size"))
print(f"[5] Hiệu chuẩn: nhóm thấp nhất dự đoán {calib.pred.iloc[0]:.1%} / thực tế {calib.obs.iloc[0]:.1%}; "
      f"nhóm cao nhất dự đoán {calib.pred.iloc[-1]:.1%} / thực tế {calib.obs.iloc[-1]:.1%}")

# 6. Odds ratio, khoảng tin cậy 95% và p-value từ GLR (cùng mô hình, không điều chuẩn) ---------------
assembler = VectorAssembler(inputCols=NAMES, outputCol="features")
glr = GeneralizedLinearRegression(family="binomial", link="logit", labelCol="label", featuresCol="features", maxIter=50)
glr_model = glr.fit(assembler.transform(train))
se, pvals = glr_model.summary.coefficientStandardErrors, glr_model.summary.pValues  # phần tử cuối là hệ số chặn
odds = []
for i, f in enumerate(FEATURES):
    b = glr_model.coefficients[i]
    odds.append({"name": f.name, "label": f.label, "coef": b, "or": math.exp(b),
                 "lo": math.exp(b - 1.96 * se[i]), "hi": math.exp(b + 1.96 * se[i]), "p": pvals[i]})
coef_gap = max(abs(glr_model.coefficients[i] - best_lr.coefficients[i]) for i in range(len(NAMES)))
print(f"[6] Odds ratio từ GLR; hệ số GLR và MLlib lệch nhau tối đa {coef_gap:.4f}")
for r in sorted(odds, key=lambda r: -r["or"]):
    print(f"    {r['label']:<42} OR={r['or']:.2f}  (95% CI {r['lo']:.2f}–{r['hi']:.2f})")

# 7. Xuất mô hình cho app và kiểm tra công thức của app khớp với Spark -----------------------------
MODELS_DIR.mkdir(parents=True, exist_ok=True)
model_json = {
    "name": f"heart_disease_{V['model']}",
    "description": V["purpose"],
    "trained_on": f"BRFSS 2015 (CDC), {n_train:,} người trưởng thành ở Mỹ, không dùng trọng số khảo sát",
    "trained_date": date.today().isoformat(),
    "features": NAMES,
    "feature_definitions": {f.name: {"label": f.label, "from_clean_table": f.sql} for f in FEATURES},
    "modifiable": V["modifiable"],
    "intercept": best_lr.intercept,
    "coefficients": dict(zip(NAMES, best_lr.coefficients.toArray().tolist())),
    "screening_threshold": screen_t,
    "test_metrics": {"roc_auc": results[V["short"]][0], "pr_auc": results[V["short"]][1],
                     "prevalence": test_prev, "screening_recall": screen["recall"],
                     "screening_precision": screen["precision"]},
    "limitations": [
        "Dữ liệu cắt ngang: ước tính khả năng đang/đã mắc, không phải nguy cơ mắc trong tương lai",
        "Hệ số phản ánh tương quan, không phải nhân quả",
        "Huấn luyện trên dân số Mỹ; cần thận trọng khi áp dụng cho người Việt Nam",
    ],
}
json_path = MODELS_DIR / f"{V['model']}.json"
json_path.write_text(json.dumps(model_json, ensure_ascii=False, indent=2), encoding="utf-8")
best.write().overwrite().save(str(MODELS_DIR / f"spark_{V['model']}"))

sample = clean.dropna().limit(2000).withColumn("rid", F.monotonically_increasing_id()).cache()
spark_p = best.transform(prepare_model_data(sample, FEATURES, keep=("rid",)))
spark_p = spark_p.select("rid", vector_to_array("probability")[1].alias("p_spark")).toPandas()
merged = sample.toPandas().merge(spark_p, on="rid")
app_p = merged.apply(lambda row: predict_risk(model_json, row.to_dict()), axis=1)
max_diff = float(np.abs(app_p - merged.p_spark).max())
print(f"[7] Đã ghi {json_path.relative_to(ROOT)}; công thức của app lệch Spark tối đa {max_diff:.1e} "
      f"trên {len(merged):,} người")
assert max_diff < 1e-9, "Công thức trong heartrisk.risk không khớp với Spark"

# 8. Biểu đồ ---------------------------------------------------------------------------------------
rows = sorted(odds, key=lambda r: r["or"])
fig, ax = plt.subplots(figsize=(8.5, max(3.6, 0.33 * len(rows) + 1.2)))
for i, r in enumerate(rows):
    color, marker = (RED, "s") if r["or"] >= 1 else (BLUE, "o")
    ax.plot([r["lo"], r["hi"]], [i, i], color=color, linewidth=2, zorder=2)
    ax.scatter(r["or"], i, color=color, marker=marker, s=48, zorder=3, edgecolor=SURFACE, linewidth=1.5)
    ax.annotate(f"{r['or']:.2f}", (r["hi"], i), xytext=(6, 0), textcoords="offset points", va="center",
                color=INK_2, fontsize=9)
ax.axvline(1, color=AXIS, linestyle="--", linewidth=1, zorder=1)
ax.set_xscale("log")
ax.set_xlim(min(r["lo"] for r in rows) * 0.9, max(r["hi"] for r in rows) * 1.3)
ax.set_xticks([t for t in (0.5, 0.75, 1, 1.5, 2, 3) if ax.get_xlim()[0] <= t <= ax.get_xlim()[1]])
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
ax.xaxis.set_minor_formatter(NullFormatter())
ax.set_yticks(range(len(rows)), [r["label"] for r in rows], color=INK_2)
ax.grid(axis="y", visible=False)
ax.set_xlabel("Odds ratio (thang log; 1 = không làm thay đổi nguy cơ)")
ax.set_title(f"{V['short']}: odds ratio khi giữ nguyên các yếu tố khác", loc="left", fontsize=12, color=INK)
ax.legend(handles=[Line2D([], [], color=RED, marker="s", linestyle="", label="Tăng nguy cơ (OR > 1)"),
                   Line2D([], [], color=BLUE, marker="o", linestyle="", label="Giảm nguy cơ (OR < 1)")],
          loc="lower right", frameon=False)
fig.tight_layout()
fig.savefig(FIGURES_DIR / f"{FIG_OR}.png", dpi=160)
plt.close(fig)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.4))
for sc, name, color in [(full_scores, V["short"], BLUE), (base_scores, "Chỉ tuổi và giới tính", ORANGE)]:
    fpr, tpr, _ = roc_curve(sc.label, sc.p)
    prec, rec, _ = precision_recall_curve(sc.label, sc.p)
    ax1.plot(fpr, tpr, color=color, linewidth=2, label=f"{name} ({results[name][0]:.3f})")
    ax2.plot(rec, prec, color=color, linewidth=2, label=f"{name} ({results[name][1]:.3f})")
ax1.plot([0, 1], [0, 1], color=AXIS, linestyle="--", linewidth=1, label="Đoán ngẫu nhiên (0.500)")
ax2.axhline(test_prev, color=AXIS, linestyle="--", linewidth=1, label=f"Tỷ lệ chung ({test_prev:.3f})")
ax2.scatter(screen["recall"], screen["precision"], color=INK, s=30, zorder=4)
# Nhãn đặt ở vùng trống phía trên đường cong, nối về điểm bằng đường dẫn mảnh
ax2.annotate(f"Ngưỡng sàng lọc {screen_t:.3f}", (screen["recall"], screen["precision"]), xytext=(0.62, 0.47),
             textcoords="data", ha="left", color=INK_2, fontsize=9,
             arrowprops={"arrowstyle": "-", "color": AXIS, "linewidth": 0.8})
ax1.set(xlabel="Tỷ lệ báo động giả (1 − specificity)", ylabel="Tỷ lệ phát hiện người bệnh (recall)")
ax2.set(xlabel="Tỷ lệ phát hiện người bệnh (recall)", ylabel="Precision")
ax1.set_title("Đường ROC (số trong ngoặc: ROC-AUC)", loc="left", fontsize=11, color=INK)
ax2.set_title("Đường Precision–Recall (số trong ngoặc: PR-AUC)", loc="left", fontsize=11, color=INK)
for a in (ax1, ax2):
    a.legend(loc="lower right" if a is ax1 else "upper right", frameon=False, fontsize=9)
fig.tight_layout()
fig.savefig(FIGURES_DIR / f"{FIG_ROC}.png", dpi=160)
plt.close(fig)

fig, ax = plt.subplots(figsize=(5.4, 5))
lim = max(calib.pred.max(), calib.obs.max()) * 1.1
ax.plot([0, lim], [0, lim], color=AXIS, linestyle="--", linewidth=1, label="Khớp hoàn toàn")
ax.plot(calib.pred, calib.obs, color=BLUE, linewidth=2, marker="o", markersize=6, label="Mô hình (10 nhóm)")
ax.set(xlim=(0, lim), ylim=(0, lim), xlabel="Nguy cơ dự đoán trung bình", ylabel="Tỷ lệ bệnh thực tế")
ax.xaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
ax.set_title("Độ hiệu chuẩn của xác suất dự đoán", loc="left", fontsize=12, color=INK)
ax.legend(loc="upper left", frameon=False)
fig.tight_layout()
fig.savefig(FIGURES_DIR / f"{FIG_CALIB}.png", dpi=160)
plt.close(fig)

# 9. So sánh với mô hình sàng lọc (chỉ cho mô hình lối sống) ---------------------------------------
comparison = []
screening_json = MODELS_DIR / "logistic_v1.json"
if variant == "lifestyle" and screening_json.exists():
    screening_coef = json.loads(screening_json.read_text(encoding="utf-8"))["coefficients"]
    comparison = [
        "## 7. So sánh với mô hình sàng lọc", "",
        "Odds ratio của cùng một thói quen ở hai mô hình (hệ số MLlib). Mô hình sàng lọc đã giữ nguyên huyết áp, "
        "mỡ máu, tiểu đường nên chỉ còn tác động *trực tiếp*; mô hình lối sống đo *tổng* tác động.", "",
        "| Yếu tố | Mô hình sàng lọc | Mô hình lối sống |", "|---|---:|---:|",
        *[f"| {f.label} | {math.exp(screening_coef[f.name]):.2f} | {math.exp(model_json['coefficients'][f.name]):.2f} |"
          if f.name in screening_coef else
          f"| {f.label} | không có | {math.exp(model_json['coefficients'][f.name]):.2f} |" for f in FEATURES], "",
    ]

# 10. Báo cáo ---------------------------------------------------------------------------------------
section = 8 if comparison else 7
lines = [
    f"# {V['title']}", "",
    f"File này do `scripts/train_logistic.py {variant}` sinh ra, không sửa tay.", "",
    f"**Mục đích:** {V['purpose']}.", "",
    "## 1. Dữ liệu", "",
    f"- {n_data:,} trên {n_clean:,} người ({n_data / n_clean:.1%}) trả lời đủ {len(NAMES)} đặc trưng.",
    f"- Chia ngẫu nhiên (seed {SEED}): {n_train:,} người để huấn luyện, {n_test:,} người để kiểm tra.",
    f"- Tỷ lệ bệnh ở tập kiểm tra: {test_prev:.1%}. Huấn luyện không dùng trọng số lớp, để xác suất giữ đúng nghĩa.", "",
    "## 2. Kiểm định chéo 3 lần trên tập huấn luyện", "",
    "| regParam | elasticNetParam | ROC-AUC trung bình |", "|---:|---:|---:|",
    *[f"| {reg} | {enet} | {auc:.4f} |" for reg, enet, auc in cv_rows], "",
    f"Chọn regParam = {best_lr.getRegParam()}, elasticNetParam = {best_lr.getElasticNetParam()}.", "",
    "## 3. Kết quả trên tập kiểm tra", "",
    f"![ROC và PR](figures/{FIG_ROC}.png)", "",
    "| Mô hình | ROC-AUC | PR-AUC |", "|---|---:|---:|",
    *[f"| {name} | {auc:.3f} | {ap:.3f} |" for name, (auc, ap) in results.items()], "",
    "## 4. Chọn ngưỡng cảnh báo", "",
    f"Ngưỡng sàng lọc là ngưỡng cao nhất vẫn phát hiện được ít nhất {MIN_RECALL:.0%} người bệnh: **{screen_t:.3f}**.", "",
    "| Ngưỡng | Bị cảnh báo | Recall | Precision | Specificity |", "|---:|---:|---:|---:|---:|",
    *[f"| {t['threshold']:.3f} | {t['flagged']:.1%} | {t['recall']:.1%} | {t['precision']:.1%} | {t['specificity']:.1%} |"
      for t in thresholds], "",
    f"Ma trận nhầm lẫn ở ngưỡng {screen_t:.3f}: TP = {screen['tp']:,}, FP = {screen['fp']:,}, "
    f"FN = {screen['fn']:,}, TN = {screen['tn']:,}.", "",
    "## 5. Độ hiệu chuẩn", "",
    f"![Hiệu chuẩn](figures/{FIG_CALIB}.png)", "",
    "| Nhóm (theo nguy cơ dự đoán) | Số người | Dự đoán trung bình | Tỷ lệ thực tế |", "|---:|---:|---:|---:|",
    *[f"| {int(d) + 1} | {int(r.n):,} | {r.pred:.1%} | {r.obs:.1%} |" for d, r in calib.iterrows()], "",
    "## 6. Odds ratio (giữ nguyên các yếu tố khác)", "",
    f"![Odds ratio](figures/{FIG_OR}.png)", "",
    f"Tính bằng `GeneralizedLinearRegression` (binomial, logit) trên tập huấn luyện; hệ số lệch mô hình MLlib tối đa {coef_gap:.4f}.", "",
    "| Yếu tố | Hệ số | Odds ratio | 95% CI | p-value |", "|---|---:|---:|---:|---:|",
    *[f"| {r['label']} | {r['coef']:.3f} | {r['or']:.2f} | {r['lo']:.2f}–{r['hi']:.2f} | "
      f"{'< 0.001' if r['p'] < 0.001 else f'{r['p']:.3f}'} |" for r in sorted(odds, key=lambda r: -r["or"])], "",
    *comparison,
    f"## {section}. Mô hình cho app", "",
    f"- `models/{V['model']}.json`: hệ số chặn, hệ số từng đặc trưng và ngưỡng; app tính bằng `heartrisk.risk`.",
    f"- Kiểm tra trên {len(merged):,} người: công thức của app lệch Spark tối đa {max_diff:.1e}.", "",
    f"## {section + 1}. Giới hạn", "",
    *[f"- {item}." for item in model_json["limitations"]],
    *[f"- {note}" for note in V["notes"]],
]
report = ROOT / "reports" / V["report"]
report.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"[8] Đã ghi {report.relative_to(ROOT)} và 3 biểu đồ {FIG_OR}, {FIG_ROC}, {FIG_CALIB}")
spark.stop()
