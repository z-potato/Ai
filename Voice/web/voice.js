'use strict';
// Reusable browser controller. No cloud credentials or chat implementation here.
window.createVoiceController = function(options) {
  const root=options.root||document, $=id=>root.querySelector('#'+id);
  const getState=options.getState||(()=>({})), isBusy=options.isBusy||(()=>false);
  const requestHeaders=options.requestHeaders||(()=>({}));
  const speakUrl=options.speakUrl||'/api/speak', transcribeUrl=options.transcribeUrl||'/api/transcribe';
  const status=options.status||(()=>{});
  const setBusy=options.setBusy||((value)=>setControlsBusy(value));
  let speaking=false;
let speechAudio=null, speechUrl=null, speechController=null, speechVersion=0;
function stopSpeech(){speechVersion++;speechController?.abort();speechController=null;if(speechAudio){speechAudio.pause();speechAudio=null;}if(speechUrl){URL.revokeObjectURL(speechUrl);speechUrl=null;}if('speechSynthesis'in window)speechSynthesis.cancel();$('stop-speech').hidden=true;}
function cleanSpeech(text){return text.replace(/```[\s\S]*?```/g,'（代码请查看文字）').replace(/\[([^\]]+)\]\([^)]*\)/g,'$1').replace(/https?:\/\/\S+/g,'').replace(/[*#`|]/g,'').trim();}
async function speak(text){
  stopSpeech();text=cleanSpeech(text);if(!text)return;
  if(getState().tts?.provider!=='volc'){if(!('speechSynthesis'in window)){status('当前浏览器不支持朗读。',true);return;}const utterance=new SpeechSynthesisUtterance(text);utterance.lang='zh-CN';utterance.rate=1+Number($('speech-rate').value)/100;utterance.pitch=2**(Number($('speech-pitch').value)/12);utterance.onend=()=>{$('stop-speech').hidden=true;};utterance.onerror=()=>{$('stop-speech').hidden=true;};$('stop-speech').hidden=false;speechSynthesis.speak(utterance);return;}
  const version=speechVersion;const controller=new AbortController();speechController=controller;$('stop-speech').hidden=false;
  try{
    const pieces=text.match(/[\s\S]{1,1000}(?:[。！？\n]|$)|[\s\S]{1,1000}/g)||[text];
    for(const piece of pieces){
      if(version!==speechVersion)return;
      status('正在合成语音…');
      const response=await fetch(speakUrl,{method:'POST',headers:{...requestHeaders(),'Content-Type':'application/json'},body:JSON.stringify({text:piece,rate:Number($('speech-rate').value),pitch:Number($('speech-pitch').value)}),signal:controller.signal});
      if(!response.ok){const error=await response.json();throw new Error(error.error||'语音合成失败');}
      const blob=await response.blob();if(version!==speechVersion)return;
      speechUrl=URL.createObjectURL(blob);speechAudio=new Audio(speechUrl);status('正在播报…');
      const audio=speechAudio;
      await new Promise((resolve,reject)=>{audio.onended=resolve;audio.onerror=()=>reject(new Error('音频播放失败'));controller.signal.addEventListener('abort',resolve,{once:true});audio.play().catch(()=>reject(new Error('浏览器暂停了自动播放，请点击回复下方的“朗读”。')));});
      if(version!==speechVersion)return;
      audio.pause();URL.revokeObjectURL(speechUrl);speechUrl=null;speechAudio=null;
    }
    if(version===speechVersion)status();
  }catch(e){if(e.name!=='AbortError'&&version===speechVersion)status(e.message,true);}
  finally{if(version===speechVersion){$('stop-speech').hidden=true;speechController=null;}}
}
$('voice').onclick=()=>{speaking=!speaking;$('voice').textContent='朗读：'+(speaking?'开':'关');$('voice').setAttribute('aria-pressed',String(speaking));if(!speaking)stopSpeech();};
const canRecord=!!(navigator.mediaDevices?.getUserMedia&&window.MediaRecorder);
let recorder=null, micStream=null, recordTimer=null, recordEpoch=0, discardRecording=false;
function cleanupRecording(){clearTimeout(recordTimer);micStream?.getTracks().forEach(track=>track.stop());micStream=null;recorder=null;$('mic').textContent='说话';$('mic').setAttribute('aria-pressed','false');$('cancel-recording').hidden=true;}
async function recognizeAudio(blob){
  setBusy(true);stopSpeech();status(getState().asr?.local?'正在本机识别…':'正在发送到火山引擎识别…');
  const controller=new AbortController(), timer=setTimeout(()=>controller.abort(),90000);
  try{
    if(blob.size>8*1024*1024)throw new Error('音频不能超过8MB，请录制60秒以内的片段。');
    const response=await fetch(transcribeUrl,{method:'POST',headers:{...requestHeaders(),'Content-Type':blob.type||'application/octet-stream'},body:blob,signal:controller.signal});
    const result=await response.json();if(!response.ok)throw new Error(result.error||'识别失败');
    if(!result.text){status('未识别到说话内容，请重试。');return;}
    $('input').value+=($('input').value?'\n':'')+result.text;$('input').dispatchEvent(new Event('input'));
    status(`识别完成，用时 ${result.elapsed_seconds} 秒。请检查文字，再点击发送。`);
  }catch(e){status(e.name==='AbortError'?'识别超时，请稍后重试。':e.message,true);}
  finally{clearTimeout(timer);setBusy(false);$('input').focus();}
}
$('mic').onclick=async()=>{
  if(recorder?.state==='recording'){recorder.stop();$('mic').disabled=true;return;}
  if(isBusy())return;if(!canRecord){status('浏览器不支持录音，请导入音频文件。',true);return;}
  stopSpeech();setBusy(true);discardRecording=false;const epoch=++recordEpoch;
  $('cancel-recording').hidden=false;status('正在请求麦克风，请在浏览器中允许本次录音。');
  try{
    const stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true}});
    if(epoch!==recordEpoch){stream.getTracks().forEach(track=>track.stop());return;}
    micStream=stream;const type=['audio/webm;codecs=opus','audio/webm','audio/mp4','audio/ogg;codecs=opus'].find(x=>MediaRecorder.isTypeSupported(x));
    recorder=new MediaRecorder(stream,type?{mimeType:type}:undefined);const current=recorder,chunks=[];let bytes=0;
    current.ondataavailable=e=>{if(e.data.size){chunks.push(e.data);bytes+=e.data.size;if(bytes>8*1024*1024){discardRecording=true;if(current.state==='recording')current.stop();status('录音超过8MB，请缩短后重试。',true);}}};
    current.onerror=()=>{if(epoch!==recordEpoch)return;discardRecording=true;cleanupRecording();setBusy(false);status('录音失败，请检查麦克风。',true);};
    current.onstop=async()=>{if(epoch!==recordEpoch)return;const discard=discardRecording;const blob=new Blob(chunks,{type:current.mimeType});cleanupRecording();if(discard){setBusy(false);return;}await recognizeAudio(blob);};
    current.start(1000);$('mic').disabled=false;$('mic').textContent='停止并识别';$('mic').setAttribute('aria-pressed','true');status('正在录音，最多60秒。再次点击“停止并识别”，或取消录音。');
    recordTimer=setTimeout(()=>{if(current.state==='recording')current.stop();},59000);
  }catch(e){if(epoch!==recordEpoch)return;cleanupRecording();setBusy(false);status(e.name==='NotAllowedError'?'未获得麦克风权限，可以继续打字或导入音频。':'无法打开麦克风，请检查设备和浏览器权限。',true);}
};
$('cancel-recording').onclick=()=>{recordEpoch++;discardRecording=true;if(recorder?.state==='recording')recorder.stop();cleanupRecording();setBusy(false);status('已取消录音，没有发送音频。');};
$('audio-file').onclick=()=>{if(!isBusy())$('audio-input').click();};
$('audio-input').onchange=async()=>{const file=$('audio-input').files[0];$('audio-input').value='';if(file&&!isBusy())await recognizeAudio(file);};
if(!canRecord){$('mic').disabled=true;$('mic').title='当前浏览器不支持录音，请导入音频文件';}
$('stop-speech').onclick=()=>{stopSpeech();status('已停止播报。');};
$('voice-settings').onclick=()=>$('voice-dialog').showModal();$('close-voice').onclick=()=>$('voice-dialog').close();
for(const [id,output,key,fallback] of [['speech-rate','rate-value','jarvis-voice-rate','20'],['speech-pitch','pitch-value','jarvis-voice-pitch','2']]){
  const control=$(id);try{control.value=localStorage.getItem(key)||fallback;}catch{}
  const update=()=>{$(output).textContent=(Number(control.value)>=0?'+':'')+control.value+(id==='speech-rate'?'%':'');try{localStorage.setItem(key,control.value);}catch{}};control.oninput=update;update();
}
$('test-voice').onclick=()=>speak('你好，我是贾维斯。你可以调整语速和音调，让我们的沟通更自然。');
window.addEventListener('pagehide',()=>{discardRecording=true;recordEpoch++;if(recorder?.state==='recording')recorder.stop();cleanupRecording();stopSpeech();});

  function setControlsBusy(value){for(const id of ['mic','audio-file'])$(id).disabled=value;$('mic').disabled=value||!canRecord;}
  function updateNotice(){
$('voice-notice').textContent=getState().asr?.engine==='volc'?'语音发送至火山引擎识别 · 识别文字可修改后发送 · 录音不长期保存':'本地语音识别 · 识别文字可修改后发送 · 云端聊天会发送文字';
  }
  return {speak,stopSpeech,canRecord,setBusy:setControlsBusy,updateNotice,enabled:()=>speaking};
};
