"""Đường dẫn dùng chung cho toàn dự án."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
BRFSS_RAW_DIR = RAW_DIR / "brfss"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"

MODELS_DIR = ROOT / "models"
FIGURES_DIR = ROOT / "reports" / "figures"

# Bộ dữ liệu cũ (sinh ngẫu nhiên, không có tín hiệu): chỉ dùng cho phần kiểm định chất lượng dữ liệu
OLD_DATASET = RAW_DIR / "health_lifestyle_dataset.csv"

SEED = 42
