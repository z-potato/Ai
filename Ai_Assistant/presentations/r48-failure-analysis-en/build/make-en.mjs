import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {PresentationFile,FileBlob} from '@oai/artifact-tool';
const root='D:/Ai/Ai_Assistant/presentations/r48-failure-analysis-en';
const skill='C:/Users/Administrator/.codex/plugins/cache/openai-primary-runtime/presentations/26.1123.11515/skills/presentations';
const p=await PresentationFile.importPptx(await FileBlob.load(path.join(root,'build/translated-source.pptx')));
const s=p.slides.items[1];
function caption(t,x,y,w,h){s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill:'#FFFFFF',line:{fill:'none',width:0}});const b=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});b.text=[{run:t,style:{typeface:'Arial'}}];b.text.style={fontSize:13,color:'#EE3333',alignment:'center',insets:0};}
caption('Standard Chip Resistor',777,147,485,18);
caption('0805 Surge-Resistant Resistor',772,402,510,24);
s.speakerNotes.text='Arithmetic check: the source states 105/50 × 100% = 201%; the calculated ratio is 210%. The original figures are retained in the translation. At 105/500 × 100% = 21%, the value is pulse-power utilization, not unused margin. The original measurement screenshots, chart curves, test values and recommendations are reproduced as supplied; they have not been independently verified. Chinese chart headings are translated using editable labels. Logos and original oscilloscope interface labels remain part of the unchanged source images.';
p.slides.items[0].speakerNotes.text='English translation of the user-supplied R48 failure analysis. The original date, brand marks, slide order and technical figures are retained.';
for(let i=0;i<3;i++){const b=await p.export({slide:p.slides.items[i],format:'png',scale:1});await fs.writeFile(path.join(root,`build/english-${i+1}.png`),new Uint8Array(await b.arrayBuffer()));}
await(await PresentationFile.exportPptx(p)).save(path.join(root,'build/english-candidate.pptx'));
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const result=await finalizePresentation({workspaceDir:root,candidatePath:path.join(root,'build/english-candidate.pptx'),finalPath:path.join(root,'output/R48_Failure_Analysis_English.pptx'),pythonExecutable:'C:/Users/Administrator/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-heading-fit'],explicitTotalSlideCount:3,requiredNativeTableOwnerSlides:[],requiredNativeChartOwnerSlides:[],verifyArtifactToolImport:true,receiptPath:path.join(root,'build/validation-en.json')});console.log(JSON.stringify({finalPath:result.finalPath,bytes:result.byteCount}));
