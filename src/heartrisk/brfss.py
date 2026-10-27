"""Chọn và làm sạch các biến BRFSS dùng trong dự án.

Mã "không biết / từ chối / thiếu" của CDC được đổi thành null, câu trả lời có/không đổi thành 1/0.
Ý nghĩa các mã lấy từ codebook BRFSS 2015 trong docs/brfss/.
"""

from dataclasses import dataclass

from pyspark.sql import Column, DataFrame
from pyspark.sql import functions as F


@dataclass(frozen=True)
class Variable:
    name: str    # tên cột sau khi làm sạch
    source: str  # biến gốc trong BRFSS
    label: str   # ý nghĩa
    kind: str    # "binary", "numeric", "ordinal" hoặc "category"
    role: str    # "target", "feature", "descriptive" hoặc "design"
    coding: str  # giá trị sau khi làm sạch


VARIABLES = [
    Variable("heart_disease", "_MICHD", "Từng được chẩn đoán bệnh mạch vành hoặc nhồi máu cơ tim", "binary", "target", "1 = có, 0 = không"),
    Variable("age", "_AGE80", "Tuổi (từ 80 trở lên gộp thành 80)", "numeric", "feature", "18–80"),
    Variable("sex_male", "SEX", "Giới tính", "binary", "feature", "1 = nam, 0 = nữ"),
    Variable("bmi", "_BMI5", "Chỉ số khối cơ thể (kg/m²)", "numeric", "feature", "số thực, 2 chữ số thập phân"),
    Variable("smoking_status", "_SMOKER3", "Tình trạng hút thuốc", "category", "feature", "current = đang hút, former = đã bỏ, never = chưa từng hút"),
    Variable("heavy_drinker", "_RFDRHV5", "Uống nhiều rượu bia (nam > 14 ly/tuần, nữ > 7 ly/tuần)", "binary", "feature", "1 = có, 0 = không"),
    Variable("physically_active", "_TOTINDA", "Có tập thể dục trong 30 ngày qua (ngoài công việc)", "binary", "feature", "1 = có, 0 = không"),
    Variable("fruit_daily", "_FRTLT1", "Ăn trái cây ít nhất 1 lần/ngày", "binary", "feature", "1 = có, 0 = không"),
    Variable("veg_daily", "_VEGLT1", "Ăn rau ít nhất 1 lần/ngày", "binary", "feature", "1 = có, 0 = không"),
    Variable("high_bp", "_RFHYPE5", "Từng được bác sĩ nói bị huyết áp cao", "binary", "feature", "1 = có, 0 = không"),
    Variable("high_chol", "TOLDHI2, _CHOLCHK", "Từng được bác sĩ nói bị mỡ máu cao", "binary", "feature", "1 = có, 0 = không (gồm cả người chưa từng xét nghiệm)"),
    Variable("stroke", "CVDSTRK3", "Từng bị đột quỵ", "binary", "feature", "1 = có, 0 = không"),
    Variable("diabetes", "DIABETE3", "Tiểu đường", "ordinal", "feature", "0 = không (kể cả chỉ khi mang thai), 1 = tiền tiểu đường, 2 = tiểu đường"),
    Variable("kidney_disease", "CHCKIDNY", "Từng được chẩn đoán bệnh thận", "binary", "feature", "1 = có, 0 = không"),
    Variable("general_health", "GENHLTH", "Tự đánh giá sức khỏe chung", "ordinal", "feature", "1 = rất tốt … 5 = kém"),
    Variable("phys_unhealthy_days", "PHYSHLTH", "Số ngày sức khỏe thể chất không tốt trong 30 ngày qua", "numeric", "feature", "0–30"),
    Variable("ment_unhealthy_days", "MENTHLTH", "Số ngày sức khỏe tinh thần không tốt trong 30 ngày qua", "numeric", "feature", "0–30"),
    Variable("diff_walk", "DIFFWALK", "Khó khăn khi đi bộ hoặc leo cầu thang", "binary", "feature", "1 = có, 0 = không"),
    Variable("chol_checked_5y", "_CHOLCHK", "Đã xét nghiệm mỡ máu trong 5 năm qua", "binary", "descriptive", "1 = có, 0 = không"),
    Variable("education", "EDUCA", "Trình độ học vấn", "ordinal", "descriptive", "1 = chưa đi học … 6 = tốt nghiệp đại học"),
    Variable("income", "INCOME2", "Thu nhập hộ gia đình mỗi năm", "ordinal", "descriptive", "1 = dưới 10.000 USD … 8 = từ 75.000 USD"),
    Variable("survey_weight", "_LLCPWT", "Trọng số khảo sát (để ước tính cho toàn dân số Mỹ)", "numeric", "design", "số thực dương"),
    Variable("state_fips", "_STATE", "Mã bang (FIPS)", "category", "design", "mã số bang của Mỹ"),
]

FEATURES = [v.name for v in VARIABLES if v.role == "feature"]
TARGET = "heart_disease"


def _yes_no(col: str, yes: float, no: float) -> Column:
    """Đổi mã có/không của CDC thành 1/0; mọi mã khác (7, 9, thiếu) thành null."""
    c = F.col(col)
    return F.when(c == yes, 1).when(c == no, 0)


def _days(col: str) -> Column:
    """Số ngày trong 30 ngày qua: 88 = không ngày nào, 77/99 = không biết/từ chối."""
    c = F.col(col)
    return F.when(c == 88, 0).when(c.between(1, 30), c.cast("int"))


def _in_range(col: str, low: int, high: int) -> Column:
    """Giữ các mã hợp lệ trong [low, high], còn lại thành null."""
    c = F.col(col)
    return F.when(c.between(low, high), c.cast("int"))


def _expressions() -> dict[str, Column]:
    smoker = F.col("_SMOKER3")
    diabetes = F.col("DIABETE3")
    cholcheck = F.col("_CHOLCHK")
    return {
        "heart_disease": _yes_no("_MICHD", 1, 2),
        "age": F.col("_AGE80").cast("int"),
        "sex_male": _yes_no("SEX", 1, 2),
        "bmi": F.round(F.col("_BMI5") / 100, 2),  # CDC lưu BMI nhân 100
        "smoking_status": (
            F.when(smoker.isin(1, 2), "current").when(smoker == 3, "former").when(smoker == 4, "never")
        ),
        "heavy_drinker": _yes_no("_RFDRHV5", 2, 1),
        "physically_active": _yes_no("_TOTINDA", 1, 2),
        "fruit_daily": _yes_no("_FRTLT1", 1, 2),
        "veg_daily": _yes_no("_VEGLT1", 1, 2),
        "high_bp": _yes_no("_RFHYPE5", 2, 1),
        # Người chưa từng xét nghiệm không được hỏi TOLDHI2: tính là chưa từng được báo mỡ máu cao
        "high_chol": F.when(cholcheck == 3, 0).otherwise(_yes_no("TOLDHI2", 1, 2)),
        "stroke": _yes_no("CVDSTRK3", 1, 2),
        "diabetes": F.when(diabetes == 1, 2).when(diabetes == 4, 1).when(diabetes.isin(2, 3), 0),
        "kidney_disease": _yes_no("CHCKIDNY", 1, 2),
        "general_health": _in_range("GENHLTH", 1, 5),
        "phys_unhealthy_days": _days("PHYSHLTH"),
        "ment_unhealthy_days": _days("MENTHLTH"),
        "diff_walk": _yes_no("DIFFWALK", 1, 2),
        "chol_checked_5y": F.when(cholcheck == 1, 1).when(cholcheck.isin(2, 3), 0),
        "education": _in_range("EDUCA", 1, 6),
        "income": _in_range("INCOME2", 1, 8),
        "survey_weight": F.col("_LLCPWT"),
        "state_fips": F.col("_STATE").cast("int"),
    }


def clean_brfss(raw: DataFrame) -> DataFrame:
    """Chọn, mã hóa lại các biến trong VARIABLES và bỏ những người thiếu nhãn bệnh tim."""
    exprs = _expressions()
    return raw.select([exprs[v.name].alias(v.name) for v in VARIABLES]).where(F.col(TARGET).isNotNull())
