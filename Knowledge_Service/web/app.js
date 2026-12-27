let token = '', timer, offset = 0;
const $ = id => document.getElementById(id);
const notify = value => { $('message').textContent = value; };
async function api(path, body) {
  const response = await fetch('/api/' + path, {
    method: body === undefined ? 'GET' : 'POST',
    headers: {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'},
    ...(body === undefined ? {} : {body: JSON.stringify(body)})
  });
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : '请求失败，请检查输入。');
  return data;
}
function element(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}
async function status() {
  const data = await api('status');
  $('stats').textContent = `${data.counts.ready || 0} 份可检索资料 · ${data.counts.error || 0} 份待处理`;
  $('sources').textContent = data.sources.map(s => `${s.name}：${s.path}`).join(' ｜ ');
  $('scan').disabled = data.scanning;
  const last = data.last_scan;
  $('scan-info').textContent = data.scanning ? '正在更新索引，可继续搜索已完成的资料…' : last
    ? `上次扫描：${new Date(last.finished_at || last.started_at).toLocaleString()} · ${last.status}　` +
      (last.report.sources || []).map(s => `${s.id}: ${s.status}，${s.files} 个文件${s.messages.length ? '；' + s.messages.join('；') : ''}`).join(' ｜ ')
    : '尚未建立索引。';
  return data;
}
$('connect').onclick = async () => {
  token = $('token').value.trim();
  try {
    const data = await status();
    $('source').replaceChildren(element('option', '全部资料'));
    $('source').firstChild.value = '';
    for (const source of data.sources) {
      const option = element('option', source.name); option.value = source.id; $('source').append(option);
    }
    $('token').value = ''; $('login').hidden = true; $('workspace').hidden = false;
    notify('已连接。'); clearInterval(timer);
    timer = setInterval(() => status().catch(e => notify(e.message)), 5000);
  } catch (e) { token = ''; notify(e.message); }
};
$('logout').onclick = () => {
  token = ''; clearInterval(timer); $('workspace').hidden = true; $('login').hidden = false;
  $('results').replaceChildren(); $('document-list').replaceChildren(); notify('已断开。');
};
$('scan').onclick = async () => {
  $('scan').disabled = true; notify('正在扫描资料目录…');
  try { const result = await api('scan', {}); notify(`更新完成：新增/更新 ${result.indexed}，未变化 ${result.unchanged}，待处理 ${result.errors}。`); }
  catch (e) { notify(e.message); }
  finally { await status().catch(e => notify(e.message)); }
};
$('search-form').onsubmit = async event => {
  event.preventDefault(); notify('搜索中…');
  try {
    const data = await api('search', {query: $('query').value, source_id: $('source').value || null, limit: 8});
    $('results').replaceChildren();
    for (const [i, result] of data.results.entries()) {
      const card = element('article', '', 'result');
      card.append(element('h3', `[${i + 1}] ${result.relative_path}`),
        element('div', `${result.source_id} · ${result.location}${result.truncated ? ' · 原文件仅部分建立索引' : ''}`, 'muted'),
        element('pre', result.text), element('div', result.path, 'path'));
      $('results').append(card);
    }
    notify(data.results.length ? `找到 ${data.results.length} 个相关片段。` : '没有找到相关片段。请尝试资料中的关键词，或检查索引情况。');
  } catch (e) { notify(e.message); }
};
async function documents() {
  try {
    const data = await api(`documents?limit=100&offset=${offset}`);
    $('document-list').replaceChildren();
    for (const doc of data.documents) {
      const node = element('div', '', 'document');
      node.append(element('strong', doc.relative_path), element('div',
        `${doc.source_id} · ${doc.status}${doc.truncated ? ' · 部分索引' : ''}${doc.error ? ' · ' + doc.error : ''}`, 'muted'));
      $('document-list').append(node);
    }
    $('page-label').textContent = `第 ${offset / 100 + 1} 页`;
    $('previous').disabled = offset === 0; $('next').disabled = data.documents.length < 100;
  } catch(e) { notify(e.message); }
}
$('documents').onclick = () => { offset = 0; documents(); };
$('previous').onclick = () => { offset = Math.max(0, offset - 100); documents(); };
$('next').onclick = () => { offset += 100; documents(); };
