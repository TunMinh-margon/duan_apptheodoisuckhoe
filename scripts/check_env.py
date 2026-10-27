"""Kiểm tra môi trường: Java, PySpark và đọc thử dữ liệu.

Chạy: .venv/bin/python scripts/check_env.py
"""

from heartrisk.config import INTERIM_DIR, OLD_DATASET
from heartrisk.spark import get_spark

spark = get_spark("check-env")
java_version = spark.sparkContext._jvm.java.lang.System.getProperty("java.version")
print(f"Spark {spark.version} | Java {java_version}")

df = spark.read.csv(str(OLD_DATASET), header=True, inferSchema=True)
print(f"Đọc thử {OLD_DATASET.name}: {df.count():,} dòng, {len(df.columns)} cột")

brfss_path = INTERIM_DIR / "brfss_2015.parquet"
if brfss_path.exists():
    brfss = spark.read.parquet(str(brfss_path))
    print(f"Đọc thử {brfss_path.name}: {brfss.count():,} dòng, {len(brfss.columns)} cột")

spark.stop()
