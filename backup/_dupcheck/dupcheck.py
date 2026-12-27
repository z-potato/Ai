# -*- coding: utf-8 -*-
import sys, re, hashlib, json
from pathlib import Path
from collections import defaultdict
import pypdf

root = Path(r"D:\Fellow\差旅报销\Invoice & Travel\2026-11")
out = Path(r"D:\Ai\backup\_dupcheck\report.txt")
lines = []
def w(s=""):
    lines.append(str(s))

files = sorted([p for p in root.rglob("*") if p.is_file()], key=lambda p: str(p))
w(f"目录: {root}")
w(f"文件数: {len(files)}")
w("")

# ---------- 1. 先看样例文本结构 ----------
w("=" * 110)
w("样例文本（用于校准字段）")
w("=" * 110)
for name in ["E134.00 10-18.pdf", "01_124400006981024380_a1b12c39ff8a48a9b6b48d7c6746f27f.pdf", "flight.pdf"]:
    hits = [p for p in files if p.name == name]
    if not hits: continue
    p = hits[0]
    try:
        t = "".join((pg.extract_text() or "") for pg in pypdf.PdfReader(str(p)).pages)
    except Exception as e:
        w(f"[{p.name}] 解析失败: {e}"); continue
    w(f"--- {p.parent.name}/{p.name}  ({len(t)} chars)")
    w(t[:700])
    w("")

# ---------- 2. 提取字段 ----------
RE_NUM  = re.compile(r"(?:发票号码|数电票号码|发票号)\s*[:：]?\s*(\d{8,24})")
RE_NUM2 = re.compile(r"\b(\d{20})\b")
RE_AMT  = re.compile(r"价税合计\s*(?:[（(]\s*小写\s*[)）])?\s*[:：]?\s*[¥￥]?\s*([0-9][0-9,]*\.\d{2})")
RE_AMT2 = re.compile(r"[（(]\s*小写\s*[)）]\s*[:：]?\s*[¥￥]?\s*([0-9][0-9,]*\.\d{2})")
RE_DATE = re.compile(r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日")
RE_SELLER = re.compile(r"销售方[^\n]{0,12}?名称\s*[:：]?\s*([^\s\n]{2,40})")

rows = []
for p in files:
    rec = {"path": str(p.relative_to(root)), "name": p.name, "size": p.stat().st_size,
           "sha": hashlib.sha256(p.read_bytes()).hexdigest(), "num": None, "amt": None,
           "date": None, "seller": None, "text_len": 0, "err": None}
    if p.suffix.lower() == ".pdf":
        try:
            t = "".join((pg.extract_text() or "") for pg in pypdf.PdfReader(str(p)).pages)
            rec["text_len"] = len(t)
            flat = re.sub(r"\s+", " ", t)
            m = RE_NUM.search(flat) or RE_NUM2.search(flat)
            if m: rec["num"] = m.group(1)
            m = RE_AMT.search(flat) or RE_AMT2.search(flat)
            if m: rec["amt"] = m.group(1).replace(",", "")
            m = RE_DATE.search(flat)
            if m: rec["date"] = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
            m = RE_SELLER.search(flat)
            if m: rec["seller"] = m.group(1)
        except Exception as e:
            rec["err"] = str(e)[:80]
    rows.append(rec)

w("=" * 110)
w("逐个文件提取结果")
w("=" * 110)
w(f"{'#':>2} {'文件':<52} {'发票号':<22} {'金额':>10} {'日期':<12} {'销售方'}")
for i, r in enumerate(rows, 1):
    w(f"{i:>2} {r['path'][:52]:<52} {str(r['num'] or '-'):<22} {str(r['amt'] or '-'):>10} {str(r['date'] or '-'):<12} {r['seller'] or '-'}")
    if r["err"]: w(f"   ! 解析错误: {r['err']}")

# ---------- 3. 查重 ----------
def group(keyfn, label):
    g = defaultdict(list)
    for r in rows:
        k = keyfn(r)
        if k: g[k].append(r)
    dups = {k: v for k, v in g.items() if len(v) > 1}
    w("")
    w(f"--- 按{label}查重: {len(dups)} 组重复")
    for k, v in dups.items():
        w(f"  [{label}={k}]")
        for r in v:
            w(f"     {r['path']}  ({r['size']/1024:.1f} KB, 金额={r['amt']}, 日期={r['date']})")
    return dups

d_hash = group(lambda r: r["sha"], "文件内容SHA256")
d_num  = group(lambda r: r["num"], "发票号码")
d_amt  = group(lambda r: (r["amt"], r["date"], r["seller"]) if r["amt"] and r["date"] else None, "金额+日期+销售方")

out.write_text("\n".join(lines), encoding="utf-8")
print("report written:", out)
