# -*- coding: utf-8 -*-
from pathlib import Path
import openpyxl
p = Path(r"D:\Fellow\差旅报销\Invoice & Travel\2026-11\Ben Expense Report 2026-11.xlsx")
print("文件修改时间:", __import__("datetime").datetime.fromtimestamp(p.stat().st_mtime))
wb = openpyxl.load_workbook(str(p), data_only=True)
ws = wb["Expense"]
rows = []
for r in ws.iter_rows(min_row=1, max_row=ws.max_row, values_only=True):
    c = ["" if x is None else str(x) for x in r]
    if any(v.strip() for v in c): rows.append(" | ".join(c[:5]))
print("行数:", len(rows))
for x in rows:
    print(" ", x)
