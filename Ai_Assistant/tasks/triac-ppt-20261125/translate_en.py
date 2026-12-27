import json,re,zipfile,xml.etree.ElementTree as E
from pathlib import Path
ROOT=Path(r'D:\Ai\Ai_Assistant\presentations\triac-220vac')
TASK=Path(__file__).resolve().parent
src=json.loads((TASK/'source-strings.json').read_text('utf-8'))
en=[
'220 VAC TRIAC Pump Driver',
'Gate Triggering, Latching and Holding',
'R48 / R51 Current Sharing and Resistor Selection',
'Engineering discussion summary | Calculations retain their assumptions; verify resistor selection with the actual pump.',
'Based on ST and Lite-On datasheets. Circuit schematic supplied by the user.',
'AC pump driver using T835T-8G and MOC3052S',
'Gate triggering, current sharing and R48 selection',
'Source: ST T835T-8G DS12531 Rev 3, p. 2; user-supplied PDF D:/Fellow/DUET/T835T-8G.pdf; https://www.st.com/resource/en/datasheet/t835t-8g.pdf',
'Lite-On MOC305X datasheet, pp. 4 and 6: https://www.tme.eu/Document/a758f3777b5768a0813a2bac621e661a/MOC3052-LIT.pdf',
'Calculations are illustrative approximations, not measurements or simulation results.',
'Circuit and Key Components',
'R48 = 150Ω / 0.125W; R51 = 150Ω. Pump assumed between PUMP_PWR and N; confirm external wiring.',
'Pump assumed between PUMP_PWR and N; external wiring requires confirmation.',
'T835T-8G: 8 A TRIAC; A2 to LINE_F, A1 to PUMP_PWR',
'MOC3052S optotriac driver; R48 limits the trigger-branch current',
'R51 is across G–A1, in parallel with the gate junction',
'IGT, IL and IH',
'Parameter',
'Current path',
'Meaning',
'Datasheet maximum',
'Gate',
'Minimum current required to trigger',
'Main circuit',
'Current needed to latch after gate drive removal',
'Current needed to remain on after conduction',
'35mA is not a gate-current rating or the exact trigger threshold of every device',
'At 25°C: IGT at VD=12V, RL=30Ω; IL at IG=1.2×IGT; IH at IT=500mA with gate open.',
'Values apply at 25°C; allow for low temperature and component tolerances.',
'IGT: minimum gate trigger current; 35mA is its guaranteed maximum under specified conditions',
'IL: main-circuit latching current; max 60mA in QI/QIII and 70mA in QII',
'IH: holding current, max 40mA; tested at IT=500mA with gate open',
'Gate-Current Sharing',
'U7 output',
'Gate node',
'Q19 gate',
'Both paths return to A1 / PUMP_PWR, then through the pump to N',
'Positive half-cycle. R51 shunts the gate. R50 sets LED-side current, not output-side IG directly.',
'R50 affects LED current; it does not directly set output-side IG.',
'Positive half-cycle: LINE_F → R48 → U7 → gate node',
'At the gate node: IG enters the gate; the other branch flows through R51 to A1',
'LED input and output are optically isolated circuits',
'IG Calculation: A 96mA Example',
'Applies when',
'U7 and the gate junction conduct, but Q19 is still off. Use voltage and current magnitudes.',
'Assume VU = 3V, |VG| = 1.3V and R48 = R51 = 150Ω',
'At v21 = 20V: IG ≈ 15.7/150 − 1.3/150 = 96mA',
'Voltage drops vary. VU=3V is specified at 100mA. Check the negative-half-cycle quadrant. This is not continuous IG.',
'v21=vLINE_F−vPUMP_PWR. Magnitude approximation; check the applicable quadrant for the negative half-cycle.',
'With VU=3V and VG=1.3V, R51 shunts approximately 8.67mA',
'R48=150Ω and v21=20V give IG≈96mA',
'Trigger-Voltage Comparison',
'|v21| required for IG=35mA',
'311V / R48 upper bound*',
'220VAC sine-wave peak ≈311V. Assume VU=3V, VG=1.3V and R51=150Ω.',
'*Ignores pump impedance and Q19 turn-on; not measured or sustained gate current.',
'Model estimate only; reaching this voltage does not guarantee successful latching.',
'For IG=35mA: |v21|≈10.9V with 150Ω, 34.0V with 680Ω, and 48V with 1kΩ',
'Larger R48 reduces the current bound but raises the required trigger voltage',
'Short pulses near voltage zero or late in the half-cycle may provide insufficient drive',
'Triggering, Latching and Holding',
'Trigger',
'Latch',
'Hold / turn off',
'Gate threshold met',
'Main current rises',
'Main current reaches IL',
'Gate drive may end',
'Main current holds on',
'Turns off below actual IH',
'After turn-on: Q19 voltage falls to roughly 1–2V; trigger-branch current usually decays',
'An inductive pump may trigger without latching. Current zero is not voltage zero; 40mA is not a universal cutoff.',
'Triggering may fail to latch; turn-off occurs below the individual device’s actual IH.',
'After triggering, main current must reach IL for reliable latching',
'After latching, V21 falls to roughly 1–2V and the trigger-branch current decays',
'Main current then maintains conduction; sustained gate drive is unnecessary',
'R48 Selection and Operating Limits',
'1kΩ is a candidate, not a validated final value',
'Low end: triggering',
'Low line, cold, tolerances',
'Firing phase and pulse width',
'Main current reaches IL in time?',
'High end: limits',
'High line and transients',
'U7 output-current limits',
'Peak gate current / power',
'Pulses: energy / power',
'R48 single-pulse energy',
'Repetition / average power',
'Voltage rating / faults',
'Larger R48 raises the trigger voltage. Check the 0.125W resistor separately; 220²/R is not normal steady-state power.',
'Do not use 220²/R as normal steady-state dissipation; assess faults separately.',
'1kΩ is a candidate, not a universal value for 220VAC',
'Larger resistance lowers the current bound but may impair short-pulse triggering',
'Check pulse energy, repetition rate and voltage rating separately from the 0.125W rating',
'Conclusions and Verification',
'Gate-current sharing: IG = IR48 − IR51',
'Distinguish IGT, IL and IH; no sustained gate drive is needed after latching',
'Verify with the actual pump and pulse width; 220VAC alone does not determine R48',
'Sources and scope',
'ST T835T-8G: DS12531 Rev 3, p. 2',
'Lite-On MOC305X: output ratings and on-state voltage, pp. 4 and 6',
'Schematic supplied by the user; numerical results are model estimates, not measurements',
'Use suitably rated differential/isolated measurements. Never connect a grounded scope ground clip to LINE_F or PUMP_PWR.',
'Retain model assumptions; use appropriately rated isolated or differential mains measurements.',
'Confirm whole-cycle or phase-angle control, pulse width and pump parameters',
'Verify triggering and latching at low temperature and minimum line voltage',
'Verify current limits and R48 dissipation at high line'
]
assert len(src)==len(en),(len(src),len(en))
mapping=dict(zip(src,en));(TASK/'english-map.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2),'utf-8')
source=ROOT/'output'/'220VAC泵驱动_门极电流与R48选型.pptx'
dest=ROOT/'build'/'english-translated-source.pptx'
for prefix,uri in [('a','http://schemas.openxmlformats.org/drawingml/2006/main'),('p','http://schemas.openxmlformats.org/presentationml/2006/main'),('r','http://schemas.openxmlformats.org/officeDocument/2006/relationships')]:E.register_namespace(prefix,uri)
with zipfile.ZipFile(source) as zin,zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as zout:
 for info in zin.infolist():
  raw=zin.read(info.filename)
  if info.filename.endswith('.xml'):
   tree=E.fromstring(raw)
   for node in tree.iter():
    if node.text in mapping:node.text=mapping[node.text]
    for k,v in list(node.attrib.items()):
     if v in mapping:node.set(k,mapping[v])
    if node.text and node.tag.endswith('}t'):node.text=node.text.replace('：',': ').replace('；','; ').replace('℃','°C')
   raw=E.tostring(tree,encoding='utf-8',xml_declaration=True)
   assert not re.search('[\u4e00-\u9fff]',raw.decode('utf-8')),info.filename
  zout.writestr(info,raw)
print('Translated',len(mapping),'unique Chinese text strings, including all notes; source PPTX preserved')
