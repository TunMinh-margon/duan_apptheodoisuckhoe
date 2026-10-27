"""Thử mô phỏng "nếu… thì…" bằng mô hình lối sống, giống cách app sẽ làm (không cần Spark).

Chạy: .venv/bin/python scripts/demo_simulation.py
"""

from heartrisk.config import MODELS_DIR
from heartrisk.risk import load_model, simulate

model = load_model(MODELS_DIR / "lifestyle_v1.json")

# Người giả định: nam 55 tuổi, BMI 30, đang hút thuốc, không tập thể dục, không ăn rau quả mỗi ngày
person = {"age": 55, "sex_male": 1, "bmi": 30.0, "smoking_status": "current",
          "physically_active": 0, "fruit_daily": 0, "veg_daily": 0}

scenarios = {
    "Bỏ thuốc lá": {"smoking_status": "former"},
    "Tập thể dục đều đặn": {"physically_active": 1},
    "Giảm BMI từ 30 xuống 25": {"bmi": 25.0},
    "Ăn rau và trái cây mỗi ngày": {"veg_daily": 1, "fruit_daily": 1},
    "Làm cả bốn việc trên": {"smoking_status": "former", "physically_active": 1, "bmi": 25.0,
                             "veg_daily": 1, "fruit_daily": 1},
}

current, _ = simulate(model, person, {})
print(f"Nguy cơ ước tính hiện tại: {current:.1%}\n")
print(f"{'Nếu…':<30} {'thì nguy cơ':>12} {'giảm tương đối':>16}")
for name, changes in scenarios.items():
    _, after = simulate(model, person, changes)
    print(f"{name:<30} {after:>12.1%} {(current - after) / current:>16.0%}")
print("\nLưu ý: ước tính từ dữ liệu cắt ngang, phản ánh tương quan chứ không phải nhân quả.")
