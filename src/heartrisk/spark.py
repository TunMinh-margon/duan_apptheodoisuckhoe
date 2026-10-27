"""Tạo SparkSession chạy local trên Mac."""

import os
import subprocess

from pyspark.sql import SparkSession


def _ensure_java_home(version: str = "17") -> None:
    """Đặt JAVA_HOME về JDK cần dùng nếu chưa được đặt (macOS)."""
    if os.environ.get("JAVA_HOME"):
        return
    try:
        result = subprocess.run(
            ["/usr/libexec/java_home", "-v", version],
            capture_output=True, text=True, check=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError):
        return
    os.environ["JAVA_HOME"] = result.stdout.strip()


def get_spark(app_name: str = "heartrisk", driver_memory: str = "6g") -> SparkSession:
    """SparkSession dùng mọi nhân CPU; máy 16 GB RAM nên để driver 6 GB."""
    _ensure_java_home()
    # Chỉ lắng nghe trên chính máy này: tránh hộp thoại tường lửa của macOS và lỗi khi đổi mạng Wi-Fi
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    return (
        SparkSession.builder.appName(app_name)
        .master("local[*]")
        .config("spark.driver.memory", driver_memory)
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.sql.shuffle.partitions", "16")
        .config("spark.sql.session.timeZone", "Asia/Ho_Chi_Minh")
        .config("spark.ui.showConsoleProgress", "false")  # thanh [Stage …] in đè lên kết quả của script
        .getOrCreate()
    )
