# -*- coding: utf-8 -*-
import re, hashlib
from pathlib import Path
import pypdf
base = Path(r"D:\Fellow\差旅报销\Invoice & Travel")
a = base / r"2026-11\E166.2 11-2.pdf"
b = base / r"已用发票\E166.20 11-02.pdf"
RE = re.compile(r"(?<!\d)(\d{20})(?!\d)")
def info(p):
    t = "".join((pg.extract_text() or "") for pg in pypdf.PdfReader(str(p)).pages)
    return dict(size=p.stat().st_size, sha=hashlib.sha256(p.read_bytes()).hexdigest(),
                nums=sorted(set(RE.findall(t))), text=re.sub(r"\s+"," ",t).strip(),
                mtime=p.stat().st_mtime)
A, B = info(a), info(b)
print("A:", a.relative_to(base))
print("   发票号:", A["nums"], " 大小:", A["size"], " sha:", A["sha"][:16])
print("B:", b.relative_to(base))
print("   发票号:", B["nums"], " 大小:", B["size"], " sha:", B["sha"][:16])
print("文本完全相同:", A["text"] == B["text"])
print("文本长度: A=%d B=%d" % (len(A["text"]), len(B["text"])))
if A["text"] != B["text"]:
    import difflib
    d = [x for x in difflib.unified_diff(A["text"].split(" "), B["text"].split(" "), lineterm="", n=1)]
    print("差异片段:", " ".join(d[:40]))
