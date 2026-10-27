"""Chuyển BRFSS từ định dạng SAS XPT sang Parquet để Spark đọc nhanh.

Đọc từng khối 50.000 dòng nên không cần nạp cả file vào RAM.
Chạy: .venv/bin/python scripts/convert_brfss_xpt_to_parquet.py [năm]   (mặc định 2015)
"""

import sys

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from heartrisk.config import BRFSS_RAW_DIR, INTERIM_DIR

year = sys.argv[1] if len(sys.argv) > 1 else "2015"
src = BRFSS_RAW_DIR / f"LLCP{year}.XPT"
dst = INTERIM_DIR / f"brfss_{year}.parquet"
INTERIM_DIR.mkdir(parents=True, exist_ok=True)


def arrow_schema(df: pd.DataFrame) -> pa.Schema:
    """Biến số của SAS luôn là float64 (giá trị thiếu thành NaN), biến chữ thành string."""
    return pa.schema([
        pa.field(col, pa.float64() if pd.api.types.is_numeric_dtype(df[col]) else pa.string())
        for col in df.columns
    ])


rows = 0
schema = None
writer = None
with pd.read_sas(src, format="xport", chunksize=50_000, encoding="latin-1") as reader:
    for chunk in reader:
        if schema is None:
            schema = arrow_schema(chunk)
            writer = pq.ParquetWriter(dst, schema, compression="zstd")
        writer.write_table(pa.Table.from_pandas(chunk, schema=schema, preserve_index=False))
        rows += len(chunk)
        print(f"  đã chuyển {rows:,} dòng", flush=True)
writer.close()

print(f"Đã ghi {dst.name}: {rows:,} dòng, {len(schema)} cột, {dst.stat().st_size / 1e6:.1f} MB")
