import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
const root='D:/Ai/Ai_Assistant/presentations/triac-220vac';
const skill='C:/Users/Administrator/.codex/plugins/cache/openai-primary-runtime/presentations/26.1123.11515/skills/presentations';
const dp=JSON.parse(await fs.readFile('D:/Ai/Ai_Assistant/tasks/triac-ppt-20261125/slides.json','utf8'));
const p=Presentation.create({slideSize:{width:1280,height:720}});
const C={ink:'#142C42',blue:'#186C94',green:'#137D6F',gray:'#526778',light:'#EDF4F8',line:'#CAD8E2',amber:'#9B5821',white:'#FFFFFF'};
const FONT='Microsoft YaHei';
function box(s,x,y,w,h,fill=C.light){return s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{fill:'none',width:0}});}
function text(s,t,x,y,w,h,size=26,color=C.ink,bold=false){const a=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});a.text=[{run:t,style:{typeface:FONT}}];a.text.style={fontSize:size,color,bold};return a;}
function base(i){const s=p.slides.add();s.background.fill=C.white;box(s,0,0,14,720,C.blue);text(s,dp[i].title,60,38,1140,70,38,C.ink,true);box(s,60,124,1160,2,C.line);text(s,`${String(i+1).padStart(2,'0')} / 09`,1120,670,100,25,17,C.gray);s.speakerNotes.text=dp[i].note+'\n\n'+dp[i].bullets.join('\n')+'\n来源：ST T835T-8G DS12531 Rev3 第2页；用户本地PDF D:/Fellow/DUET/T835T-8G.pdf；https://www.st.com/resource/en/datasheet/t835t-8g.pdf\nLite-On MOC305X系列手册，第4/6页：https://www.tme.eu/Document/a758f3777b5768a0813a2bac621e661a/MOC3052-LIT.pdf\n计算均为说明性近似，非实测或仿真结果。';return s;}
function note(s,t){text(s,t,60,610,1150,52,19,C.gray);}
function paras(s,arr,x,y,w,size=26,gap=76){arr.forEach((t,i)=>text(s,t,x,y+i*gap,w,gap-8,size));}
function table(s,values,y,widths,h=290){const t=s.tables.add({rows:values.length,columns:values[0].length,left:60,top:y,width:1160,height:h,columnWidths:widths,values});t.borders.assign({fill:C.line,width:1,style:'solid'});for(let r=0;r<values.length;r++)for(let c=0;c<values[r].length;c++){const cell=t.getCell(r,c);cell.value=[{run:values[r][c],style:{typeface:FONT}}];cell.fill=r===0?C.ink:(r%2?C.light:C.white);cell.text.style={fontSize:r===0?23:25,color:r===0?C.white:C.ink,bold:r===0};}return t;}
function node(s,label,x,y,w=200,h=76){const a=box(s,x,y,w,h);text(s,label,x+12,y+12,w-24,h-16,24,C.ink,true);return a;}
function arrow(s,a,b,from='right',to='left',col=C.blue){s.shapes.connect(a,b,{kind:'elbow',fromSide:from,toSide:to,line:{fill:col,width:3,style:'solid'},tail:{type:'triangle',width:'med',length:'med'}});}
// 1: cover
{
const s=base(0);box(s,60,165,1160,360,C.ink);text(s,'门极触发、锁定与维持',100,205,1080,80,49,C.white,true);text(s,'220VAC · T835T-8G · MOC3052S-TA1',100,310,1080,55,30,'#A6D6E8');text(s,'R48 / R51 分流计算与阻值选型',100,405,1080,55,30,C.white);note(s,'工程讨论汇总｜公式保留适用条件，候选阻值仍须结合泵负载验证');
}
// 2: supplied circuit evidence, unchanged aspect ratio
{
const s=base(1);s.images.add({blob:new Uint8Array(await fs.readFile(path.join(root,'build/circuit.png'))),contentType:'image/png',alt:'用户提供的交流泵驱动原理图，R48和R51均150Ω',fit:'contain',position:{left:60,top:155,width:1160,height:420}});note(s,'R48 = 150Ω / 0.125W；R51 = 150Ω。泵假设接在 PUMP_PWR 与 N 之间，外部接线待确认。');
}
// 3: native editable parameter table
{
const s=base(2);table(s,[['参数','流经哪里','含义','手册最大值'],['IGT','门极','所需最小触发电流的保证上限','35mA'],['IL','主回路','撤去门极驱动后可锁定的电流','Ⅰ/Ⅲ：60mA；Ⅱ：70mA'],['IH','主回路','已经导通后维持所需的电流','40mA'] ],175,[125,170,505,360],300);text(s,'35mA 不是门极允许电流上限，也不是每颗器件的固定触发阈值',60,515,1160,60,28,C.blue,true);note(s,'25℃：IGT测于VD=12V、RL=30Ω；IL测于IG=1.2×IGT；IH测于IT=500mA、门极开路。');
}
// 4: editable branch diagram
{
const s=base(3);const l=node(s,'LINE_F',60,210,160),r=node(s,'R48',280,210,160),u=node(s,'U7 输出',500,210,170),g=node(s,'G 节点',730,210,160);arrow(s,l,r);arrow(s,r,u);arrow(s,u,g);const gate=node(s,'Q19 门极',990,165,210);const shunt=node(s,'R51 = 150Ω',990,330,210);arrow(s,g,gate);arrow(s,g,shunt,'bottom','left',C.green);text(s,'IG',920,142,65,40,26,C.blue,true);text(s,'IR51',895,405,90,40,24,C.green,true);text(s,'两路均返回 A1 / PUMP_PWR，再经泵返回 N',160,465,1040,45,26,C.gray);text(s,'IG = IR48 − IR51',230,535,900,62,42,C.blue,true);note(s,'正半周路径示意。R51与门极并联；R50影响LED侧电流，不能直接决定输出侧IG。');
}
// 5: formula with visible conditions
{
const s=base(4);text(s,'v21 = vLINE_F − vPUMP_PWR',60,154,1160,55,32,C.blue,true);box(s,60,225,1160,100);text(s,'|IG| ≈ (|v21| − VU − |VG|) / R48 − |VG| / R51',85,249,1110,60,32,C.ink,true);text(s,'计算条件',60,355,250,45,25,C.green,true);text(s,'U7已接通、门极结导通，Q19主回路尚未导通；使用电压与电流幅值近似',280,355,930,75,25);text(s,'演示取 VU = 3V、|VG| = 1.3V，R48 = R51 = 150Ω',60,450,1160,45,25);text(s,'v21 = 20V 时：IG ≈ 15.7/150 − 1.3/150 = 96mA',60,515,1160,60,31,C.blue,true);note(s,'压降并非常数。VU=3V来自光耦100mA测试条件；负半周须核对相应象限。此例不是持续IG。');
}
// 6: native editable resistor comparison
{
const s=base(5);table(s,[['R48','达到IG=35mA所需 |v21|','311V / R48 的限流上界*'],['150Ω','10.85V ≈ 10.9V','2.07A'],['680Ω','33.99V ≈ 34.0V','0.457A'],['1kΩ','47.97V ≈ 48V','0.311A']],175,[230,480,450],285);text(s,'|v21| ≈ VU + |VG| + R48 × (35mA + |VG|/R51)',60,490,1160,50,29,C.blue,true);note(s,'220VAC正弦峰值≈311V。假设VU=3V、VG=1.3V、R51=150Ω。\n*上界忽略泵阻抗与Q19开通，并非实测或持续门极电流。');
}
// 7: editable state process, no fabricated measured waveform
{
const s=base(6);const a=node(s,'触发',60,180,330,80),b=node(s,'锁定',475,180,330,80),c=node(s,'维持 / 关断',890,180,330,80);arrow(s,a,b);arrow(s,b,c);text(s,'门极达到触发要求\n主回路开始建立电流',60,295,330,105,27);text(s,'主电流达到 IL\n才可撤去门极驱动',475,295,330,105,27);text(s,'靠主电流维持\n低于实际 IH 后关断',890,295,330,105,27);box(s,60,445,1160,108);text(s,'成功导通后：Q19两端电压降至约1–2V量级，触发支路电流通常衰减',85,467,1110,70,30,C.green,true);note(s,'感性泵可能“触发但未锁定”。电流过零不等于电压过零；40mA不是所有样品统一的关断点。');
}
// 8: selection tradeoffs
{
const s=base(7);text(s,'1kΩ：可验证的候选值，尚不能直接定版',60,160,1160,65,39,C.blue,true);const xs=[60,460,860],heads=['低端：能否触发','高端：电流与耐压','脉冲：能量与功耗'];const bodies=['最低线电压、低温、公差\n触发相位与有效脉宽\n主电流能否及时达到IL','最高线电压与瞬态\nU7输出电流额定条件\n门极峰值电流和功耗','R48的单次脉冲能量\n重复率与平均功耗\n电阻耐压及故障工况'];for(let i=0;i<3;i++){box(s,xs[i],260,350,4,C.green);text(s,heads[i],xs[i],290,350,50,28,C.ink,true);text(s,bodies[i],xs[i],370,350,155,26);}note(s,'较大R48降低限流上界，也提高触发门槛。0.125W须单独校核；220²/R不代表正常持续功耗。');
}
// 9: takeaways and source traceability
{
const s=base(8);paras(s,['门极电流按分流计算：IG = IR48 − IR51','区分 IGT、IL、IH；成功锁定后无需持续门极驱动','用实际泵与控制脉宽验证，不能由“220VAC”直接定R48'],60,175,1160,29,95);text(s,'资料与适用范围',60,490,330,42,23,C.green,true);text(s,'ST T835T-8G：DS12531 Rev3，第2页\nLite-On MOC305X：输出额定与导通压降，第4/6页\n电路图：用户提供；本文数值计算为说明性模型，非实测',400,490,810,105,21,C.gray);note(s,'市电侧测量需使用额定合适的差分/隔离方案；不得将普通接地示波器地夹接到LINE_F或PUMP_PWR。');
}
await fs.mkdir(path.join(root,'build/render'),{recursive:true});
for(let i=0;i<p.slides.items.length;i++){const blob=await p.export({slide:p.slides.items[i],format:'png',scale:1});await fs.writeFile(path.join(root,`build/render/slide-${i+1}.png`),new Uint8Array(await blob.arrayBuffer()));console.log(`rendered ${i+1}`);}
const candidate=path.join(root,'build/candidate.pptx');await(await PresentationFile.exportPptx(p)).save(candidate);
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const final=path.join(root,'output/220VAC泵驱动_门极电流与R48选型.pptx');
const result=await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath:final,pythonExecutable:'C:/Users/Administrator/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit','--require-native-table-slide','3','--require-native-table-slide','6'],explicitTotalSlideCount:9,requiredNativeTableOwnerSlides:[3,6],requiredNativeChartOwnerSlides:[],fontPolicy:{basis:'design',families:[FONT]},verifyArtifactToolImport:true,receiptPath:path.join(root,'build/validation-v2.json')});console.log(JSON.stringify(result));
