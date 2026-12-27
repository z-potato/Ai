"""批量下载并校验PDF（草案，未执行）。

download_all(items, root) -> dict[str, list[dict]]
每个item: id, relative_path, expected_size, url
成功记录: id, relative_path, status='ok', pages, sha256, bytes
失败记录: id, relative_path, status='failed', error=异常类型名
不打印或持久化url。
"""
from __future__ import annotations

import hashlib
import os
import re
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fitz  # PyMuPDF

_TIMEOUT = 120
_CHUNK = 1 << 16
_ID_RE = re.compile(r"[A-Za-z0-9_-]+")


def _safe_target(root: Path, rel: str) -> Path:
    """解析目标，拒绝绝对路径和'..'，确保严格位于root内。"""
    if not rel or os.path.isabs(rel) or Path(rel).is_absolute():
        raise ValueError("invalid_relative_path")
    parts = Path(rel).parts
    if any(p in ("..", "", ".") for p in parts):
        raise ValueError("invalid_relative_path")
    target = (root / Path(rel)).resolve()
    root_r = root.resolve()
    if target == root_r or root_r not in target.parents:
        raise ValueError("path_escape")
    return target


def _download_one(item: dict, root: Path) -> dict:
    ident = item.get("id")
    rel = item.get("relative_path")
    result = {"id": ident, "relative_path": rel, "status": "failed",
              "error": None}
    part = None
    owned = False
    try:
        target = _safe_target(root, rel)
        expected = int(item["expected_size"])
        url = item["url"]
        if target.exists():
            raise FileExistsError("target_exists")
        target.parent.mkdir(parents=True, exist_ok=True)
        if not isinstance(ident, str) or _ID_RE.fullmatch(ident) is None:
            raise ValueError("invalid_id")
        part = target.with_name("." + ident + ".part")
        if part.exists():
            raise FileExistsError("part_exists")

        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
            code = getattr(resp, "status", None) or resp.getcode()
            if code != 200:
                raise OSError("http_%s" % code)
            head = resp.read(5)
            if head != b"%PDF-":
                raise ValueError("bad_pdf_header")
            h = hashlib.sha256()
            total = 0
            with open(part, "xb") as fh:
                owned = True
                fh.write(head)
                h.update(head)
                total += len(head)
                while True:
                    chunk = resp.read(_CHUNK)
                    if not chunk:
                        break
                    fh.write(chunk)
                    h.update(chunk)
                    total += len(chunk)
                    if total > expected:
                        raise ValueError("size_mismatch")
        if total != expected:
            raise ValueError("size_mismatch")

        doc = fitz.open(part)
        try:
            pages = doc.page_count
        finally:
            doc.close()
        if pages <= 0:
            raise ValueError("no_pages")

        if target.exists():
            raise FileExistsError("target_exists")
        os.rename(part, target)
        part = None
        result.update({"status": "ok", "pages": pages,
                       "sha256": h.hexdigest(), "bytes": total})
    except Exception as exc:  # noqa: BLE001
        result["error"] = type(exc).__name__
    finally:
        if owned and part is not None:
            try:
                if part.exists():
                    part.unlink()
            except OSError:
                pass
    return result


def download_all(items, root):
    """并发3线程下载所有items；返回{'results': [...]}，含全部成功与失败。"""
    root_path = Path(root)
    root_path.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    results = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(_download_one, it, root_path) for it in items]
        for fut in futures:
            try:
                r = fut.result()
            except Exception as exc:  # noqa: BLE001
                r = {"id": None, "relative_path": None,
                     "status": "failed", "error": type(exc).__name__}
            with lock:
                results.append(r)
    return {"results": results}
