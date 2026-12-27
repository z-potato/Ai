# -*- coding: utf-8 -*-
import re, json
from pathlib import Path
import pypdf

base = Path(r"D:\Fellow\差旅报销\Invoice & Travel")
RE_20 = re.compile(r"(?<!\d)(\d{20})(?!\d)")

target = base / "2026-11"
def nums_of(p):
    try:
        t = "".join((pg.extract_text() or "") for pg in pypdf.PdfReader(str(p)).pages)
        return set(RE_20.findall(t))
    except Exception:
        return set()

nov = {}
for p in target.rglob("*.pdf"):
    s = nums_of(p)
    if s: nov[str(p.relative_to(target))] = s
allnov = set().union(*nov.values()) if nov else set()

hits = []
scanned = 0
for p in base.rglob("*.pdf"):
    if target in p.parents:   # 跳过 2026-11 自己
        continue
    scanned += 1
    s = nums_of(p)
    if not s: continue
    inter = s & allnov
    if inter:
        hits.append({"other": str(p.relative_to(base)), "shared": sorted(inter)})

out = Path(r"D:\Ai\backup\_dupcheck\crossmonth.json")
out.write_text(json.dumps({"scanned": scanned, "nov_numbers": len(allnov), "hits": hits},
                          ensure_ascii=False, indent=2), encoding="utf-8")
print("scanned", scanned, "hits", len(hits))
