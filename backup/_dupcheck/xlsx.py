# -*- coding: utf-8 -*-
from pathlib import Path
from collections import Counter
import openpyxl

p = Path(r"D:\Fellow\差旅报销\Invoice & Travel\2026-11\Ben Expense Report 2026-11.xlsx")
wb = openpyxl.load_workbook(str(p), data_only=True)
L = []
def w(s=""): L.append(str(s))
w(f"工作簿: {p.name}  工作表: {wb.sheetnames}")
for ws in wb.worksheets:
    w("")
    w("=" * 100)
    w(f"[{ws.title}]  {ws.max_row} 行 x {ws.max_column} 列")
    w("=" * 100)
    for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row, 80), values_only=True):
        cells = [("" if c is None else str(c)) for c in row]
        if any(c.strip() for c in cells):
            w(" | ".join(cells))
Path(r"D:\Ai\backup\_dupcheck\xlsx_dump.txt").write_text("\n".join(L), encoding="utf-8")
print("ok")
