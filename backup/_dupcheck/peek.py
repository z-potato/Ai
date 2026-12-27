# -*- coding: utf-8 -*-
import sys
from pathlib import Path
import pypdf

root = Path(r"D:\Fellow\差旅报销\Invoice & Travel\2026-11")
samples = [
    root / "E134.00 10-18.pdf",
    root / "通行费电子发票" / "pdf" / "01_124400006981024380_a1b12c39ff8a48a9b6b48d7c6746f27f.pdf",
    root / "已用" / "flight" / "flight.pdf",
    root / "已用" / "taxi" / "taxi 241.7.pdf",
]
for p in samples:
    print("=" * 100)
    print(p.name)
    try:
        r = pypdf.PdfReader(str(p))
        t = "".join((pg.extract_text() or "") for pg in r.pages)
        print(f"  pages={len(r.pages)} chars={len(t)}")
        print("  --- 前 500 字 ---")
        print("  " + t[:500].replace("\n", "\n  "))
    except Exception as e:
        print("  ERROR:", e)
