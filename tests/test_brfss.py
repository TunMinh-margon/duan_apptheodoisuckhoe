"""Kiểm thử cách mã hóa lại biến BRFSS trên vài dòng dữ liệu giả."""

import pytest

from heartrisk.brfss import VARIABLES, clean_brfss
from heartrisk.spark import get_spark

RAW_COLUMNS = [
    "_MICHD", "_AGE80", "SEX", "_BMI5", "_SMOKER3", "_RFDRHV5", "_TOTINDA", "_FRTLT1", "_VEGLT1", "_RFHYPE5",
    "TOLDHI2", "_CHOLCHK", "CVDSTRK3", "DIABETE3", "CHCKIDNY", "GENHLTH", "PHYSHLTH", "MENTHLTH", "DIFFWALK",
    "EDUCA", "INCOME2", "_LLCPWT", "_STATE",
]
SCHEMA = ", ".join(f"`{c}` double" for c in RAW_COLUMNS)


@pytest.fixture(scope="module")
def spark():
    session = get_spark("test-brfss")
    yield session
    session.stop()


def _raw_row(**codes):
    row = dict.fromkeys(RAW_COLUMNS)
    row.update({"_MICHD": 2.0, "_AGE80": 50.0, "SEX": 1.0, "_LLCPWT": 100.0, "_STATE": 1.0})
    row.update(codes)
    return [row[c] for c in RAW_COLUMNS]


def test_recodes_cdc_codes(spark):
    raw = spark.createDataFrame(
        [
            _raw_row(_MICHD=1.0, _BMI5=2512.0, _SMOKER3=2.0, _RFHYPE5=2.0, PHYSHLTH=88.0, MENTHLTH=77.0,
                     DIABETE3=4.0, _CHOLCHK=3.0, TOLDHI2=None),
            _raw_row(_MICHD=2.0, _SMOKER3=9.0, _RFHYPE5=9.0, PHYSHLTH=15.0, DIABETE3=2.0, _CHOLCHK=1.0, TOLDHI2=1.0),
            _raw_row(_MICHD=None),
        ],
        SCHEMA,
    )
    first, second = clean_brfss(raw).collect()

    assert first.heart_disease == 1
    assert first.bmi == pytest.approx(25.12)
    assert first.smoking_status == "current"
    assert first.high_bp == 1
    assert first.phys_unhealthy_days == 0     # 88 = không ngày nào
    assert first.ment_unhealthy_days is None  # 77 = không biết
    assert first.diabetes == 1                # 4 = tiền tiểu đường
    assert first.high_chol == 0               # chưa từng xét nghiệm mỡ máu

    assert second.heart_disease == 0
    assert second.smoking_status is None      # 9 = không biết / từ chối
    assert second.high_bp is None
    assert second.phys_unhealthy_days == 15
    assert second.diabetes == 0               # 2 = chỉ khi mang thai
    assert second.high_chol == 1


def test_output_columns_follow_variables(spark):
    raw = spark.createDataFrame([_raw_row()], SCHEMA)
    assert clean_brfss(raw).columns == [v.name for v in VARIABLES]
