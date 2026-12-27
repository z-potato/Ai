import concurrent.futures, io, json
from pathlib import Path
import requests
from PIL import Image, ImageOps, ImageDraw

ROOT=Path(__file__).resolve().parent
DEST=ROOT.parent.parent/'sites'/'foshan-camping-202612'/'dist'/'assets'
items=json.loads((ROOT/'images-verified.json').read_text('utf-8'))
def download(item):
    try:
        r=requests.get(item['url'],timeout=30,headers={'User-Agent':'Mozilla/5.0'})
        r.raise_for_status()
        im=ImageOps.exif_transpose(Image.open(io.BytesIO(r.content))).convert('RGB')
        original=im.size
        im.thumbnail((1600,1200))
        path=DEST/(item['id']+'.webp')
        im.save(path,'WEBP',quality=86)
        return dict(item,src='assets/'+path.name,width=im.width,height=im.height,original=original,bytes=path.stat().st_size,status='ok')
    except Exception as e:
        return dict(item,status='failed',error=type(e).__name__+': '+str(e)[:150])
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
    results=list(ex.map(download,items))
(ROOT/'image-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),'utf-8')
ok=[x for x in results if x['status']=='ok']
sheet=Image.new('RGB',(1000,220*((len(ok)+3)//4)), '#eee')
d=ImageDraw.Draw(sheet)
for i,x in enumerate(ok):
    im=Image.open(DEST/Path(x['src']).name)
    im.thumbnail((245,180))
    px=(i%4)*250; py=(i//4)*220
    sheet.paste(im,(px,py))
    d.text((px+4,py+184),x['id'],fill='black')
sheet.save(ROOT/'contact-sheet.jpg')
print(json.dumps([{'id':x['id'],'status':x['status'],'dimensions':[x.get('width'),x.get('height')],'error':x.get('error')} for x in results],ensure_ascii=False))
