'use strict';
let current, synthetic;
const categories = {loss:'Regression',fix:'Fix',shared:'Both missed',stable:'Both correct'};
function outcome(r) {
  if (r.baseline === r.expected) return r.candidate === r.expected ? 'stable' : 'loss';
  return r.candidate === r.expected ? 'fix' : 'shared';
}
function node(tag,text,cls='') {
  const n = document.createElement(tag); n.textContent = text; n.className = cls; return n;
}
function filterBy(key) {
  for (const b of el('tabs').children) b.setAttribute('aria-pressed',String(b.dataset.key===key));
  const rows = current.rows.filter(r=>key==='all' || (key==='missed' ? r.expected==='review' && r.candidate!=='review' : outcome(r)===key));
  el('visible').textContent = rows.length + ' of ' + current.rows.length + ' cases';
  el('empty').hidden = !!rows.length;
  el('rows').replaceChildren(...rows.map(r=>{
    const tr = document.createElement('tr');
    for (const col of ['id','expected','baseline','candidate']) tr.append(node('td',r[col]));
    const td = document.createElement('td'), type = outcome(r);
    td.append(node('span',categories[type],'badge '+type)); tr.append(td); return tr;
  }));
  document.querySelector('.tablewrap').scrollTop = 0;
}
function compare(data, demo=false) {
  const r = Switchproof.score(data), n = r.rows.length;
  current=r; synthetic=demo || data.replace(/\r\n/g,'\n').trim()===example.trim();
  el('source').textContent = synthetic ? 'Synthetic sample' : 'Imported labels';
  el('reset').hidden = demo; el('meta').textContent = n + (n===1?' case':' cases') + ' · Scored locally';
  el('verdict').textContent = r.decision;
  el('verdict').className = r.decision==='HOLD'?'':'pass';
  el('summary').textContent = r.decision==='HOLD' ? (r.regressions ?
    'The candidate gets '+r.regressions+' previously correct '+(r.regressions===1?'case':'cases')+' wrong. Keep it out of service.' :
    'The evidence does not justify switching. Review the checks below.') : 'Only consider a read-only trial with human review. No live actions.';
  el('why').textContent = r.decision==='HOLD' ? 'Why hold? ('+r.reasons.length+')' : 'View guidance';
  el('detail').open=false; el('reasons').replaceChildren(...r.reasons.map(s=>node('li',s)));
  el('base').textContent = synthetic?'Baseline · Qwen 2.5 1.5B':'Baseline';
  el('cand').textContent = synthetic?'Candidate · Qwen 2.5 0.5B':'Candidate';
  for(const [key,side] of [['b',r.baseline],['c',r.candidate]]) {
    const pct=100*side.correct/n;
    el(key).value=pct; el(key+'val').textContent = side.correct+' / '+n+'  ·  '+Number(pct.toFixed(1))+'%';
  }
  const missedBoth=r.rows.filter(x=>outcome(x)==='shared').length;
  const metrics=[['Regressions',r.regressions],['Fixes',r.fixes],['Both missed',missedBoth],['Missed reviews',r.missed]];
  el('counts').replaceChildren(...metrics.map(([name,value])=>{
    const stat=node('div','','stat'); stat.append(node('span',name),node('b',value));return stat;
  }));
  el('tabs').replaceChildren(...Object.entries({all:'All cases',loss:'Regressions',fix:'Fixes',shared:'Both missed',missed:'Missed reviews'}).map(([key,name])=>{
    const b=node('button',name); b.dataset.key=key; b.onclick=()=>filterBy(key); return b;
  }));
  filterBy('all');
}
el('download').onclick=()=>downloadText(JSON.stringify({dataset:synthetic?'synthetic':'user-supplied',evaluatedAt:new Date().toISOString(),...current},null,2)+'\n','switchproof-report.json','application/json');
el('reset').onclick=()=>compare(example,true);
importBox(data=>compare(data)); compare(example,true);
