# -*- coding: utf-8 -*-
import re
from pathlib import Path
import pypdf
root = Path(r"D:\Fellow\差旅报销\Invoice & Travel\2026-11")
RE = re.compile(r"(?<!\d)(\d{20})(?!\d)")
nums, files = [], []
for p in sorted(root.rglob("*.pdf")):
    try:
        t = "".join((pg.extract_text() or "") for pg in pypdf.PdfReader(str(p)).pages)
        nums += RE.findall(t); files.append(str(p.relative_to(root)))
    except Exception:
        pass
print("PDF文件数:", len(files))
print("发票总数:", len(nums), " 唯一:", len(set(nums)))
