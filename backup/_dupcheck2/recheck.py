# -*- coding: utf-8 -*-
import re, hashlib, datetime
from pathlib import Path
from collections import defaultdict, Counter
import pypdf

TARGET = Path(r"D:\Fellow\差旅报销\Invoice & Travel\2026-11")
BASE   = Path(r"D:\Fellow\差旅报销\Invoice & Travel")
OUT    = Path(r"D:\Ai\backup\_dupcheck2\report.txt")
RE20   = re.compile(r"(?<!\d)(\d{20})(?!\d)")
REAMT  = re.compile(r"[¥￥]\s*([0-9][0-9,]*\.\d{2})")
REDT   = re.compile(r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日")

L=[]
def w(s=""): L.append(str(s))

scan_t = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
w(f"扫描时刻: {scan_t}")
w(f"目录: {TARGET}")
w(f"目录修改时间: {datetime.datetime.fromtimestamp(TARGET.stat().st_mtime):%Y-%m-%d %H:%M:%S}")

files = sorted([p for p in TARGET.rglob("*") if p.is_file()], key=lambda p: str(p).lower())
w(f"文件总数: {len(files)}")

rows=[]
for p in files:
    r = dict(rel=str(p.relative_to(TARGET)), ext=p.suffix.lower(), size=p.stat().st_size,
             mtime=datetime.datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d"),
             sha=hashlib.sha256(p.read_bytes()).hexdigest(),
             nums=[], amts=[], dates=[], nlabel=0, err=None)
    if r["ext"]==".pdf":
        try:
            t="".join((pg.extract_text() or "") for pg in pypdf.PdfReader(str(p)).pages)
            r["nlabel"]=t.count("发票号码")
            r["nums"]=sorted(set(RE20.findall(t)))
            r["amts"]=REAMT.findall(t)
            r["dates"]=sorted({f"{a}-{int(b):02d}-{int(c):02d}" for a,b,c in REDT.findall(t)})
        except Exception as e:
            r["err"]=str(e)[:80]
    rows.append(r)

w("")
w("="*120); w("一、逐文件明细"); w("="*120)
for i,r in enumerate(rows,1):
    w(f"{i:>2}. {r['rel']}")
    w(f"    {r['size']/1024:8.1f} KB  修改={r['mtime']}  sha={r['sha'][:12]}  发票号={len(r['nums'])} 个")
    if r["nums"]: w(f"    {', '.join(r['nums'])}")
    if r["amts"]: w(f"    金额: {', '.join(r['amts'])}")
    if r["dates"]: w(f"    日期: {', '.join(r['dates'])}")
    if r["err"]: w(f"    ! 解析失败: {r['err']}")

# ---------- 内部查重 ----------
w(""); w("="*120); w("二、2026-11 内部查重"); w("="*120)
allnums=[n for r in rows for n in r["nums"]]
w(f"发票总数 {len(allnums)}，去重后 {len(set(allnums))}")

num2files=defaultdict(set); numcount=Counter()
for r in rows:
    for n in r["nums"]:
        num2files[n].add(r["rel"]); numcount[n]+=1
cross={n:sorted(v) for n,v in num2files.items() if len(v)>1}
inner={n:c for n,c in numcount.items() if c>1 and len(num2files[n])==1}
w(f"\n[A] 同一发票号出现在多个文件: {len(cross)} 个")
for n,v in cross.items():
    w(f"    {n}"); [w(f"        - {x}") for x in v]
w(f"\n[B] 同一发票号在单个文件里重复: {len(inner)} 个")
for n,c in inner.items(): w(f"    {n} x{c} -> {sorted(num2files[n])}")

hd=defaultdict(list)
for r in rows: hd[r["sha"]].append(r["rel"])
hdup={h:v for h,v in hd.items() if len(v)>1}
w(f"\n[C] 文件内容完全相同(SHA256): {len(hdup)} 组")
for h,v in hdup.items(): w(f"    {h[:12]}… {v}")

# ---------- 跨目录查重 ----------
w(""); w("="*120); w("三、与其它目录交叉查重（全树 PDF）"); w("="*120)
nov=set(allnums)
hits=[]; scanned=0
for p in BASE.rglob("*.pdf"):
    if TARGET in p.parents: continue
    scanned+=1
    try:
        t="".join((pg.extract_text() or "") for pg in pypdf.PdfReader(str(p)).pages)
    except Exception:
        continue
    inter=set(RE20.findall(t)) & nov
    if inter: hits.append((str(p.relative_to(BASE)), sorted(inter)))
w(f"扫描其它目录 PDF: {scanned} 份，命中 {len(hits)} 处")
for path,nums in sorted(hits):
    w(f"    {path}")
    w(f"        共享发票号: {', '.join(nums)}")

# ---------- 其它 ----------
w(""); w("="*120); w("四、其它提示"); w("="*120)
nonum=[r["rel"] for r in rows if not r["nums"]]
w(f"未能提取发票号的文件 ({len(nonum)}):")
for x in nonum: w(f"    - {x}")
outmon=[(r["rel"], r["dates"]) for r in rows if r["dates"] and not r["dates"][0].startswith("2026-11")]
w(f"\n开票日期不在 2026-11 的文件 ({len(outmon)}):")
for x,d in outmon: w(f"    - {x}  -> {', '.join(d)}")
multi=[(r["rel"], len(r["nums"])) for r in rows if len(r["nums"])>1]
w(f"\n一个文件含多张发票 ({len(multi)}):")
for x,c in multi: w(f"    - {x}  -> {c} 张")

OUT.write_text("\n".join(L), encoding="utf-8")
print("done")
