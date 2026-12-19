const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('docs/selective.html','utf8');
const d=JSON.parse(fs.readFileSync('artifacts/validation/or2.json','utf8'));
const e=Object.fromEntries(Array.from(html.matchAll(/ id="([^"]+)"/g),m=>[m[1],{}]));
e.sample.value='all';e.path.value='continuous';e.noise.value='drift';
const ctx={document:{getElementById:id=>e[id]}};
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],ctx);
assert.deepEqual(JSON.parse(vm.runInNewContext('JSON.stringify(d)',ctx)),d);
const pct=x=>(100*x).toFixed(1)+'%';
for(const sample of ['all','resolved']){
 e.sample.value=sample;e.sample.onchange();
 const a=sample==='all'?d.next_event:d.next_event.resolved;
 assert.ok(e.gain.innerHTML.includes(pct(1-a.metrics.history.error/a.metrics.geometry.error)));
 for(const v of Object.values(a.metrics))assert.ok(e.models.innerHTML.includes(v.error.toFixed(5)));
 for(const [g,v] of Object.entries(a.folds.history))assert.ok(e.folds.innerHTML.includes('<td>'+g+'</td><td>'+v.events+' / '+v.n+'</td>'));
}
for(const [path,s] of Object.entries(d.stress)){
 e.path.value=path;e.path.onchange();
 for(const family of ['offset','drift']){
  e.noise.value=family;e.noise.onchange();
  for(const [game,v] of Object.entries(s.games)){
   assert.ok(e.retention.innerHTML.includes('<td>'+game+'</td><td>'+v.retained.n+' / '+v.original.n+'</td>'));
  }
  assert.ok(e.soft.textContent.includes(s.soft[family].soft.toFixed(5)));
  assert.ok(e.rates.innerHTML.includes(pct(s.retained[family].flips)));
  assert.ok(e.size.innerHTML.includes(s.retained.n+' / '+s.original.n));
 }
}
const original=JSON.parse(fs.readFileSync('artifacts/validation/or1.json','utf8'));
for(const [k,v] of Object.entries(d.models)){
 assert.ok(e.outcomes.innerHTML.includes(v.history.toFixed(5)));
 assert.ok(e.outcomes.innerHTML.includes(original.models[k].metrics.history.toFixed(5)));
}
console.log('OR2 checked all populations, outcomes, folds and noise controls');
