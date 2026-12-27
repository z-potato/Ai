import csv
import getpass
import hashlib
import json
import zipfile
from pathlib import Path
import fitz
from downloader import download_all

TASK=Path(__file__).resolve().parent
data=json.loads(getpass.getpass('Ready for authenticated download manifest (input hidden): '))
root=Path(data['root'])
result=download_all(data['items'],root)
data=None
inventory=json.loads((TASK/'inventory.json').read_text('utf-8'))
lookup={f['id']:f for f in inventory['pdfs']}
for r in result['results']:
    f=lookup[r['id']]
    r['source_url']=f['url']
    if r['status']=='ok':
        p=root/r['relative_path']
        content=p.read_bytes()
        assert len(content)==int(f['size']) and content.startswith(b'%PDF-')
        assert hashlib.sha256(content).hexdigest()==r['sha256']
        with fitz.open(p) as doc:
            assert len(doc)==r['pages']>0
            for page in doc:
                page.get_text()
        r['independent_verification']='passed'
result['source']=inventory['source']
result['pdf_count_expected']=len(inventory['pdfs'])
result['non_pdf_not_downloaded']=inventory['non_pdf_not_downloaded']
result['folders_scanned']=inventory['folders']
(root/'download-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf-8')
with (root/'PDF下载清单.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    fields=['id','relative_path','bytes','pages','sha256','status','error','source_url','independent_verification']
    writer=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore');writer.writeheader();writer.writerows(result['results'])
ok=[r for r in result['results'] if r['status']=='ok']
notes='# Solenoids PDF 规格书下载\n\n来源：'+inventory['source']+'\n\n下载日期：2026-11-24（Asia/Shanghai）。\n\n预期PDF：'+str(len(inventory['pdfs']))+'，成功：'+str(len(ok))+'。已核对Drive字节数、PDF头、全部页面可解析和SHA256，并保留原目录及文件名。包括ARCHIVE内两层归档子目录。\n\nPDF下载清单.csv及download-results.json记录源链接、页数、大小与校验值。PA6T Solenoids下4份DOC/DOCX不是PDF，未下载或转换，文件名与链接记录于download-results.json。\n\nDP生成下载校验模块，主助手审查、纠错并通过Google Drive认证文件引用执行下载。\n'
(root/'下载说明.md').write_text(notes,'utf-8')
if len(ok)==len(inventory['pdfs']):
    archive=root.with_suffix('.zip')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for p in root.rglob('*'):
            if p.is_file():z.write(p,p.relative_to(root.parent))
    print(json.dumps({'downloaded':len(ok),'expected':len(inventory['pdfs']),'bytes':sum(r['bytes'] for r in ok),'pages':sum(r['pages'] for r in ok),'archive':str(archive),'verification':'all passed'},ensure_ascii=False))
else:
    print(json.dumps({'downloaded':len(ok),'expected':len(inventory['pdfs']),'failures':[r for r in result['results'] if r['status']!='ok']},ensure_ascii=False))
