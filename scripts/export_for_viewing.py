"""Xuất dữ liệu BRFSS 2015 ra CSV để mở bằng Excel khi trình bày.

Chạy: .venv/bin/python scripts/export_for_viewing.py
Đầu ra (trong data/export/, không đưa lên git):
- brfss_2015_goc_mau_1000.csv: 1.000 dòng dữ liệu gốc của CDC, chỉ các biến dự án dùng, giữ nguyên mã số
- brfss_2015_sach.csv: toàn bộ bảng đã làm sạch (437.514 dòng), tên cột như trong code
- brfss_2015_xem_nhanh.csv: 300 dòng ngẫu nhiên, tiêu đề tiếng Việt, giá trị đã đổi thành chữ
"""

import shutil

import pandas as pd
from pyspark.sql import functions as F

from heartrisk.brfss import VARIABLES
from heartrisk.config import DATA_DIR, INTERIM_DIR, PROCESSED_DIR, ROOT, SEED
from heartrisk.spark import get_spark

EXPORT_DIR = DATA_DIR / "export"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)

spark = get_spark("export-for-viewing")
spark.sparkContext.setLogLevel("ERROR")

# 1. Mẫu dữ liệu gốc: các biến gốc mà dự án dùng, giữ nguyên mã của CDC
raw_cols = sorted({c.strip() for v in VARIABLES for c in v.source.split(",")})
raw = spark.read.parquet(str(INTERIM_DIR / "brfss_2015.parquet"))
sample = raw.select(raw_cols).limit(1000).toPandas()
# SAS lưu mọi số dạng 1.0, 2.0…; cột nào toàn số nguyên thì hiện thành 1, 2 cho dễ đọc.
# Gán từng cột: DataFrame.apply sẽ ép các cột về chung một kiểu số thực.
for c in sample.columns:
    if sample[c].dropna().mod(1).eq(0).all():
        sample[c] = sample[c].astype("Int64")
raw_path = EXPORT_DIR / "brfss_2015_goc_mau_1000.csv"
sample.to_csv(raw_path, index=False, encoding="utf-8-sig")
print(f"[1] {raw_path.relative_to(ROOT)}: {len(sample):,} dòng × {len(raw_cols)} cột (mã gốc của CDC)")

# 2. Bảng sạch đầy đủ: Spark ghi thành thư mục nhiều file part, gom về một phân vùng rồi đổi tên
clean = spark.read.parquet(str(PROCESSED_DIR / "brfss_2015_clean.parquet"))
tmp_dir = EXPORT_DIR / "_tmp_clean_csv"
clean.coalesce(1).write.mode("overwrite").option("header", True).csv(str(tmp_dir))
clean_path = EXPORT_DIR / "brfss_2015_sach.csv"
shutil.move(next(tmp_dir.glob("part-*.csv")), clean_path)
shutil.rmtree(tmp_dir)
print(f"[2] {clean_path.relative_to(ROOT)}: {clean.count():,} dòng × {len(clean.columns)} cột, "
      f"{clean_path.stat().st_size / 1e6:.1f} MB")

# 3. Bảng xem nhanh: tiêu đề tiếng Việt, giá trị bằng chữ, ô thiếu ghi rõ "(thiếu)"
yes_no = {1: "Có", 0: "Không"}
decode = {
    "sex_male": {1: "Nam", 0: "Nữ"},
    "smoking_status": {"current": "Đang hút", "former": "Đã bỏ", "never": "Chưa từng hút"},
    "diabetes": {0: "Không", 1: "Tiền tiểu đường", 2: "Tiểu đường"},
    "general_health": {1: "Rất tốt", 2: "Tốt", 3: "Khá", 4: "Trung bình", 5: "Kém"},
    "education": {1: "Chưa đi học", 2: "Lớp 1–8", 3: "Lớp 9–11", 4: "Tốt nghiệp THPT",
                  5: "Cao đẳng / đại học 1–3 năm", 6: "Tốt nghiệp đại học"},
    "income": {1: "Dưới 10.000 USD", 2: "10.000–15.000 USD", 3: "15.000–20.000 USD", 4: "20.000–25.000 USD",
               5: "25.000–35.000 USD", 6: "35.000–50.000 USD", 7: "50.000–75.000 USD", 8: "Từ 75.000 USD"},
}
shown = [v for v in VARIABLES if v.role != "design"]
quick = clean.orderBy(F.rand(SEED)).limit(300).toPandas()
view = pd.DataFrame()
for v in shown:
    col = quick[v.name]
    if v.name in decode:
        col = col.map(decode[v.name])
    elif v.kind == "binary":
        col = col.map(yes_no)
    elif col.dropna().mod(1).eq(0).all():
        col = col.astype("Int64")  # số ngày 5.0 → 5 (pandas đổi cột số nguyên có ô thiếu thành số thực)
    view[v.label] = col.astype("object").where(col.notna(), "(thiếu)")
quick_path = EXPORT_DIR / "brfss_2015_xem_nhanh.csv"
view.to_csv(quick_path, index=False, encoding="utf-8-sig")
print(f"[3] {quick_path.relative_to(ROOT)}: {len(view):,} dòng ngẫu nhiên × {len(shown)} cột, tiêu đề tiếng Việt")

spark.stop()
