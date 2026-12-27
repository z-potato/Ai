'use strict';
const $ = id => document.getElementById(id);
const token = document.querySelector('meta[name="jarvis-token"]').content;
let chat = null, busy = false, state = {}, live = null;
const labels = {list_files:'浏览工作区',read_file:'读取文件',write_file:'写入文件',remember:'保存记忆',forget:'删除记忆',recall:'读取记忆',system_status:'查询系统',launch_app:'启动软件'};
async function api(path, body) {
  const response = await fetch(path, {method:body?'POST':'GET',headers:{'Content-Type':'application/json','X-Jarvis-Token':token},body:body?JSON.stringify(body):undefined});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || '请求失败');
  return data;
}
function element(tag, cls, text) {const el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el;}
function status(text='', error=false) {$('status').textContent=text;$('status').className=error?'error':'';}
function setBusy(value) {busy=value;for(const id of ['send','new','input'])$(id).disabled=value;voice.setBusy(value);document.querySelectorAll('.action button, #history button').forEach(x=>x.disabled=value);}
function message(role, text) {const el=element('article','message '+role);el.append(element('div','speaker',role==='user'?'你':'JARVIS'),element('div','content',text));if(role==='assistant'&&text){const read=element('button','read-message','朗读');read.onclick=()=>voice.speak(text);el.append(read);}$('messages').append(el);return el;}
function scroll() {$('messages').scrollTop=$('messages').scrollHeight;}
function render() {
  $('messages').replaceChildren();live=null;
  $('welcome').hidden=!!chat?.messages.length;
  if(!chat)return;
  for(const msg of chat.messages) {
    if(['user','assistant'].includes(msg.role) && msg.content) message(msg.role,msg.content);
    if(msg.role==='tool') {const detail=element('details','tool');detail.append(element('summary','',labels[msg.name]||msg.name),element('pre','',msg.content));$('messages').append(detail);}
  }
  if(chat.pending) {
    const pending=chat.pending, box=element('div','action');
    box.append(element('strong','', '等待你的确认 · '+(labels[pending.call.function.name]||pending.call.function.name)),element('pre','',JSON.stringify(pending.args,null,2)));
    if(pending.call.function.name==='write_file')box.append(element('p','',pending.before?'将替换已有文件的全部内容。':'将在工作区创建文件。'));
    for(const [text,approved,cls] of [['确认执行',true,'yes'],['取消操作',false,'no']]) {const b=element('button',cls,text);b.onclick=()=>task('/api/approve',{id:chat.id,action_id:pending.id,approved});box.append(b);}
    $('messages').append(box);
  }
  scroll();
}
async function refresh() {
  state=await api('/api/state');$('model').textContent=state.model+' · '+(state.provider==='ollama'?'本地模型':'云端模型');$('workspace').textContent=state.workspace;
  voice.updateNotice();
  $('history').replaceChildren();
  for(const item of state.chats){const b=element('button',item.id===chat?.id?'active':'',item.title);b.title=item.title;b.disabled=busy;b.onclick=async()=>{if(busy)return;try{chat=await api('/api/chat?id='+item.id);render();await refresh();status();}catch(e){status(e.message,true)}};$('history').append(b);}
  $('memory-list').replaceChildren();
  for(const [key,value] of Object.entries(state.memories)){const div=element('div','memory-item');div.append(element('b','',key),element('span','',value));$('memory-list').append(div);}
  if(!Object.keys(state.memories).length)$('memory-list').append(element('p','','还没有保存的记忆。'));
}
async function task(path, body) {
  if(busy)return;setBusy(true);status('正在思考…');
  const oldCount=chat?.messages.length||0;
  try {
    const response=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-Jarvis-Token':token},body:JSON.stringify({...body,stream:true})});
    if(!response.ok){const err=await response.json();throw new Error(err.error||'请求失败');}
    const reader=response.body.getReader(), decoder=new TextDecoder();let buffer='',doneEvent=false;
    while(true){const {value,done}=await reader.read();buffer+=decoder.decode(value||new Uint8Array(),{stream:!done});let pos;
      while((pos=buffer.indexOf('\n'))>=0){const line=buffer.slice(0,pos);buffer=buffer.slice(pos+1);if(!line.trim())continue;const event=JSON.parse(line);
        if(event.type==='delta'){status('正在回复…');if(!live){live=message('assistant','');live.classList.add('typing');}$('welcome').hidden=true;live.querySelector('.content').textContent+=event.text;scroll();}
        if(event.type==='done'){chat=event.chat;doneEvent=true;render();status(chat.pending?'请检查操作内容，然后确认或取消。':'');}
        if(event.type==='error')throw new Error(event.error);
      }if(done)break;
    }
    if(!doneEvent)throw new Error('连接中断，请重试。');
    if(voice.enabled() && chat.messages.length>oldCount){const last=chat.messages.at(-1);if(last.role==='assistant'&&last.content)voice.speak(last.content);}
  } catch(e) {
    if(chat?.id){try{chat=await api('/api/chat?id='+chat.id);render();}catch{}}
    status(e.message+' ' ,true);const retry=element('button','','重试');retry.onclick=()=>task('/api/retry',{id:chat.id});$('status').append(retry);
  } finally {setBusy(false);await refresh().catch(e=>status(e.message,true));$('input').focus();}
}
async function send(text) {
  if(busy||!text.trim())return;
  try{if(!chat)chat=await api('/api/new',{});if(chat.pending){status('请先确认或取消待执行操作。',true);return;}
    $('input').value='';$('input').style.height='auto';$('welcome').hidden=true;message('user',text);scroll();await task('/api/message',{id:chat.id,content:text});
  }catch(e){status(e.message,true);}
}
$('composer').onsubmit=e=>{e.preventDefault();send($('input').value);};
$('input').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();send($('input').value);}};
$('input').oninput=()=>{$('input').style.height='auto';$('input').style.height=Math.min($('input').scrollHeight,180)+'px';};
$('new').onclick=()=>{if(busy)return;chat=null;render();refresh().catch(e=>status(e.message,true));status();$('input').focus();};
document.querySelectorAll('[data-prompt]').forEach(b=>b.onclick=()=>send(b.dataset.prompt));
$('memory').onclick=()=>{$('memory-dialog').showModal();};$('close-memory').onclick=()=>$('memory-dialog').close();
const voice=createVoiceController({getState:()=>state,isBusy:()=>busy,setBusy,status,requestHeaders:()=>({'X-Jarvis-Token':token})});
refresh().catch(e=>status(e.message,true));
