# -*- coding: utf-8 -*-
import re, hashlib
from pathlib import Path
from collections import defaultdict, Counter
import pypdf

root = Path(r"D:\Fellow\差旅报销\Invoice & Travel\2026-11")
out  = Path(r"D:\Ai\backup\_dupcheck\report2.txt")
L = []
def w(s=""): L.append(str(s))

files = sorted([p for p in root.rglob("*") if p.is_file()], key=lambda p: str(p).lower())

RE_20 = re.compile(r"(?<!\d)(\d{20})(?!\d)")
RE_AMT = re.compile(r"[¥￥]\s*([0-9][0-9,]*\.\d{2})")
RE_DT  = re.compile(r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日")

rows = []
for p in files:
    rel = str(p.relative_to(root))
    rec = dict(path=rel, size=p.stat().st_size, sha=hashlib.sha256(p.read_bytes()).hexdigest(),
               nums=[], amts=[], dates=[], nlabel=0, textlen=0, err=None)
    if p.suffix.lower() == ".pdf":
        try:
            t = "".join((pg.extract_text() or "") for pg in pypdf.PdfReader(str(p)).pages)
            rec["textlen"] = len(t)
            rec["nlabel"]  = t.count("发票号码")
            rec["nums"]    = sorted(set(RE_20.findall(t)))
            rec["amts"]    = RE_AMT.findall(t)
            rec["dates"]   = sorted(set(f"{a}-{int(b):02d}-{int(c):02d}" for a,b,c in RE_DT.findall(t)))
        except Exception as e:
            rec["err"] = str(e)[:100]
    rows.append(rec)

w(f"目录: {root}")
w(f"文件数: {len(files)}  (PDF {sum(1 for r in rows if r['path'].lower().endswith('.pdf'))}, "
  f"图片 {sum(1 for r in rows if r['path'].lower().endswith(('.png','.jpg','.jpeg')))})")
w("")
w("="*118)
w("逐文件明细")
w("="*118)
w(f"{'#':>2}  {'文件':<46} {'发票号个数':>6} {'标签数':>5}  发票号 / 金额 / 日期")
for i, r in enumerate(rows, 1):
    tag = f"{len(r['nums'])}" if r["textlen"] else "-"
    w(f"{i:>2}  {r['path'][:46]:<46} {tag:>6} {r['nlabel']:>5}  {' '.join(r['nums']) if r['nums'] else ''}")
    if r["amts"]: w(f"      金额: {', '.join(r['amts'])}")
    if r["dates"]: w(f"      日期: {', '.join(r['dates'])}")
    if r["err"]: w(f"      ! {r['err']}")

# ---- 查重 ----
num2files = defaultdict(set)
num_count = Counter()
for r in rows:
    for n in r["nums"]:
        num2files[n].add(r["path"]); num_count[n] += 1

w("")
w("="*118)
w("查重结果")
w("="*118)
allnums = [n for r in rows for n in r["nums"]]
w(f"发票号出现次数: 总计 {len(allnums)} 个, 去重后 {len(set(allnums))} 个")

cross = {n: sorted(v) for n, v in num2files.items() if len(v) > 1}
w(f"\n[A] 跨文件重复的发票号: {len(cross)} 个")
for n, v in cross.items():
    w(f"    {n}")
    for f in v: w(f"        - {f}")

inner = {n: c for n, c in num_count.items() if c > 1 and len(num2files[n]) == 1}
w(f"\n[B] 同一文件内重复出现的发票号: {len(inner)} 个")
for n, c in inner.items():
    w(f"    {n} x{c}  ->  {sorted(num2files[n])}")

hashes = defaultdict(list)
for r in rows: hashes[r["sha"]].append(r["path"])
hdup = {h: v for h, v in hashes.items() if len(v) > 1}
w(f"\n[C] 文件内容完全相同(SHA256): {len(hdup)} 组")
for h, v in hdup.items():
    w(f"    {h[:16]}...  {v}")

# 金额+日期组合
amt_date = defaultdict(list)
for r in rows:
    if r["amts"] and r["dates"]:
        amt_date[(tuple(sorted(r["amts"])), tuple(r["dates"]))].append(r["path"])
adup = {k: v for k, v in amt_date.items() if len(v) > 1}
w(f"\n[D] 金额组合+日期完全一致的不同文件: {len(adup)} 组")
for k, v in adup.items():
    w(f"    金额={k[0]} 日期={k[1]}")
    for f in v: w(f"        - {f}")

# 无号文件
nonum = [r["path"] for r in rows if not r["nums"]]
w(f"\n[E] 未能提取到发票号的文件: {len(nonum)}")
for f in nonum: w(f"    - {f}")

out.write_text("\n".join(L), encoding="utf-8")
print("ok ->", out)
