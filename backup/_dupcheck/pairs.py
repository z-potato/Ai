# -*- coding: utf-8 -*-
import hashlib
from pathlib import Path

base = Path(r"D:\Fellow\差旅报销\Invoice & Travel")
pairs = [
    (r"2026-11\E134.00 10-18.pdf",            r"2026-10\E134.00 10-18.pdf"),
    (r"2026-11\S141.61 10-20.pdf",            r"2026-10\S141.61 10-20.pdf"),
    (r"2026-11\S1989.79 11-02.pdf",           r"2026-10\S1989.79 11-02.pdf"),
    (r"2026-11\S320.30 09-18.pdf",            r"2026-10\S320.30 09-18.pdf"),
    (r"2026-11\S320.30 09-18.pdf",            r"2026-9\已用\sam\320.3.pdf"),
    (r"2026-11\S63.90 10-22.pdf",             r"2026-10\S63.9 10-22.pdf"),
    (r"2026-11\E166.2 11-2.pdf",              r"已用发票\E166.20 11-02.pdf"),
]
L=[]
def w(s=""): L.append(str(s))
def info(rel):
    p = base / rel
    if not p.exists(): return None
    b = p.read_bytes()
    return dict(rel=rel, size=len(b), sha=hashlib.sha256(b).hexdigest(), mtime=p.stat().st_mtime, p=p)

w(f"{'11月文件':<30} {'其他位置':<34} {'大小一致':>8} {'内容一致':>8}  其他位置修改时间")
w("-"*130)
for a_rel, b_rel in pairs:
    a, b = info(a_rel), info(b_rel)
    if not a or not b:
        w(f"{a_rel:<30} {b_rel:<34} {'缺失':>8}")
        continue
    import datetime
    mt = datetime.datetime.fromtimestamp(b["mtime"]).strftime("%Y-%m-%d %H:%M")
    w(f"{a_rel:<30} {b_rel:<34} {str(a['size']==b['size']):>8} {str(a['sha']==b['sha']):>8}  {mt}")
    w(f"     11月: {a['size']/1024:.1f} KB  sha={a['sha'][:16]}")
    w(f"     其他: {b['size']/1024:.1f} KB  sha={b['sha'][:16]}")
Path(r"D:\Ai\backup\_dupcheck\pairs.txt").write_text("\n".join(L), encoding="utf-8")
print("ok")
