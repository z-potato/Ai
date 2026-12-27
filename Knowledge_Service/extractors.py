"""Local, read-only document extraction. Never executes document macros or instructions."""
from pathlib import Path
import re
import zipfile
from xml.etree import ElementTree as ET

EXTENSIONS = {'.txt', '.md', '.csv', '.pdf', '.docx', '.xlsx', '.pptx'}
SKIP_DIRS = {'.git', '.svn', '.venv', 'venv', '__pycache__', 'node_modules',
             '$recycle.bin', '@recycle', '#recycle', '@eadir', '.ssh', 'models'}


def allowed(path: Path) -> bool:
    name = path.name.lower()
    return (path.suffix.lower() in EXTENSIONS and not name.startswith(('~$', '.', 'id_'))
            and not re.search(r'(^|[_. -])(secret|secrets|credentials|passwords?|tokens?|private[-_ ]?key)([_. -]|$)', name))


def check_archive(path: Path):
    if path.suffix.lower() in {'.docx', '.xlsx', '.pptx'}:
        with zipfile.ZipFile(path) as archive:
            if sum(i.file_size for i in archive.infolist()) > 150 * 1024 * 1024:
                raise ValueError('Office文件解压后过大，已跳过')


def extract(path: Path, max_chars: int):
    """Return (sections[{location,text}], truncated). Locators refer to source units."""
    check_archive(path)
    sections, used, truncated = [], 0, False

    def add(location, text):
        nonlocal used, truncated
        text = text.replace('\x00', '').strip()
        if not text:
            return True
        remaining = max_chars - used
        if remaining <= 0:
            truncated = True
            return False
        if len(text) > remaining:
            truncated = True
        sections.append({'location': location, 'text': text[:remaining]})
        used += min(len(text), remaining)
        return not truncated

    suffix = path.suffix.lower()
    if suffix in {'.txt', '.md', '.csv'}:
        raw = path.read_bytes()
        encodings = ('utf-16',) if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else ('utf-8-sig', 'gb18030')
        for encoding in encodings:
            try:
                text = raw.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError('无法识别文本编码')
        for line_no, line in enumerate(text.splitlines(), 1):
            if not add(f'行 {line_no}', line):
                break
    elif suffix == '.pdf':
        from pypdf import PdfReader
        reader = PdfReader(path)
        if reader.is_encrypted:
            raise ValueError('加密PDF需要先解密')
        for number, page in enumerate(reader.pages, 1):
            if not add(f'第 {number} 页', page.extract_text() or ''):
                break
    elif suffix == '.docx':
        from docx import Document
        doc = Document(path)
        for number, paragraph in enumerate(doc.paragraphs, 1):
            if not add(f'段落 {number}', paragraph.text):
                break
        if not truncated:
            for ti, table in enumerate(doc.tables, 1):
                for ri, row in enumerate(table.rows, 1):
                    if not add(f'表 {ti} 行 {ri}', ' | '.join(c.text for c in row.cells)):
                        break
                if truncated:
                    break
    elif suffix == '.xlsx':
        from openpyxl import load_workbook
        workbook = load_workbook(path, read_only=True, data_only=False)
        try:
            for sheet in workbook:
                for ri, row in enumerate(sheet.iter_rows(values_only=True), 1):
                    if not add(f'{sheet.title} 行 {ri}', ' | '.join('' if v is None else str(v) for v in row)):
                        break
                if truncated:
                    break
        finally:
            workbook.close()
    elif suffix == '.pptx':
        with zipfile.ZipFile(path) as archive:
            slides = sorted((n for n in archive.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)),
                            key=lambda n: int(re.search(r'slide(\d+)\.xml', n).group(1)))
            for number, filename in enumerate(slides, 1):
                root = ET.fromstring(archive.read(filename))
                text = '\n'.join(n.text or '' for n in root.iter() if n.tag.endswith('}t'))
                if not add(f'幻灯片 {number}', text):
                    break
    if not sections:
        raise ValueError('未提取到文字；扫描件或图片需要OCR（本版尚未接入）')
    return sections, truncated


def chunks(sections, size=1000, overlap=120):
    """Pack short source units; split long units with overlap."""
    pending, locations = [], []
    length = 0
    for section in sections:
        text, loc = section['text'], section['location']
        if pending and length + len(text) > size:
            yield ' → '.join(dict.fromkeys([locations[0], locations[-1]])), '\n'.join(pending)
            pending, locations, length = [], [], 0
        if len(text) > size:
            for start in range(0, len(text), size - overlap):
                yield loc, text[start:start + size]
                if start + size >= len(text):
                    break
        else:
            pending.append(text)
            locations.append(loc)
            length += len(text) + 1
    if pending:
        yield ' → '.join(dict.fromkeys([locations[0], locations[-1]])), '\n'.join(pending)
