"""Tính nguy cơ bệnh tim từ file mô hình JSON, không cần Spark (app dùng module này)."""

import json
import math
from pathlib import Path


def load_model(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


# Công thức từng đặc trưng từ câu trả lời của một người (cùng tên cột với bảng sạch).
# Phải tính giống hệt MODEL_FEATURES và LIFESTYLE_FEATURES trong heartrisk.model;
# scripts/train_logistic.py kiểm tra điều này cho từng mô hình.
FORMULAS = {
    "age_10": lambda p: p["age"] / 10,
    "male": lambda p: p["sex_male"],
    "bmi_5": lambda p: p["bmi"] / 5,
    "underweight": lambda p: float(p["bmi"] < 18.5),
    "bmi_over25_5": lambda p: max(p["bmi"] - 25, 0) / 5,
    "smoke_former": lambda p: float(p["smoking_status"] == "former"),
    "smoke_current": lambda p: float(p["smoking_status"] == "current"),
    "heavy_drinker": lambda p: p["heavy_drinker"],
    "inactive": lambda p: 1 - p["physically_active"],
    "no_fruit_daily": lambda p: 1 - p["fruit_daily"],
    "no_veg_daily": lambda p: 1 - p["veg_daily"],
    "high_bp": lambda p: p["high_bp"],
    "high_chol": lambda p: p["high_chol"],
    "stroke": lambda p: p["stroke"],
    "prediabetes": lambda p: float(p["diabetes"] == 1),
    "diabetes_yes": lambda p: float(p["diabetes"] == 2),
    "kidney_disease": lambda p: p["kidney_disease"],
    "general_health": lambda p: p["general_health"],
    "phys_days_10": lambda p: p["phys_unhealthy_days"] / 10,
    "ment_days_10": lambda p: p["ment_unhealthy_days"] / 10,
    "diff_walk": lambda p: p["diff_walk"],
}


def make_features(person: dict, names: list[str] | None = None) -> dict[str, float]:
    """Tính các đặc trưng trong `names` (mặc định: tất cả). Chỉ đòi những câu trả lời mà các đặc trưng đó cần."""
    return {name: FORMULAS[name](person) for name in (names or FORMULAS)}


def predict_risk(model: dict, person: dict) -> float:
    """Xác suất 0–1 theo công thức hồi quy logistic: 1 / (1 + e^-(b0 + Σ bi·xi))."""
    x = make_features(person, model["features"])
    z = model["intercept"] + sum(model["coefficients"][name] * x[name] for name in model["features"])
    return 1 / (1 + math.exp(-z))


def simulate(model: dict, person: dict, changes: dict) -> tuple[float, float]:
    """Mô phỏng "nếu… thì…": nguy cơ hiện tại và nguy cơ khi thay đổi một số câu trả lời, ví dụ {"bmi": 24}."""
    return predict_risk(model, person), predict_risk(model, {**person, **changes})
