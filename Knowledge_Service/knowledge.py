"""SQLite-backed keyword index; database stays on this computer, never on NAS."""
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
import re
import sqlite3
import threading
import uuid
from extractors import allowed, extract, chunks, SKIP_DIRS


def now():
    return datetime.now(timezone.utc).isoformat()


def terms(text, query=False):
    result = []
    for part in re.findall(r'[a-zA-Z0-9_]+|[\u3400-\u9fff]+', text.lower()):
        if re.search(r'[\u3400-\u9fff]', part):
            if not query or len(part) == 1:
                result.extend(part)
            result.extend(part[i:i + 2] for i in range(len(part) - 1))
        else:
            result.append(part)
    return result


class KnowledgeStore:
    def __init__(self, base: Path, config: dict):
        self.base, self.config = Path(base), config
        self.data = self.base / 'data'
        self.data.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data / 'knowledge.sqlite3'
        self.scan_lock = threading.Lock()
        self.sources = {}
        for source in config['sources']:
            source = dict(source)
            path = Path(source['path'])
            source['root'] = (self.base / path).absolute() if not path.is_absolute() else path
            if source['id'] in self.sources:
                raise ValueError('资料来源id重复')
            self.sources[source['id']] = source
        with self.db() as db:
            db.executescript('''
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS documents (
                  id TEXT PRIMARY KEY, source_id TEXT, relative_path TEXT, path TEXT,
                  fingerprint TEXT, modified_ns INTEGER, size INTEGER, status TEXT,
                  error TEXT, truncated INTEGER, updated_at TEXT);
                CREATE TABLE IF NOT EXISTS chunks (
                  id INTEGER PRIMARY KEY, document_id TEXT, location TEXT, text TEXT);
                CREATE INDEX IF NOT EXISTS chunk_doc ON chunks(document_id);
                CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(tokens);
                CREATE TABLE IF NOT EXISTS scans (
                  id TEXT PRIMARY KEY, status TEXT, started_at TEXT, finished_at TEXT, report TEXT);
            ''')

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.db_path, timeout=30)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def _remove_chunks(self, db, doc_id):
        db.execute('DELETE FROM search_index WHERE rowid IN (SELECT id FROM chunks WHERE document_id=?)', (doc_id,))
        db.execute('DELETE FROM chunks WHERE document_id=?', (doc_id,))

    def scan(self):
        if not self.scan_lock.acquire(blocking=False):
            raise RuntimeError('已有索引任务正在运行')
        run_id = uuid.uuid4().hex
        report = {'indexed': 0, 'unchanged': 0, 'errors': 0, 'removed': 0, 'skipped': 0, 'sources': []}
        with self.db() as db:
            db.execute('INSERT INTO scans VALUES(?,?,?,?,?)', (run_id, 'running', now(), None, '{}'))
        try:
            budget = self.config.get('max_files_per_scan', 5000)
            for source_id, source in self.sources.items():
                root = source['root']
                summary = {'id': source_id, 'status': 'ok', 'files': 0, 'messages': []}
                report['sources'].append(summary)
                # Check listability, not just existence; offline NAS must never delete its index.
                try:
                    with os.scandir(root):
                        pass
                except OSError as exc:
                    summary.update(status='unavailable', messages=[str(exc)])
                    continue
                seen, walk_errors, complete = set(), [], True
                for parent, directories, files in os.walk(root, followlinks=False, onerror=walk_errors.append):
                    directories[:] = [d for d in directories if d.lower() not in SKIP_DIRS
                                      and not d.startswith('.') and not (Path(parent) / d).is_symlink()]
                    for filename in sorted(files):
                        path = Path(parent) / filename
                        if not allowed(path) or path.is_symlink():
                            report['skipped'] += 1
                            continue
                        try:
                            if not path.resolve().is_relative_to(root.resolve()):
                                report['skipped'] += 1
                                continue
                        except OSError:
                            complete = False
                            continue
                        if budget <= 0:
                            complete = False
                            break
                        budget -= 1
                        rel = str(path.relative_to(root))
                        doc_id = hashlib.sha256(f'{source_id}:{rel}'.encode()).hexdigest()[:32]
                        seen.add(doc_id)
                        summary['files'] += 1
                        try:
                            stat = path.stat()
                            with self.db() as db:
                                old = db.execute('SELECT * FROM documents WHERE id=?', (doc_id,)).fetchone()
                            if old and old['status'] == 'ready' and old['modified_ns'] == stat.st_mtime_ns and old['size'] == stat.st_size:
                                report['unchanged'] += 1
                                continue
                            if stat.st_size > self.config.get('max_file_mb', 30) * 1024 * 1024:
                                raise ValueError('文件超过大小上限')
                            digest = hashlib.sha256(path.read_bytes()).hexdigest()
                            sections, truncated = extract(path, self.config.get('max_document_chars', 1000000))
                            after = path.stat()
                            if (after.st_mtime_ns, after.st_size) != (stat.st_mtime_ns, stat.st_size):
                                raise ValueError('读取期间文件发生变化，下次扫描重试')
                            with self.db() as db:
                                self._remove_chunks(db, doc_id)
                                db.execute('INSERT OR REPLACE INTO documents VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                                           (doc_id, source_id, rel, str(path), digest, stat.st_mtime_ns, stat.st_size,
                                            'ready', '', int(truncated), now()))
                                for location, text in chunks(sections):
                                    row = db.execute('INSERT INTO chunks(document_id,location,text) VALUES(?,?,?)',
                                                     (doc_id, location, text))
                                    db.execute('INSERT INTO search_index(rowid,tokens) VALUES(?,?)',
                                               (row.lastrowid, ' '.join(terms(rel + ' ' + text))))
                            report['indexed'] += 1
                        except Exception as exc:
                            report['errors'] += 1
                            with self.db() as db:
                                self._remove_chunks(db, doc_id)
                                db.execute('INSERT OR REPLACE INTO documents VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                                           (doc_id, source_id, rel, str(path), '', 0, 0, 'error', str(exc)[:1000], 0, now()))
                    if not complete:
                        break
                if walk_errors:
                    complete = False
                    summary['messages'].extend(str(e) for e in walk_errors[:5])
                if not complete:
                    summary['status'] = 'partial'
                    summary['messages'].append('扫描未覆盖整个目录；保留未访问文件的索引。达到数量上限时请缩小资料目录或提高上限。')
                else:
                    with self.db() as db:
                        old_ids = db.execute('SELECT id FROM documents WHERE source_id=?', (source_id,)).fetchall()
                        for row in old_ids:
                            if row['id'] not in seen:
                                self._remove_chunks(db, row['id'])
                                db.execute('DELETE FROM documents WHERE id=?', (row['id'],))
                                report['removed'] += 1
            with self.db() as db:
                db.execute('UPDATE scans SET status=?,finished_at=?,report=? WHERE id=?',
                           ('completed', now(), json.dumps(report, ensure_ascii=False), run_id))
            return {'id': run_id, **report}
        except Exception as exc:
            with self.db() as db:
                report['fatal_error'] = str(exc)
                db.execute('UPDATE scans SET status=?,finished_at=?,report=? WHERE id=?',
                           ('failed', now(), json.dumps(report, ensure_ascii=False), run_id))
            raise
        finally:
            self.scan_lock.release()

    def search(self, query, source_id=None, limit=8):
        tokens = list(dict.fromkeys(terms(query, query=True)))[:80]
        if not tokens:
            return []
        expression = ' OR '.join('"' + t.replace('"', '""') + '"' for t in tokens)
        active = [source_id] if source_id in self.sources else list(self.sources) if source_id is None else []
        if not active:
            return []
        placeholders = ','.join('?' for _ in active)
        with self.db() as db:
            rows = db.execute(f'''SELECT c.id AS chunk_id,c.text,c.location,d.id AS document_id,
                d.source_id,d.relative_path,d.path,d.updated_at,d.truncated,
                bm25(search_index) AS rank FROM search_index
                JOIN chunks c ON c.id=search_index.rowid JOIN documents d ON d.id=c.document_id
                WHERE search_index MATCH ? AND d.status='ready' AND d.source_id IN ({placeholders})
                ORDER BY rank LIMIT ?''', (expression, *active, limit)).fetchall()
        return [dict(row) for row in rows]

    def documents(self, limit=100, offset=0):
        active = list(self.sources)
        if not active:
            return []
        with self.db() as db:
            return [dict(r) for r in db.execute(
                f'SELECT * FROM documents WHERE source_id IN ({",".join("?" for _ in active)}) ORDER BY relative_path LIMIT ? OFFSET ?',
                (*active, limit, offset))]

    def status(self):
        active = list(self.sources)
        with self.db() as db:
            counts = {}
            if active:
                counts = {row['status']: row['n'] for row in db.execute(
                    f'SELECT status,count(*) AS n FROM documents WHERE source_id IN ({",".join("?" for _ in active)}) GROUP BY status', active)}
            last = db.execute('SELECT * FROM scans ORDER BY started_at DESC LIMIT 1').fetchone()
        scan = dict(last) if last else None
        if scan:
            scan['report'] = json.loads(scan['report'])
            if scan['status'] == 'running' and not self.scan_lock.locked():
                scan['status'] = 'interrupted'
        return {'counts': counts, 'scanning': self.scan_lock.locked(), 'last_scan': scan,
                'sources': [{k: v for k, v in s.items() if k != 'root'} for s in self.sources.values()],
                'retrieval': 'keyword-bm25', 'cloud_calls': False}
