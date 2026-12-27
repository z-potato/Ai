(function(){
"use strict";
function esc(v){
  if(v===null||v===undefined)return "";
  return String(v).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;");
}
function url(u,allowAssets){
  var s=String(u==null?"":u);
  if(/^https:\/\/[^\s"'<>]+$/i.test(s))return esc(s);
  if(allowAssets&&/^assets\/[^\s"'<>]+$/i.test(s))return esc(s);
  return "";
}
function link(item){
  var h=url(item.url,false);
  var label=esc(item.label);
  return h?'<li><a rel="noopener noreferrer" target="_blank" href="'+h+'">'+label+'</a></li>':'<li>'+label+'</li>';
}
window.renderTrip=function(t){
  if(!t)return "";
  var out=[];
  var photos=t.photos||[],schedule=t.schedule||[],costs=t.costs||[],sources=t.sources||[],stops=t.stops||[];
  out.push('<article class="trip" data-trip="'+esc(t.id)+'">');
  out.push('<header class="trip-head"><p class="trip-tag">'+esc(t.tag)+'</p><h2>'+esc(t.name)+'</h2><p class="trip-region">'+esc(t.region)+' · '+esc(t.days)+'</p><p class="trip-meta">日期：'+esc(t.dates)+'（备用：'+esc(t.alternate)+'）</p><p class="trip-meta">单程 '+esc(t.drive)+'；总里程 '+esc(t.total)+'</p></header>');
  out.push('<section class="trip-intro"><h3>路线概述</h3><p>'+esc(t.intro)+'</p><p class="trip-audience">适合：'+esc(t.audience)+'</p></section>');
  out.push('<section class="trip-stops"><h3>路线示意</h3><ol class="stops">');
  stops.forEach(function(s){out.push('<li>'+esc(s)+'</li>');});
  out.push('</ol><p class="note">线性示意，非导航实测。</p></section>');
  out.push('<section class="trip-photos"><h3>地点实景</h3><p class="note">照片为历史风貌参考，不证明当前营业状态、日期天气或设备。</p><div class="gallery">');
  photos.forEach(function(p,i){
    var img=url(p.src,true),href=url(p.source,false);
    out.push('<figure class="photo"><button type="button" class="photo-frame" data-photo="'+i+'" aria-label="放大照片：'+esc(p.title)+'">');
    out.push('<img src="'+img+'" alt="'+esc(p.alt)+'" loading="lazy">');
    out.push('<span class="photo-title">'+esc(p.title)+'</span></button><figcaption><p>'+esc(p.caption)+'</p><p class="photo-credit">'+esc(p.credit)+'</p>');
    if(img==="")out.push('<p class="note">图片待补</p>');
    if(href)out.push('<a class="photo-source" rel="noopener noreferrer" target="_blank" href="'+href+'">来源</a>');
    out.push('</figcaption></figure>');
  });
  out.push('</div></section>');
  out.push('<section class="trip-schedule"><h3>日程</h3>');
  schedule.forEach(function(d){
    out.push('<div class="day"><p class="day-label">'+esc(d.day)+'</p><h4>'+esc(d.title)+'</h4><ul class="day-items">');
    (d.items||[]).forEach(function(it){out.push('<li>'+esc(it)+'</li>');});
    out.push('</ul><p class="day-sleep">住宿：'+esc(d.sleep)+'</p></div>');
  });
  out.push('</section>');
  var c=t.camp||{};
  out.push('<section class="trip-camp"><h3>营地：'+esc(c.name)+'</h3><dl class="camp">');
  out.push('<dt>证据</dt><dd>'+esc(c.evidence)+'</dd><dt>出发前核验</dt><dd>'+esc(c.confirm)+'</dd><dt>退路</dt><dd>'+esc(c.fallback)+'</dd></dl></section>');
  out.push('<section class="trip-costs"><h3>预算估算</h3><table class="costs"><thead><tr><th>项目</th><th>下限（元）</th><th>上限（元）</th></tr></thead><tbody>');
  var mn=0,mx=0;
  costs.forEach(function(c2){var a=Number(c2.min),b=Number(c2.max);if(isFinite(a))mn+=a;if(isFinite(b))mx+=b;out.push('<tr><td>'+esc(c2.label)+'</td><td>'+esc(c2.min)+'</td><td>'+esc(c2.max)+'</td></tr>');});
  out.push('</tbody><tfoot><tr><th>合计规划区间</th><th>'+mn+'</th><th>'+mx+'</th></tr></tfoot></table>');
  var bud=t.budget||[];
  out.push('<p class="budget">准备金区间：'+esc(bud[0])+'—'+esc(bud[1])+'元（2成人1车）</p><p class="note">燃油按0.6元/km假设，非当日油价；营位/酒店为准备金额度，非报价，改酒店须重算。</p></section>');
  out.push('<section class="trip-sources"><h3>资料来源</h3><ul class="sources">');
  sources.forEach(function(s){out.push(link(s));});
  out.push('</ul></section></article>');
  return out.join("");
};
})();
