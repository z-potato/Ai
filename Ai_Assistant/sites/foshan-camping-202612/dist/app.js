(() => {
  'use strict';
  const trips = window.TRIPS || [];
  const $ = id => document.getElementById(id);
  const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  let active = trips.find(t => t.id === 'yingde') || trips[0];
  let lastPhotoButton = null;
  const safeSource = u => /^https:\/\/[^\s"'<>]+$/i.test(u || '') ? u : '';
  function select(id, scroll = false) {
    const trip = trips.find(t => t.id === id);
    if (!trip) return;
    active = trip;
    $('detail').innerHTML = window.renderTrip(trip);
    document.querySelectorAll('[data-select]').forEach(button => {
      const yes = button.dataset.select === id;
      button.classList.toggle('selected', yes);
      button.classList.toggle('active', yes);
      button.setAttribute('aria-pressed', String(yes));
    });
    $('feedback').textContent = '';
    if (scroll) $('detail').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth',block:'start'});
  }
  $('cards').innerHTML = trips.map(t => `<button type="button" class="trip-card" data-select="${esc(t.id)}" aria-pressed="false" aria-controls="detail"><img src="${esc(t.photos[0].src)}" alt="${esc(t.photos[0].alt)}" loading="lazy" width="640" height="426"><span class="card-body"><span class="card-tag">${esc(t.tag)}</span><strong class="card-name">${esc(t.name)}</strong><span class="card-region">${esc(t.region)}</span><span class="card-bottom"><span>${esc(t.days)}</span><span class="card-budget">¥${t.budget[0]}—${t.budget[1]} / 两人</span></span></span></button>`).join('');
  $('tabs').removeAttribute('role');
  $('tabs').innerHTML = trips.map(t => `<button type="button" class="tab" data-select="${esc(t.id)}" aria-pressed="false" aria-controls="detail">${esc(t.region.split(' · ')[1] || t.name)}</button>`).join('');
  $('cards').addEventListener('click', e => { const b = e.target.closest('[data-select]'); if (b) select(b.dataset.select,true); });
  $('tabs').addEventListener('click', e => { const b = e.target.closest('[data-select]'); if (b) select(b.dataset.select,false); });
  $('detail').addEventListener('click', e => {
    const b = e.target.closest('[data-photo]');
    if (!b) return;
    const p = active.photos[Number(b.dataset.photo)];
    if (!p) return;
    lastPhotoButton = b;
    $('lightbox-image').src = p.src;
    $('lightbox-image').alt = p.alt;
    $('lightbox-caption').textContent = `${p.title} · ${p.caption} 图片来源：${p.credit}`;
    $('lightbox-source').href = safeSource(p.source);
    $('lightbox-source').textContent = '查看图片原始来源';
    $('lightbox-source').target = '_blank';
    $('lightbox').showModal();
  });
  $('lightbox-close').addEventListener('click', () => $('lightbox').close());
  $('lightbox').addEventListener('click', e => {
    if (e.target !== $('lightbox')) return;
    const r = $('lightbox').getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) $('lightbox').close();
  });
  $('lightbox').addEventListener('close', () => { if (lastPhotoButton?.isConnected) lastPhotoButton.focus(); });
  const checks = [
    '核对实际佛山起点、营地定位与导航里程',
    '书面确认指定日期自带帐篷过夜及两人总价',
    '确认热水卫浴、夜间值守、停车及用电功率',
    '查冷空气、大风、降雨与森林火险预警',
    '检查睡袋舒适温标、防风与防潮装备',
    '确认退改及酒店退路；肇庆另查载车渡运和末班'
  ];
  const key = 'foshan-camping-202612-checks-v1';
  let saved = [];
  try { const data = JSON.parse(localStorage.getItem(key) || '[]'); if (Array.isArray(data)) saved = data; } catch {}
  $('checklist').innerHTML = checks.map((s,i) => `<li><label class="check-item"><input type="checkbox" data-check="${i}" ${saved.includes(i) ? 'checked' : ''}><span>${esc(s)}</span></label></li>`).join('');
  $('checklist').addEventListener('change', () => {
    const values = [...$('checklist').querySelectorAll('input:checked')].map(x => Number(x.dataset.check));
    try { localStorage.setItem(key,JSON.stringify(values)); } catch { $('feedback').textContent = '当前浏览器无法保存清单，勾选仅在本次浏览有效。'; }
  });
  $('print').addEventListener('click', () => window.print());
  $('copy').addEventListener('click', async () => {
    const text = `${active.region}｜${active.name}｜${active.days}\n日期：2026年${active.dates}\n路线：${active.stops.join(' · ')}\n单程规划：${active.drive}\n两人准备金：¥${active.budget.join('—')}（非报价）\n营地：${active.camp.name}，指定日期过夜接待待确认。`;
    try { await navigator.clipboard.writeText(text); $('feedback').textContent = '已复制当前路线摘要。'; }
    catch { $('feedback').textContent = '未能自动复制，请手动选择下方摘要：\n' + text; const r = document.createRange(); r.selectNodeContents($('feedback')); const s = window.getSelection(); s.removeAllRanges(); s.addRange(r); }
  });
  if (active) select(active.id);
})();
