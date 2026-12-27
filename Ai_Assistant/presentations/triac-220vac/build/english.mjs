import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {PresentationFile,FileBlob} from '@oai/artifact-tool';
const root='D:/Ai/Ai_Assistant/presentations/triac-220vac';
const skill='C:/Users/Administrator/.codex/plugins/cache/openai-primary-runtime/presentations/26.1123.11515/skills/presentations';
const source=await PresentationFile.importPptx(await FileBlob.load(path.join(root,'output/220VAC泵驱动_门极电流与R48选型.pptx')));
await source.inspect({select:'$.slides[*].elements[*]',include:['id','text','position'],fileName:path.join(root,'build/source-en-edit.ndjson')});
const p=await PresentationFile.importPptx(await FileBlob.load(path.join(root,'build/english-translated-source.pptx')));
const t=p.slides.items[2].tables.items[0]; t.columnTracks=[160,180,440,380].map(value=>({mode:'fixed',value}));
await fs.mkdir(path.join(root,'build/render-en'),{recursive:true});
for(let i=0;i<p.slides.items.length;i++){
  const slide=p.slides.items[i];
  const blob=await p.export({slide,format:'png',scale:1});
  await fs.writeFile(path.join(root,`build/render-en/slide-${i+1}.png`),new Uint8Array(await blob.arrayBuffer()));
}
const candidate=path.join(root,'build/english-candidate.pptx');
await(await PresentationFile.exportPptx(p)).save(candidate);
console.log('English deck rendered and candidate exported');
