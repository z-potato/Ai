import fs from 'node:fs/promises';
import {PresentationFile,FileBlob} from '@oai/artifact-tool';
const p=await PresentationFile.importPptx(await FileBlob.load('D:/Fellow/DUET/R48 失效分析.pptx'));
await p.inspect({kind:'slide,textbox,image,layout',maxChars:60000,fileName:'D:/Ai/Ai_Assistant/presentations/r48-failure-analysis-en/build/source-inspect.ndjson'});
for(let i=0;i<3;i++){const b=await p.export({slide:p.slides.items[i],format:'png',scale:1});await fs.writeFile(`D:/Ai/Ai_Assistant/presentations/r48-failure-analysis-en/build/source-${i+1}.png`,new Uint8Array(await b.arrayBuffer()));}
