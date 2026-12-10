/* SPDX-FileCopyrightText: 2026 Solarity AI LLC <https://solarityai.com> */
/* SPDX-License-Identifier: LicenseRef-Solarity-AI-Use */
/* Hermes archive planner. Data: models.js (window.HERMES_MODELS), never fetched. Fixtures: ?state=<name>; selection: ?m=1,2,5 */
(function(){
'use strict';
var PLANS = [2,5,10,20,30];
var REPO_URL = 'https://github.com/Solarity-AI/hermes-huggingface-to-google-drive';
var UNC_NOTE = "Community fine-tunes with refusals removed. Follow each model's license.";
var GROUPS = [{id:'frontier',name:'Frontier'},{id:'uncensored',name:'Uncensored'}];
var MODELS = [], PER_DAY = 730, UPDATED = '', TYPICAL = [];
var S = {sel:new Set(), q:'', group:'all', sort:'size', open:false, view:'ready', done:null};

function $(s){return document.querySelector(s);}
function $$(s){return Array.prototype.slice.call(document.querySelectorAll(s));}
function esc(s){return String(s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function gb1(n){return n.toLocaleString('en-US',{minimumFractionDigits:1,maximumFractionDigits:1});}
function int(n){return Math.round(n).toLocaleString('en-US');}
function r2(x){return Math.round(x*100)/100;}
function sumGb(list){return Math.round(list.reduce(function(a,m){return a+m.gb;},0)*10)/10;}
function icon(id){return '<svg class="i" aria-hidden="true"><use href="#'+id+'"/></svg>';}
function plural(n,w){return n+' '+w+(n===1?'':'s');}
function inGroup(g){return MODELS.filter(function(m){return m.group===g;});}
function picked(){return MODELS.filter(function(m){return S.sel.has(m.n);});}
function licenseText(l){return l==='unknown' ? 'license not stated' : (l==='other' ? 'other license' : l);}

/* days = ceil(GB / 730); plan = smallest of 2/5/10/20/30 TB that holds TB x 1.05 */
function calc(list){
  var gb = sumGb(list), tb = gb/1000, need = tb*1.05, plan = null;
  for (var i=0;i<PLANS.length;i++){ if (PLANS[i] >= need){ plan = PLANS[i]; break; } }
  return {gb:gb, tb:tb, days:Math.ceil(gb/PER_DAY), plan:plan, over:list.length>0 && plan===null};
}
function queueJson(list){
  return JSON.stringify(list.map(function(m){return {repo:m.repo, gb:m.gb, group:m.group};}), null, 2);
}
function setData(d){
  if (!d || !Array.isArray(d.models) || !d.models.length) return false;
  PER_DAY = d.drive_gb_per_day || 730; UPDATED = d.updated || '';
  /* 4 token tones in turn, so neighbours on the map differ */
  MODELS = d.models.map(function(m,i){ return Object.assign({}, m, {n:i+1, tone:'var(--map-'+(i%4+1)+')'}); });
  TYPICAL = inGroup('frontier').map(function(m){return m.n;});
  return true;
}

/* capacity map: 1 block = 100 GB, 1 row = 1 TB */
function layout(list){
  var c = 0, segs = [];
  list.forEach(function(m){ segs.push({m:m, a:c, b:c+m.gb}); c += m.gb; });
  return {segs:segs, total:c, head:c*1.05};
}
function cellHtml(k, L, ghost){
  var a = k*100, b = a+100, stops = [], pos = 0, ms = [];
  L.segs.forEach(function(s){
    if (s.b <= a || s.a >= b) return;
    var x0 = r2(Math.max(s.a,a)-a), x1 = r2(Math.min(s.b,b)-a);
    if (x0 > pos) stops.push('transparent '+pos+'% '+x0+'%');
    stops.push(s.m.tone+' '+x0+'% '+x1+'%'); pos = x1; ms.push(s.m.n);
  });
  var layers = [], sizes = [], poss = [], style = '';
  if (stops.length){
    if (pos < 100) stops.push('transparent '+pos+'% 100%');
    layers.push('linear-gradient(to right,'+stops.join(',')+')'); sizes.push('100% 100%'); poss.push('0 0');
  }
  var h0 = Math.max(L.total,a), h1 = Math.min(L.head,b), head = L.total > 0 && h1 > h0;
  if (head){
    var w = r2(h1-h0), p = w >= 100 ? 0 : r2((h0-a)/(100-w)*100);
    layers.push('repeating-linear-gradient(135deg,var(--control-line) 0 2px,transparent 2px 6px)'); sizes.push(w+'% 100%'); poss.push(p+'% 0');
  }
  if (layers.length) style = ' style="background-image:'+layers.join(',')+';background-size:'+sizes.join(',')+';background-position:'+poss.join(',')+'"';
  var full = L.segs.some(function(s){return s.a <= a && s.b >= b;}) ? ' full' : '';
  return '<div class="cell'+full+'" data-k="'+k+'" data-m="'+ms.join(',')+'" data-h="'+(head?1:0)+'" data-g="'+(ghost?1:0)+'""'+style+'></div>';
}
function rowsHtml(from, to, L, ghost){
  var h = '';
  for (var r=from; r<to; r++){
    h += '<div class="brow"><span class="tb" aria-hidden="true">'+(r+1)+'</span><div class="cells">';
    for (var c=0;c<10;c++) h += cellHtml(r*10+c, L, ghost);
    h += '</div></div>';
  }
  return h;
}
function renderBoard(){
  var board = $('#board'), list = S.view==='ready' ? picked() : [], t = calc(list), L = layout(list);
  var planRows = t.plan || (t.over ? 30 : 10), total = Math.max(planRows, 10), h;
  var tab = 'Your Google Drive' + (S.view!=='ready' ? '' : (t.plan ? ', '+t.plan+' TB plan' : (t.over ? ', over 30 TB' : '')));
  board.classList.toggle('busy', S.view==='loading');
  board.dataset.rows = total;
  h = '<div class="plan'+(t.plan ? '' : ' none')+'"><span class="tab tab-drive">'+tab+'</span>'+rowsHtml(0, planRows, L, false)+'</div>';
  if (total > planRows) h += '<div class="ghost">'+rowsHtml(planRows, total, L, true)+'</div>';
  board.innerHTML = h;
  board.setAttribute('aria-label', list.length
    ? 'Drive capacity map: '+gb1(t.gb)+' GB picked fills '+r2(t.gb/100)+' of '+(planRows*10)+' blocks'+(t.plan ? ' on the '+t.plan+' TB plan.' : '.')
    : 'Drive capacity map: no blocks filled.');
  $('#readout').textContent = S.view==='loading' ? 'The map fills in when the model sizes have loaded.'
    : (S.view==='error' ? 'The map stays empty until the model list loads.'
    : (list.length ? 'Point at or tap a block to see which model it holds.' : 'No blocks yet. Tick a model and its blocks appear here.'));
}
function readCell(c){
  var k = +c.dataset.k, ms = c.dataset.m ? c.dataset.m.split(',').map(Number) : [], t = calc(picked());
  var parts = ms.map(function(n){ var m = MODELS[n-1]; return '<b>'+esc(m.repo)+'</b> ('+gb1(m.gb)+' GB)'; });
  if (c.dataset.h==='1') parts.push('5% headroom kept free');
  var txt = parts.length ? parts.join(', ') : (c.dataset.g==='1' ? 'outside the plan: space a bigger plan would add' : 'free space on the '+(t.plan ? t.plan+' TB ' : '')+'plan');
  $('#readout').innerHTML = 'Block '+(k+1)+' ('+r2(k/10)+' to '+r2((k+1)/10)+' TB): '+txt+'.';
}
function highlight(n){
  $$('#board .cell').forEach(function(c){
    var ms = c.dataset.m ? c.dataset.m.split(',') : [];
    c.classList.toggle('dim', n != null && ms.indexOf(String(n)) < 0);
  });
}

/* totals */
function renderTotals(){
  var body = $('#totals-body'), note = $('#totals-note'), dl = $('#dl'), done = $('#totals-done');
  var list = picked(), t = calc(list), msg = null;
  done.innerHTML = '';
  if (S.view==='loading') msg = ['Loading model sizes…', 'Totals appear as soon as the models have loaded.'];
  else if (S.view==='error') msg = ['No sizes to total yet.', 'Retry loading the model list to plan your archive.'];
  else if (!list.length) msg = ['Pick models to see TB, days and the Drive plan you need', 'The download turns on when at least 1 model is ticked.'];
  if (msg){ body.innerHTML = '<p class="t-msg">'+msg[0]+'</p>'; note.textContent = msg[1]; dl.disabled = true; return; }
  var fig = function(v, unit, long, short){
    return '<div><span class="fig-v">'+v+'<small>'+unit+'</small></span><span class="fig-l"><span class="l-long">'+long+'</span><span class="l-short">'+short+'</span></span></div>';
  };
  body.innerHTML = '<div class="figs">'+
    fig(t.tb.toFixed(2), 'TB', gb1(t.gb)+' GB picked', 'picked')+
    fig(t.days, t.days===1?'day':'days', 'at '+PER_DAY+' GB a day, rounded up', 'at '+PER_DAY+' GB a day')+
    fig(t.plan || '30+', 'TB', t.plan ? 'smallest Google One plan with 5% headroom' : 'larger than the 30 TB plan: untick some models', 'Drive plan')+
    '</div><div class="ladder" role="list" aria-label="Google One plans">'+PLANS.map(function(p){
      var fits = t.plan===p, small = t.plan===null || p < t.plan;
      return '<span role="listitem" class="'+(fits ? 'need' : (small ? 'small-plan' : ''))+'">'+p+' TB'+(fits ? ' fits' : '')+'<span class="vh">'+(fits ? '' : (small ? ', too small' : ', more than needed'))+'</span></span>';
    }).join('')+'</div>';
  note.textContent = 'Saves your '+plural(list.length,'model')+' as queue.json. Put it in the repo folder before setup step 4.';
  dl.disabled = false;
  if (S.done){
    done.innerHTML = '<p class="t-done">'+icon('i-check')+'<span>queue.json downloaded: '+plural(S.done.n,'model')+', '+int(S.done.gb)+' GB. Next: <a href="#step-1">setup step 1</a></span></p>';
  }
}

/* list */
function sorted(list){
  var l = list.slice();
  if (S.sort==='size') l.sort(function(a,b){return b.gb-a.gb || a.n-b.n;});
  else if (S.sort==='likes') l.sort(function(a,b){return b.likes-a.likes || a.n-b.n;});
  else l.sort(function(a,b){return a.repo.toLowerCase().localeCompare(b.repo.toLowerCase());});
  return l;
}
function rowHtml(m){
  var on = S.sel.has(m.n), meta = [licenseText(m.license)];
  if (m.task) meta.push(m.task);
  meta.push(int(m.likes)+' likes');
  return '<div class="row'+(on?' is-sel':'')+'" data-n="'+m.n+'"><label class="pick">'+
    '<input class="cb" type="checkbox" data-n="'+m.n+'" data-fk="cb-'+m.n+'"'+(on?' checked':'')+'>'+
    '<span class="tag"><i class="sw'+(on?'':' off')+'" style="background:'+m.tone+'"></i>'+m.n+'</span>'+
    '<span class="body"><span class="repo">'+esc(m.repo)+'</span><span class="meta">'+esc(meta.join(', '))+'</span></span>'+
    '<span class="c c-lic">'+esc(licenseText(m.license))+'</span>'+
    '<span class="c c-task">'+(m.task ? esc(m.task) : 'not stated')+'</span>'+
    '<span class="c c-likes">'+int(m.likes)+'</span>'+
    '<span class="c c-dl">'+int(m.downloads)+'</span>'+
    '<span class="size">'+gb1(m.gb)+' GB</span></label>'+
    '<a class="hf-link" href="'+esc(m.url)+'" target="_blank" rel="noopener" aria-label="Open '+esc(m.repo)+' on Hugging Face" title="Open on Hugging Face">'+icon('i-ext')+'</a></div>';
}
var COLHEAD = '<div class="colhead" aria-hidden="true"><span></span><span>#</span><span>Hugging Face repo</span><span>License</span><span>Task</span><span class="r">Likes</span><span class="r">Downloads</span><span class="r">Size</span><span></span></div>';
function skeleton(){
  var h = '<div class="group" aria-busy="true"><div class="ghead"><div><h3>Loading models…</h3><span class="gmeta">Reading sizes, likes and licenses</span></div></div><div class="rows">';
  for (var i=0;i<10;i++){
    h += '<div class="row"><span class="pick"><span class="sk sk-box" style="grid-area:cb"></span><span class="sk" style="grid-area:tag;width:32px"></span>'+
      '<span class="body"><span class="sk" style="width:'+(40+i*13%40)+'%"></span><span class="sk" style="width:44%"></span></span>'+
      '<span class="sk" style="grid-area:size;width:72px"></span></span><span></span></div>';
  }
  return h + '</div></div>';
}
function errorHtml(){
  return '<div class="notice err" role="alert"><h3>'+icon('i-alert')+'The model list did not load</h3>'+
    '<p>Check your connection, then retry. Your selection stays in the address.</p>'+
    '<div class="cta"><button class="btn btn-primary" type="button" data-act="retry" data-fk="retry">'+icon('i-retry')+' Retry</button>'+
    '<a class="btn" href="'+REPO_URL+'/blob/main/queue.json" rel="noopener">Open queue.json on GitHub '+icon('i-ext')+'</a></div></div>';
}
function renderList(){
  var host = $('#list'), ae = document.activeElement, fk = ae && ae.dataset ? ae.dataset.fk : null;
  var busy = S.view !== 'ready';
  $('#q').disabled = busy; $('#sort').disabled = busy; $('#clear').disabled = busy || S.sel.size===0;
  $$('#seg button').forEach(function(b){ b.disabled = busy; b.setAttribute('aria-pressed', String(b.dataset.g===S.group)); });
  $('#updated').textContent = UPDATED && !busy ? 'Model data updated '+UPDATED : (S.view==='loading' ? 'Model data is loading' : 'Model data is not loaded');
  if (S.view==='loading'){ host.innerHTML = skeleton(); $('#count').textContent = 'Loading models…'; return; }
  if (S.view==='error'){ host.innerHTML = errorHtml(); $('#count').textContent = 'Model list unavailable'; return; }
  var q = S.q.trim().toLowerCase(), html = '', hitsAll = 0;
  GROUPS.forEach(function(g){
    if (S.group !== 'all' && S.group !== g.id) return;
    var all = inGroup(g.id);
    var hits = sorted(all.filter(function(m){return !q || m.repo.toLowerCase().indexOf(q) >= 0;}));
    hitsAll += hits.length;
    var open = g.id==='frontier' || S.open, unc = g.id==='uncensored';
    html += '<section class="group" data-group="'+g.id+'"><div class="ghead"><div><h3>'+g.name+'</h3>'+
      '<span class="gmeta">'+all.length+' models, '+gb1(sumGb(all))+' GB, <span data-gsel="'+g.id+'"></span> selected'+(q ? ', '+hits.length+' match'+(hits.length===1?'':'es') : '')+'</span></div><div class="gbtns">';
    if (open) html += '<button class="btn-text" type="button" data-act="all" data-g="'+g.id+'" data-fk="all-'+g.id+'"></button>';
    if (unc) html += '<button class="btn btn-sm gtoggle" type="button" data-act="toggle" data-fk="toggle" aria-expanded="'+open+'">'+(open ? 'Hide models' : 'Show models')+' '+icon('i-chev')+'</button>';
    html += '</div></div>';
    if (unc) html += '<p class="gnote">'+UNC_NOTE+(open ? '' : ' Off until you open this group and tick them.')+'</p>';
    if (open) html += hits.length ? COLHEAD+'<div class="rows">'+hits.map(rowHtml).join('')+'</div>' : '<p class="muted">No match in this group.</p>';
    html += '</section>';
  });
  if (q && hitsAll===0){
    html = '<div class="notice"><h3>No model matches "'+esc(S.q.trim())+'"</h3><p>Search looks at the repo id, for example "Kimi" or "HauhauCS".</p>'+
      '<div class="cta"><button class="btn" type="button" data-act="clearq" data-fk="clearq">Clear search</button></div></div>';
  }
  host.innerHTML = html;
  paintStates();
  if (fk){ var el = host.querySelector('[data-fk="'+fk+'"]'); if (el) el.focus({preventScroll:true}); }
}
/* The models a group's Select/Clear button acts on: the search matches while a search is active, else the whole group. */
function scopeOf(gid){
  var q = S.q.trim().toLowerCase(), all = inGroup(gid);
  return q ? all.filter(function(m){return m.repo.toLowerCase().indexOf(q) >= 0;}) : all;
}
function paintStates(){
  $$('#list .row[data-n]').forEach(function(r){
    var on = S.sel.has(+r.dataset.n);
    r.classList.toggle('is-sel', on);
    r.querySelector('.cb').checked = on;
    r.querySelector('.sw').classList.toggle('off', !on);
  });
  GROUPS.forEach(function(g){
    var all = inGroup(g.id), n = all.filter(function(m){return S.sel.has(m.n);}).length;
    var sp = document.querySelector('[data-gsel="'+g.id+'"]'); if (sp) sp.textContent = n;
    var b = document.querySelector('[data-act="all"][data-g="'+g.id+'"]');
    if (b){
      var sc = scopeOf(g.id), full = sc.length > 0 && sc.every(function(m){return S.sel.has(m.n);});
      var whole = sc.length === all.length;
      b.hidden = sc.length === 0;
      b.textContent = (full ? (whole ? 'Clear these ' : 'Clear ') : (whole ? 'Select all ' : 'Select ')) + sc.length + (whole ? '' : (sc.length === 1 ? ' match' : ' matches'));
    }
  });
  if (S.view==='ready'){
    var shown = {};
    $$('#list .row[data-n]').forEach(function(r){ shown[r.dataset.n] = 1; });
    var hidden = Array.from(S.sel).filter(function(n){ return !shown[n]; }).length;
    $('#count').innerHTML = '<strong>'+S.sel.size+' of '+MODELS.length+'</strong> selected'+(hidden ? ', '+hidden+' hidden by search or filter' : '');
    $('#clear').disabled = S.sel.size===0;
  }
}
function syncUrl(){
  var ids = Array.from(S.sel).sort(function(a,b){return a-b;}).join(',');
  try { history.replaceState(null, '', location.pathname+'?m='+ids+location.hash); } catch (e) {}
}
function fromUrl(){
  var m = new URLSearchParams(location.search).get('m');
  return m === null ? null : new Set(m.split(',').map(Number).filter(function(n){return n >= 1 && n <= MODELS.length && n % 1 === 0;}));
}
function selectionChanged(){ S.done = null; paintStates(); renderBoard(); renderTotals(); syncUrl(); }
function renderAll(){ renderList(); renderBoard(); renderTotals(); }

function renderHero(){
  if (!MODELS.length) return;
  var max = Math.max.apply(null, MODELS.map(function(m){return m.gb;})), L = layout(MODELS), h = '';
  $('#hero-bars').innerHTML = MODELS.map(function(m){return '<i style="width:'+r2(m.gb/max*100)+'%;background:'+m.tone+'"></i>';}).join('');
  for (var k=0;k<100;k++) h += cellHtml(k, L, false);
  $('#hero-mini').innerHTML = h;
}

/* Retry adds models.js again as a script tag (no fetch). */
function retry(){
  S.view = 'loading'; renderAll();
  var s = document.createElement('script'), t0 = Date.now();
  var finish = function(){
    setTimeout(function(){
      S.view = setData(window.HERMES_MODELS) ? 'ready' : 'error';
      if (S.view==='ready' && !S.sel.size) S.sel = fromUrl() || new Set(TYPICAL);
      renderHero(); renderAll();
    }, Math.max(0, 600-(Date.now()-t0)));
  };
  s.src = 'models.js?r='+t0; s.onload = s.onerror = finish;
  document.head.appendChild(s);
}

/* events */
$('#list').addEventListener('change', function(e){
  var cb = e.target.closest('.cb'); if (!cb) return;
  var n = +cb.dataset.n; if (cb.checked) S.sel.add(n); else S.sel.delete(n);
  selectionChanged();
});
$('#list').addEventListener('click', function(e){
  var b = e.target.closest('[data-act]'); if (!b) return;
  var act = b.dataset.act;
  if (act==='toggle'){ S.open = !S.open; renderList(); }
  else if (act==='all'){
    var all = scopeOf(b.dataset.g), full = all.every(function(m){return S.sel.has(m.n);});
    all.forEach(function(m){ if (full) S.sel.delete(m.n); else S.sel.add(m.n); });
    selectionChanged();
  }
  else if (act==='clearq'){ S.q = ''; $('#q').value = ''; renderList(); $('#q').focus(); }
  else if (act==='retry') retry();
});
$('#list').addEventListener('mouseover', function(e){
  var r = e.target.closest('.row[data-n]'); highlight(r && S.sel.has(+r.dataset.n) ? +r.dataset.n : null);
});
$('#list').addEventListener('mouseleave', function(){ highlight(null); });
['pointerover','click'].forEach(function(ev){
  $('#board').addEventListener(ev, function(e){ var c = e.target.closest('.cell'); if (c && S.view==='ready') readCell(c); });
});
$('#q').addEventListener('input', function(e){ S.q = e.target.value; renderList(); });
$('#sort').addEventListener('change', function(e){ S.sort = e.target.value; renderList(); });
$('#seg').addEventListener('click', function(e){
  var b = e.target.closest('button[data-g]'); if (!b) return;
  S.group = b.dataset.g; if (S.group==='uncensored') S.open = true; renderList();
});
$('#clear').addEventListener('click', function(){ S.sel.clear(); selectionChanged(); });
$('#dl').addEventListener('click', function(){
  var list = picked(); if (!list.length || S.view!=='ready') return;
  var url = URL.createObjectURL(new Blob([queueJson(list)], {type:'application/json'})), a = document.createElement('a');
  a.href = url; a.download = 'queue.json'; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(function(){ URL.revokeObjectURL(url); }, 2000);
  S.done = {n:list.length, gb:sumGb(list)}; renderTotals();
});
document.addEventListener('click', function(e){
  var a = e.target.closest('a[href^="#step-"]');
  if (a){ var d = document.getElementById(a.getAttribute('href').slice(1)); if (d) d.open = true; }
  var c = e.target.closest('.copy');
  if (!c) return;
  var text = c.parentNode.querySelector('code').textContent, label = c.querySelector('span');
  var say = function(t){ label.textContent = t; setTimeout(function(){ label.textContent = 'Copy'; }, 2000); };
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(function(){ say('Copied'); }, function(){ say('Copy by hand'); });
  else say('Copy by hand');
});

/* start: data, fixture state, address */
(function init(){
  var p = new URLSearchParams(location.search), st = p.get('state'), ok = setData(window.HERMES_MODELS);
  var all = MODELS.map(function(m){return m.n;});
  S.sel = fromUrl() || new Set(TYPICAL);
  if (st==='empty') S.sel = new Set();
  else if (st==='sparse'){
    var one = MODELS.filter(function(m){return m.repo==='OpenUncensored/Inkling-2-Mini-Uncensored';})[0];
    S.sel = new Set(one ? [one.n] : all.slice(-1));
  }
  else if (st==='dense') S.sel = new Set(all);
  else if (st==='long'){ S.q = 'Uncensored-HauhauCS'; S.open = true; }
  else if (st==='typical' || st==='success') S.sel = new Set(TYPICAL);
  if (st==='success') S.done = {n:S.sel.size, gb:sumGb(picked())};
  if (st==='loading') S.view = 'loading';
  if (st==='error' || (!ok && st!=='loading')) S.view = 'error';
  if (inGroup('uncensored').some(function(m){return S.sel.has(m.n);})) S.open = true;
  $('#q').value = S.q;
  renderHero(); renderAll();
})();
})();
