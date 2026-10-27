"""Tạo bảng BRFSS 2015 đã làm sạch và từ điển dữ liệu.

Chạy: .venv/bin/python scripts/build_brfss_clean.py
Đầu ra: data/processed/brfss_2015_clean.parquet và docs/tu_dien_du_lieu.md
"""

from pyspark.sql import functions as F

from heartrisk.brfss import VARIABLES, clean_brfss
from heartrisk.config import INTERIM_DIR, PROCESSED_DIR, ROOT
from heartrisk.spark import get_spark

spark = get_spark("build-brfss-clean")
raw = spark.read.parquet(str(INTERIM_DIR / "brfss_2015.parquet"))
clean = clean_brfss(raw).cache()

n_raw, n_clean = raw.count(), clean.count()
print(f"Dữ liệu gốc: {n_raw:,} người | có nhãn bệnh tim: {n_clean:,} người (bỏ {n_raw - n_clean:,} người thiếu nhãn)")

out = PROCESSED_DIR / "brfss_2015_clean.parquet"
clean.write.mode("overwrite").parquet(str(out))
print(f"Đã ghi {out.relative_to(ROOT)}")

# Tỷ lệ thiếu và giá trị trung bình (với biến có/không: tỷ lệ "có") của từng biến
summary = clean.select(
    *[F.avg(F.col(v.name).isNull().cast("double")).alias(f"{v.name}_missing") for v in VARIABLES],
    *[F.avg(v.name).alias(f"{v.name}_mean") for v in VARIABLES if v.kind != "category"],
).first().asDict()


def describe(v) -> str:
    if v.name == "state_fips":
        return f"{clean.select(v.name).distinct().count()} bang/vùng lãnh thổ"
    if v.kind == "category":
        counts = clean.where(F.col(v.name).isNotNull()).groupBy(v.name).count().collect()
        total = sum(r["count"] for r in counts)
        return ", ".join(f"{r[v.name]} {r['count'] / total:.1%}" for r in sorted(counts, key=lambda r: -r["count"]))
    mean = summary[f"{v.name}_mean"]
    return f"tỷ lệ 1: {mean:.1%}" if v.kind == "binary" else f"trung bình {mean:,.2f}"


lines = [
    "# Từ điển dữ liệu: BRFSS 2015 đã làm sạch",
    "",
    "File này do `scripts/build_brfss_clean.py` sinh ra, không sửa tay.",
    "",
    f"- **Nguồn:** BRFSS 2015 của CDC, {n_raw:,} người trả lời.",
    f"- **Bảng sạch:** `data/processed/brfss_2015_clean.parquet`, {n_clean:,} người có nhãn bệnh tim.",
    "- **Ý nghĩa mã gốc:** `docs/brfss/codebook15_llcp.pdf` và `docs/brfss/2015_calculated_variables_version4.pdf`.",
    "- **Vai trò:** target = nhãn; feature = có thể đưa vào mô hình và hỏi được trong app; "
    "descriptive = chỉ dùng để phân tích mô tả; design = phục vụ thiết kế khảo sát.",
    "- Tỷ lệ và trung bình dưới đây là **chưa có trọng số**, tức là tính trên mẫu khảo sát, chưa ước tính cho toàn dân số Mỹ.",
    "",
    "| Cột | Biến gốc | Ý nghĩa | Kiểu | Vai trò | Mã hóa | Thiếu | Giá trị tiêu biểu |",
    "|---|---|---|---|---|---|---|---|",
]
for v in VARIABLES:
    lines.append(
        f"| `{v.name}` | `{v.source}` | {v.label} | {v.kind} | {v.role} | {v.coding} "
        f"| {summary[f'{v.name}_missing']:.1%} | {describe(v)} |"
    )

doc = ROOT / "docs" / "tu_dien_du_lieu.md"
doc.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Đã ghi {doc.relative_to(ROOT)}")

spark.stop()
