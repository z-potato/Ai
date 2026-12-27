# -*- coding: utf-8 -*-
import hashlib
from pathlib import Path
base = Path(r"D:\Fellow\差旅报销\Invoice & Travel")
rel_all = [
 r"2026-11\已用\S320.30 09-18.pdf",
 r"2026-10\S320.30 09-18.pdf",
 r"2026-9\已用\sam\320.3.pdf",
 r"2026-11\E166.2 11-2.pdf",
 r"已用发票\E166.20 11-02.pdf",
]
L=[]
def w(s=""): L.append(str(s))
w("=== S320.30 / E166.20 相关副本 ===")
for rel in rel_all:
    p = base/rel
    if p.exists():
        b=p.read_bytes()
        w(f"{rel:<40} {len(b)/1024:7.1f} KB  sha={hashlib.sha256(b).hexdigest()[:16]}")
    else:
        w(f"{rel:<40} 缺失")
w("")
w("=== 2026-10 与 2026-9 目录概况 ===")
for d in [r"2026-10", r"2026-9"]:
    p=base/d
    fs=list(p.rglob("*.pdf"))
    w(f"{d}: {len(fs)} 个 PDF; 子目录: {sorted({str(f.parent.relative_to(p)) for f in fs})}")
Path(r"D:\Ai\backup\_dupcheck\pairs2.txt").write_text("\n".join(L), encoding="utf-8")
print("ok")
