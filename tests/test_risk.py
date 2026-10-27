"""Kiểm thử công thức tính nguy cơ mà app dùng (không cần Spark)."""

import math

import pytest

from heartrisk.model import FEATURE_NAMES, LIFESTYLE_NAMES
from heartrisk.risk import make_features, predict_risk, simulate

PERSON = {
    "age": 60, "sex_male": 1, "bmi": 30.0, "smoking_status": "former", "heavy_drinker": 0,
    "physically_active": 0, "fruit_daily": 1, "veg_daily": 1, "high_bp": 1, "high_chol": 0, "stroke": 0,
    "diabetes": 2, "kidney_disease": 0, "general_health": 3, "phys_unhealthy_days": 5, "ment_unhealthy_days": 0,
    "diff_walk": 0,
}


def test_features_cover_both_models():
    names = set(make_features(PERSON))
    assert set(FEATURE_NAMES) <= names
    assert set(LIFESTYLE_NAMES) <= names


def test_feature_values():
    x = make_features(PERSON)
    assert x["age_10"] == 6
    assert x["bmi_5"] == 6
    assert x["underweight"] == 0 and x["bmi_over25_5"] == 1  # BMI 30 = vượt 25 đúng 5 đơn vị
    assert x["smoke_former"] == 1 and x["smoke_current"] == 0
    assert x["inactive"] == 1 and x["no_fruit_daily"] == 0
    assert x["prediabetes"] == 0 and x["diabetes_yes"] == 1


def test_bmi_below_25_has_no_excess():
    assert make_features({**PERSON, "bmi": 22.0})["bmi_over25_5"] == 0
    assert make_features({**PERSON, "bmi": 17.0})["underweight"] == 1


def test_predict_risk_is_logistic_formula():
    zero = {"features": FEATURE_NAMES, "intercept": 0.0, "coefficients": dict.fromkeys(FEATURE_NAMES, 0.0)}
    assert predict_risk(zero, PERSON) == pytest.approx(0.5)

    only_age = {**zero, "intercept": -5.0, "coefficients": {**zero["coefficients"], "age_10": 0.5}}
    assert predict_risk(only_age, PERSON) == pytest.approx(1 / (1 + math.exp(-(-5.0 + 0.5 * 6))))


def test_lifestyle_model_needs_only_lifestyle_answers():
    lifestyle_only = {k: PERSON[k] for k in ("age", "sex_male", "bmi", "smoking_status", "physically_active",
                                             "fruit_daily", "veg_daily")}
    model = {"features": LIFESTYLE_NAMES, "intercept": 0.0, "coefficients": dict.fromkeys(LIFESTYLE_NAMES, 0.1)}
    assert 0 < predict_risk(model, lifestyle_only) < 1


def test_simulate_changes_only_given_answers():
    model = {"features": ["bmi_over25_5"], "intercept": -2.0, "coefficients": {"bmi_over25_5": 0.3}}
    before, after = simulate(model, PERSON, {"bmi": 25.0})
    assert before == pytest.approx(1 / (1 + math.exp(-(-2.0 + 0.3))))
    assert after == pytest.approx(1 / (1 + math.exp(2.0)))
