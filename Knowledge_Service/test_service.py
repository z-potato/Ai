from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest
import zipfile

from fastapi.testclient import TestClient
from extractors import extract, allowed
from knowledge import KnowledgeStore
from server import create_app

TOKEN = 'test-only-token-with-at-least-24-chars'


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.root = self.base / 'docs'
        self.root.mkdir()
        self.config = {'sources': [{'id': 'test', 'name': '测试', 'path': str(self.root)}],
                       'scan_interval_seconds': 0, 'max_files_per_scan': 100}
        self.store = KnowledgeStore(self.base, self.config)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name, text):
        (self.root / name).write_text(text, encoding='utf-8')

    def test_chinese_english_citations_and_source_filter(self):
        self.write('财务流程.md', '办公报销需要发票和审批。\nInvoice approval is required.')
        self.store.scan()
        hits = self.store.search('办公报销')
        self.assertEqual(hits[0]['relative_path'], '财务流程.md')
        self.assertIn('行 1', hits[0]['location'])
        self.assertTrue(self.store.search('invoice'))
        self.assertEqual(self.store.search('invoice', 'unauthorized'), [])
        self.assertEqual(self.store.search('" OR * --'), [])

    def test_updates_deletes_and_unchanged(self):
        self.write('a.txt', '原始采购条款')
        self.assertEqual(self.store.scan()['indexed'], 1)
        self.assertEqual(self.store.scan()['unchanged'], 1)
        self.write('a.txt', '新的财务审批制度')
        self.store.scan()
        self.assertEqual(self.store.search('采购'), [])
        self.assertTrue(self.store.search('财务'))
        (self.root / 'a.txt').unlink()
        self.assertEqual(self.store.scan()['removed'], 1)
        self.assertEqual(self.store.search('财务'), [])

    def test_offline_source_keeps_index(self):
        self.write('a.txt', '离线保留测试资料')
        self.store.scan()
        renamed = self.base / 'offline'
        self.root.rename(renamed)
        result = self.store.scan()
        self.assertEqual(result['sources'][0]['status'], 'unavailable')
        self.assertTrue(self.store.search('离线保留'))

    def test_partial_scan_does_not_delete_unseen(self):
        self.write('a.txt', '苹果清单')
        self.write('b.txt', '香蕉清单')
        self.store.scan()
        self.store.config['max_files_per_scan'] = 1
        result = self.store.scan()
        self.assertEqual(result['sources'][0]['status'], 'partial')
        self.assertTrue(self.store.search('香蕉'))

    def test_errors_drop_stale_text_and_can_retry(self):
        self.write('a.txt', '有效资料原文')
        self.store.scan()
        self.write('a.txt', '')
        self.assertEqual(self.store.scan()['errors'], 1)
        self.assertEqual(self.store.search('有效资料'), [])
        self.write('a.txt', '重试成功')
        self.assertEqual(self.store.scan()['indexed'], 1)
        self.assertTrue(self.store.search('重试成功'))

    def test_exclusions_and_limits(self):
        for name in ('.env', 'id_ed25519', 'credentials.txt', '~$draft.docx'):
            self.write(name, '不应索引')
            self.assertFalse(allowed(self.root / name))
        (self.root / 'models').mkdir()
        (self.root / 'models' / 'model.txt').write_text('不应索引', encoding='utf-8')
        self.write('valid.txt', '允许资料')
        self.store.scan()
        self.assertEqual(len(self.store.documents()), 1)
        self.assertEqual(self.store.search('不应索引'), [])
        self.store.config['max_file_mb'] = 0
        self.write('valid.txt', '修改后的过大文件')
        self.assertEqual(self.store.scan()['errors'], 1)
        self.assertEqual(self.store.search('允许资料'), [])

    def test_unicode_encoding_and_truncation(self):
        (self.root / 'gbk.txt').write_bytes('中文编码'.encode('gb18030'))
        sections, _ = extract(self.root / 'gbk.txt', 100)
        self.assertEqual(sections[0]['text'], '中文编码')
        self.write('long.txt', '索引长度限制' * 100)
        sections, truncated = extract(self.root / 'long.txt', 30)
        self.assertTrue(truncated)
        self.assertEqual(sum(len(s['text']) for s in sections), 30)

    def test_office_and_pdf_extraction(self):
        from docx import Document
        from openpyxl import Workbook
        from pypdf import PdfWriter
        from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
        doc = Document()
        doc.add_paragraph('合同审批流程')
        doc.add_table(rows=1, cols=1).cell(0, 0).text = '采购合同'
        doc.save(self.root / '合同.docx')
        workbook = Workbook()
        workbook.active.title = '报销'
        workbook.active.append(['费用', '金额'])
        workbook.active.append(['办公用品', 123])
        workbook.save(self.root / '报销.xlsx')
        workbook.close()
        with zipfile.ZipFile(self.root / '演示.pptx', 'w') as archive:
            archive.writestr('ppt/slides/slide1.xml', '<s xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:t>产品培训材料</a:t></s>')
        writer = PdfWriter()
        page = writer.add_blank_page(width=300, height=300)
        font = DictionaryObject({NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'), NameObject('/BaseFont'): NameObject('/Helvetica')})
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): writer._add_object(font)})})
        stream = DecodedStreamObject()
        stream.set_data(b'BT /F1 12 Tf 20 250 Td (Invoice policy) Tj ET')
        page[NameObject('/Contents')] = writer._add_object(stream)
        writer.write(self.root / 'policy.pdf')
        writer.close()
        result = self.store.scan()
        self.assertEqual(result['indexed'], 4)
        self.assertIn('段落', self.store.search('合同审批')[0]['location'])
        self.assertIn('报销 行', self.store.search('办公用品')[0]['location'])
        self.assertIn('幻灯片 1', self.store.search('产品培训')[0]['location'])
        self.assertIn('第 1 页', self.store.search('invoice')[0]['location'])

    def test_api_auth_context_validation_and_host(self):
        self.write('a.txt', '知识服务接口测试')
        app = create_app(self.base, self.config, TOKEN)
        with TestClient(app, base_url='http://127.0.0.1') as client:
            self.assertEqual(client.get('/health').status_code, 200)
            self.assertEqual(client.get('/api/status').status_code, 401)
            self.assertEqual(client.post('/api/scan', json={}).status_code, 401)
            headers = {'Authorization': 'Bearer ' + TOKEN}
            self.assertEqual(client.post('/api/scan', json={}, headers=headers).status_code, 200)
            result = client.post('/api/context', json={'query': '知识服务'}, headers=headers)
            self.assertEqual(result.status_code, 200)
            self.assertIn('[1]', result.json()['context'])
            self.assertEqual(result.json()['citations'][0]['relative_path'], 'a.txt')
            self.assertEqual(client.post('/api/search', json={'query': '', 'limit': 99}, headers=headers).status_code, 422)
            self.assertEqual(client.post('/api/search', json={'query': 'test', 'source_id': 'unknown'}, headers=headers).status_code, 400)
            self.assertEqual(client.get('/api/status', headers={'Host': 'evil.invalid', **headers}).status_code, 400)
            self.assertEqual(client.get('/static/../data/api_token.txt').status_code, 404)
            page = client.get('/')
            self.assertIn('知识服务', page.text)
            self.assertIn("frame-ancestors 'none'", page.headers['Content-Security-Policy'])

    def test_scan_lock(self):
        self.store.scan_lock.acquire()
        try:
            with self.assertRaises(RuntimeError):
                self.store.scan()
        finally:
            self.store.scan_lock.release()


if __name__ == '__main__':
    unittest.main()
