import {matching,metrics,ranked,unpack} from './model.mjs';

const $=id=>document.getElementById(id);
const format=n=>n.toLocaleString('en-CA');
const keys=['measure','year','species','area','query','order'];
let items=[],rows=[],shown=0,version=0,maximum=0;
const cache=new Map();
function node(tag,text) {
  const el=document.createElement(tag);
  if (text!==undefined) el.textContent=text;
  return el;
}
async function read(name) {
  const response=await fetch('../data/'+name+'.json');
  if (!response.ok) throw Error(name);
  return response.json();
}
function showMore() {
  const list=$('leaders').querySelector('ol');
  for (const row of rows.slice(shown,shown+25)) {
    const li=node('li');
    const a=node('a');
    a.href='../#'+new URLSearchParams({series:row.id,measure:$('measure').value,period:'all',year:row.year});
    a.append(node('strong','#'+format(row.rank)+' · '+row.name),node('b',format(row.value)+' fish · '+row.year));
    const bar=node('span');
    bar.style.width=(maximum ? row.value/maximum*100 : 0)+'%';
    a.append(bar,node('small',[row.area?'DFO '+row.area:'Subdistrict unreported',row.id,
      format(row.count)+(row.count===1?' year':' years')+' with estimates across the record'].join(' · ')));
    li.append(a);
    list.append(li);
    shown++;
  }
  $('more').hidden=shown>=rows.length;
}
async function render() {
  const current=++version;
  const metric=metrics.find(m=>m.key===$('measure').value);
  $('basis').textContent=metric.note;
  $('more').hidden=true;
  $('leaders').replaceChildren();
  $('summary').textContent='Loading estimates…';
  try {
    if (!cache.has(metric.key)) cache.set(metric.key,read('rank-'+metric.key));
    const observations=await cache.get(metric.key);
    if (current!==version) return;
    const filtered=matching(items,$('query').value,$('species').value,$('area').value);
    rows=ranked(filtered,observations,$('year').value,$('order').value);
    maximum=rows.reduce((max,row)=>Math.max(max,row.value),0);
    $('summary').textContent=format(rows.length)+' of '+format(filtered.length)+' matching population and waterbody records have an estimate. '+
      (rows.length?'Bars show fish relative to the largest result. Select a row for the survey method and full history.':'Try another year, measure or population.');
    $('leaders').append(node('h2',metric.name+' · '+$('year').selectedOptions[0].text),node('ol'));
    shown=0;
    showMore();
  } catch {
    cache.delete(metric.key);
    if (current===version) $('summary').textContent='Could not load these estimates. Reload to retry.';
  }
}
function restore() {
  const params=new URLSearchParams(location.hash.slice(1));
  for (const key of keys) {
    const field=$(key);
    field.value=params.get(key)||'';
    if (field.tagName==='SELECT' && field.selectedIndex<0) field.selectedIndex=0;
  }
  render();
}
function update() {
  const params=new URLSearchParams();
  for (const key of keys) if ($(key).value) params.set(key,$(key).value);
  history.replaceState(null,'','#'+params);
  render();
}
try {
  const [index,source]=await Promise.all([read('index'),read('source')]);
  items=index.map(unpack);
  for (const m of metrics) $('measure').add(new Option(m.name,m.key));
  $('year').add(new Option('Peak across all years','peak'));
  $('year').add(new Option('Latest available per population','latest'));
  for (let y=source.years[1];y>=source.years[0];y--) $('year').add(new Option(String(y),String(y)));
  for (const key of ['species','area']) {
    const values=new Set(items.map(i=>i[key]).filter(Boolean));
    for (const value of [...values].sort((a,b)=>a.localeCompare(b,'en',{numeric:true}))) $(key).add(new Option(value,value));
  }
  $('rank-controls').hidden=false;
  $('rank-controls').addEventListener('input',update);
  $('more').onclick=showMore;
  window.addEventListener('hashchange',restore);
  restore();
} catch {
  $('summary').textContent='Interactive filters are unavailable. Reload to retry, or explore the published adult peaks below.';
}
