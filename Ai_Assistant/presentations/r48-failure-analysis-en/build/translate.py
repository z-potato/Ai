from pathlib import Path
import zipfile,xml.etree.ElementTree as E,copy,json,re
ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path(r'D:\Fellow\DUET\R48 失效分析.pptx')
A='http://schemas.openxmlformats.org/drawingml/2006/main';P='http://schemas.openxmlformats.org/presentationml/2006/main'
ns={'a':A,'p':P}
for pre,uri in [('a',A),('p',P),('r','http://schemas.openxmlformats.org/officeDocument/2006/relationships')]:E.register_namespace(pre,uri)
BODY=[
'1. At zero-cross turn-on of pump TRIAC Q19, current flows through L–R48–R51–N. The oscilloscope captured an R48 peak of 838.8mA with a 2µs pulse.',
'Pulse power: Pa = Ia² × R = 0.8388² × 150 = 105W for 2µs.',
'For a standard 0805, 0.125W resistor, the chart gives Pmax = 50W at 2µs.',
'Ratio stated in source: 105/50 × 100% = 201%, approximately twice the limit. Burnout is likely; operation below 70% of the applicable rating is recommended.',
'',
'2. For a surge-resistant 0805 resistor, the pulse-power chart gives Pmax = 500W at 2µs.',
'Utilization: 105/500 × 100% = 21%, well below 70%, meeting the stated application requirements.',
'',
'Recommended action: reselect R48 and R51 as surge-resistant 0805 resistors.'
]
def setpara(para,text,size=None,bold=False):
 runs=para.findall('a:r',ns);style=copy.deepcopy(runs[0].find('a:rPr',ns)) if runs and runs[0].find('a:rPr',ns) is not None else E.Element('{'+A+'}rPr')
 for child in list(para):
  if child.tag!='{'+A+'}pPr':para.remove(child)
 if size:style.set('sz',str(size))
 if bold:style.set('b','1')
 style.set('lang','en-US')
 for key in ['latin','ea','cs']:
  f=style.find('a:'+key,ns)
  if f is None:f=E.SubElement(style,'{'+A+'}'+key)
  f.set('typeface','Arial')
 run=E.SubElement(para,'{'+A+'}r');run.append(style);E.SubElement(run,'{'+A+'}t').text=text
with zipfile.ZipFile(SOURCE) as zin,zipfile.ZipFile(ROOT/'build'/'translated-source.pptx','w',zipfile.ZIP_DEFLATED) as zout:
 for item in zin.infolist():
  raw=zin.read(item.filename)
  if re.fullmatch(r'ppt/slides/slide[12].xml',item.filename):
   root=E.fromstring(raw)
   for shape in root.findall('.//p:sp',ns):
    ident=shape.find('p:nvSpPr/p:cNvPr',ns)
    if ident is None:continue
    sid=ident.get('id');tb=shape.find('p:txBody',ns)
    if tb is None:continue
    paras=tb.findall('a:p',ns)
    if item.filename.endswith('slide1.xml') and sid=='2':setpara(paras[0],'CPM1002-GS 240V R48 Failure Analysis',2500,True)
    elif item.filename.endswith('slide1.xml') and sid=='8':
     setpara(paras[0],'Department: Domestic Appliance R&D',1600);setpara(paras[1],'2026.11.17',1600)
    elif item.filename.endswith('slide2.xml') and sid=='15':setpara(paras[0],'CPM1002-GS 240V R48 Resistor Failure Analysis',2600,True)
    elif item.filename.endswith('slide2.xml') and sid=='8':
     for p in paras:tb.remove(p)
     for i,s in enumerate(BODY):
      para=E.SubElement(tb,'{'+A+'}p');pp=E.SubElement(para,'{'+A+'}pPr');pp.set('marL','0');pp.set('indent','0')
      after=E.SubElement(pp,'{'+A+'}spcAft');E.SubElement(after,'{'+A+'}spcPts').set('val','140')
      setpara(para,s,1250,bold=i==8)
     # Keep the original left-column placement and allow the translated text to fit below the capture.
     tr=shape.find('p:spPr/a:xfrm',ns)
     tr.find('a:off',ns).set('y',str(280*9525));tr.find('a:ext',ns).set('cx',str(715*9525));tr.find('a:ext',ns).set('cy',str(355*9525))
   raw=E.tostring(root,encoding='utf-8',xml_declaration=True)
  zout.writestr(item,raw)
print('Translated slide text; original file, screenshots and chart pixels preserved')
