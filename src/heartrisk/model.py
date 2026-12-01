"""Đặc trưng và pipeline hồi quy logistic cho mô hình nguy cơ bệnh tim."""

from dataclasses import dataclass

from pyspark.ml import Pipeline
from pyspark.ml.classification import LogisticRegression
from pyspark.ml.feature import VectorAssembler
from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from heartrisk.brfss import TARGET


@dataclass(frozen=True)
class ModelFeature:
    name: str
    label: str  # ý nghĩa khi đọc odds ratio
    sql: str    # công thức tính từ bảng sạch; heartrisk.risk.make_features phải tính giống hệt


# Thang đo chọn để odds ratio dễ đọc; yếu tố bảo vệ được đảo chiều để OR > 1 luôn là tăng nguy cơ
MODEL_FEATURES = [
    ModelFeature("age_10", "Tuổi, mỗi 10 năm", "age / 10"),
    ModelFeature("male", "Nam giới (so với nữ)", "sex_male"),
    ModelFeature("bmi_5", "BMI, mỗi 5 kg/m²", "bmi / 5"),
    ModelFeature("smoke_former", "Đã bỏ thuốc (so với chưa từng hút)", "CAST(smoking_status = 'former' AS INT)"),
    ModelFeature("smoke_current", "Đang hút thuốc (so với chưa từng hút)", "CAST(smoking_status = 'current' AS INT)"),
    ModelFeature("heavy_drinker", "Uống nhiều rượu bia", "heavy_drinker"),
    ModelFeature("inactive", "Không tập thể dục", "1 - physically_active"),
    ModelFeature("no_fruit_daily", "Không ăn trái cây mỗi ngày", "1 - fruit_daily"),
    ModelFeature("no_veg_daily", "Không ăn rau mỗi ngày", "1 - veg_daily"),
    ModelFeature("high_bp", "Huyết áp cao", "high_bp"),
    ModelFeature("high_chol", "Mỡ máu cao", "high_chol"),
    ModelFeature("stroke", "Từng đột quỵ", "stroke"),
    ModelFeature("prediabetes", "Tiền tiểu đường (so với không)", "CAST(diabetes = 1 AS INT)"),
    ModelFeature("diabetes_yes", "Tiểu đường (so với không)", "CAST(diabetes = 2 AS INT)"),
    ModelFeature("kidney_disease", "Bệnh thận", "kidney_disease"),
    ModelFeature("general_health", "Sức khỏe tự đánh giá, mỗi mức kém hơn", "general_health"),
    ModelFeature("phys_days_10", "Ngày thể chất không khỏe, mỗi 10 ngày", "phys_unhealthy_days / 10"),
    ModelFeature("ment_days_10", "Ngày tinh thần không khỏe, mỗi 10 ngày", "ment_unhealthy_days / 10"),
    ModelFeature("diff_walk", "Khó đi lại", "diff_walk"),
]
FEATURE_NAMES = [f.name for f in MODEL_FEATURES]

# Mô hình lối sống cho mô phỏng "nếu… thì…": chỉ gồm biến gây nhiễu (tuổi, giới) và thói quen thay đổi được.
# Bỏ biến trung gian (huyết áp, mỡ máu, tiểu đường), biến là hậu quả của bệnh (sức khỏe kém, khó đi lại, đột quỵ…)
# và rượu bia (người bệnh bỏ rượu làm hệ số bị ngược chiều).
LIFESTYLE_FEATURES = [
    ModelFeature("age_10", "Tuổi, mỗi 10 năm", "age / 10"),
    ModelFeature("male", "Nam giới (so với nữ)", "sex_male"),
    ModelFeature("underweight", "Thiếu cân, BMI < 18,5 (so với 18,5–25)", "CAST(bmi < 18.5 AS INT)"),
    ModelFeature("bmi_over25_5", "Mỗi 5 kg/m² BMI vượt quá 25", "GREATEST(bmi - 25, 0) / 5"),
    ModelFeature("smoke_former", "Đã bỏ thuốc (so với chưa từng hút)", "CAST(smoking_status = 'former' AS INT)"),
    ModelFeature("smoke_current", "Đang hút thuốc (so với chưa từng hút)", "CAST(smoking_status = 'current' AS INT)"),
    ModelFeature("inactive", "Không tập thể dục", "1 - physically_active"),
    ModelFeature("no_fruit_daily", "Không ăn trái cây mỗi ngày", "1 - fruit_daily"),
    ModelFeature("no_veg_daily", "Không ăn rau mỗi ngày", "1 - veg_daily"),
]
LIFESTYLE_NAMES = [f.name for f in LIFESTYLE_FEATURES]


def prepare_model_data(
    clean: DataFrame, features: list[ModelFeature] | None = None, keep: tuple[str, ...] = ("survey_weight",)
) -> DataFrame:
    """Tính đặc trưng từ bảng sạch (mặc định: MODEL_FEATURES); chỉ giữ người trả lời đủ mọi câu,
    vì người dùng app cũng phải trả lời đủ."""
    features = [F.expr(f.sql).cast("double").alias(f.name) for f in features or MODEL_FEATURES]
    return clean.select(*features, F.col(TARGET).cast("double").alias("label"), *keep).dropna()


def build_pipeline(features: list[str]) -> Pipeline:
    """Gộp đặc trưng thành vector rồi hồi quy logistic; Spark tự chuẩn hóa nội bộ nhưng trả hệ số theo thang gốc."""
    assembler = VectorAssembler(inputCols=features, outputCol="features")
    lr = LogisticRegression(featuresCol="features", labelCol="label", maxIter=100)
    return Pipeline(stages=[assembler, lr])
