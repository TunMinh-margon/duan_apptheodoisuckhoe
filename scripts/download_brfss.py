"""Tải dữ liệu BRFSS của CDC và giải nén file XPT vào data/raw/brfss/.

Chạy: .venv/bin/python scripts/download_brfss.py [năm]   (mặc định 2015)
"""

import shutil
import ssl
import sys
import urllib.request
import zipfile

import certifi

from heartrisk.config import BRFSS_RAW_DIR

year = sys.argv[1] if len(sys.argv) > 1 else "2015"
url = f"https://www.cdc.gov/brfss/annual_data/{year}/files/LLCP{year}XPT.zip"
zip_path = BRFSS_RAW_DIR / f"LLCP{year}XPT.zip"
xpt_path = BRFSS_RAW_DIR / f"LLCP{year}.XPT"

BRFSS_RAW_DIR.mkdir(parents=True, exist_ok=True)
if not zip_path.exists():
    print(f"Tải {url}")
    context = ssl.create_default_context(cafile=certifi.where())
    tmp_path = zip_path.with_suffix(".part")
    with urllib.request.urlopen(url, context=context) as resp, open(tmp_path, "wb") as out:
        shutil.copyfileobj(resp, out)
    tmp_path.rename(zip_path)
print(f"{zip_path.name}: {zip_path.stat().st_size / 1e6:.1f} MB")

with zipfile.ZipFile(zip_path) as zf:
    # Tên file trong zip của CDC có thể kèm dấu cách ở cuối, ví dụ "LLCP2015.XPT "
    member = next(m for m in zf.namelist() if m.strip().upper().endswith(".XPT"))
    with zf.open(member) as src, open(xpt_path, "wb") as dst:
        shutil.copyfileobj(src, dst)
print(f"Giải nén {member!r} thành {xpt_path.name}: {xpt_path.stat().st_size / 1e6:.1f} MB")
