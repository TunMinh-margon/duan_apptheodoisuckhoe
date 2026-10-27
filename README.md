# Dự đoán nguy cơ bệnh tim mạch dựa trên lối sống với Apache Spark

Dự án cá nhân: phân tích dữ liệu sức khỏe – lối sống bằng Apache Spark, xây dựng mô hình hồi quy logistic ước tính nguy cơ bệnh tim mạch, và làm app giúp mọi người theo dõi sức khỏe, hiểu các yếu tố nguy cơ của mình và được nhắc nhở thay đổi lối sống.

> App chỉ hỗ trợ sàng lọc và nâng cao nhận thức, không thay thế chẩn đoán của bác sĩ.

## Cài đặt (macOS, PyCharm)

1. Cài JDK 17 (Eclipse Temurin), vì Spark 4 cần Java 17 trở lên. Tải bản `.tar.gz` cho macOS aarch64 từ adoptium.net rồi giải nén vào `~/Library/Java/JavaVirtualMachines/temurin-17.jdk` (không cần quyền quản trị), hoặc dùng bộ cài `.pkg`.
2. Tạo môi trường ảo và cài thư viện:

   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

3. Trong PyCharm: Settings → Project → Python Interpreter → chọn `.venv/bin/python`.
4. Kiểm tra môi trường:

   ```bash
   .venv/bin/python scripts/check_env.py
   ```

## Dữ liệu

- **BRFSS 2015 (CDC):** dữ liệu chính. Tải về rồi chuyển sang Parquet:

  ```bash
  .venv/bin/python scripts/download_brfss.py 2015
  .venv/bin/python scripts/convert_brfss_xpt_to_parquet.py 2015
  ```

- **`data/raw/health_lifestyle_dataset.csv`:** bộ dữ liệu cũ, chỉ dùng cho phần kiểm định chất lượng dữ liệu (xem `docs/kiem_dinh_du_lieu_cu.md`).

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `data/` | Dữ liệu gốc, trung gian và đã làm sạch (không đưa lên git) |
| `notebooks/` | Notebook phân tích |
| `src/heartrisk/` | Code dùng chung (đường dẫn, SparkSession) |
| `scripts/` | Script chạy từ dòng lệnh |
| `models/` | Mô hình xuất ra JSON cho app |
| `app/` | App theo dõi sức khỏe |
| `reports/figures/` | Biểu đồ cho báo cáo |
| `docs/` | Tài liệu dự án |
