# -*- coding: utf-8 -*-
from pathlib import Path
import openpyxl
base = Path(r"D:\Fellow\差旅报销\Invoice & Travel")
L=[]
def w(s=""): L.append(str(s))
for rel in [r"2026-10\Ben Expense Report 2026-10.xlsx", r"2026-9\Ben Expense Report 2026-9.xlsx"]:
    p = base/rel
    w("="*100); w(rel); w("="*100)
    if not p.exists():
        w("  （不存在）"); continue
    wb = openpyxl.load_workbook(str(p), data_only=True)
    for ws in wb.worksheets:
        w(f"[{ws.title}] {ws.max_row} x {ws.max_column}")
        for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row,60), values_only=True):
            cells=[("" if c is None else str(c)) for c in row]
            if any(c.strip() for c in cells):
                w(" | ".join(cells))
        w("")
Path(r"D:\Ai\backup\_dupcheck\reports_9_10.txt").write_text("\n".join(L), encoding="utf-8")
print("ok")
