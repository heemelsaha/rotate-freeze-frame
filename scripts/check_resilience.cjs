const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('docs/resilience.html','utf8');
const d=JSON.parse(fs.readFileSync('artifacts/validation/or1.json','utf8'));
const e=Object.fromEntries(Array.from(html.matchAll(/ id="([^"]+)"/g),m=>[m[1],{}]));
e.h.value='15';e.r.value='15';e.target.value='points';
const ctx={document:{getElementById:id=>e[id]}};
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],ctx);
assert.deepEqual(JSON.parse(vm.runInNewContext('JSON.stringify(data)',ctx)),d);
assert.equal(e.strip.innerHTML.match(/>0</g).length,3);
assert.ok(e.access.innerHTML.includes('82.2%'));
for(const [h,a] of Object.entries(d.horizons)){
 e.h.value=h;e.h.onchange();
 assert.ok(e.access.innerHTML.includes('>'+a.restored+'<'));
 assert.ok(e.bounds.textContent.startsWith(a.incomplete+' plays'));
}
for(const [r,b] of Object.entries(d.returns)){
 e.r.value=r;e.r.onchange();
 assert.ok(e.back.innerHTML.includes('>'+(b.same+b.different+b.both)+' / 101'));
}
for(const [target,m] of Object.entries(d.models)){
 e.target.value=target;e.target.onchange();
 assert.ok(e.scores.innerHTML.includes(m.metrics.history.toFixed(5)));
 assert.ok(e.result.textContent.startsWith(m.n+' plays'));
}
console.log('OR1 dashboard, aggregate parity and controls passed');
const methods=fs.readFileSync('docs/validation/OR1.md','utf8');
for(const [key,name] of [['show','shows'],['soft','soft coverage'],['switch','switches']]){
 const row=d.coverage[key];
 assert.ok(methods.includes(row.continuous+'/'+row.complete+' for '+name));
}
for(const [game,v] of Object.entries(d.games)){
 const fold=d.models.points.folds[game];
 assert.equal(fold.n,v.complete);
 assert.ok(e.bygame.innerHTML.includes('<td>'+game+'</td><td>'+v.continuous+' / '+v.complete+' '));
 assert.ok(e.bygame.innerHTML.includes((fold.history-fold.now).toFixed(4)));
}
for(const [h,v] of Object.entries(d.horizons)){
 const row=[(h/25).toFixed(2)+' s',v.complete,v.continuous,v.restored,v.empty,v.incomplete,
 (100*v.continuous/v.n).toFixed(1)+'–'+(100*(v.continuous+v.unresolved)/v.n).toFixed(1)+'%'];
 assert.ok(methods.includes(row.join(' | ')));
}
console.log('Game counts and methods cross-check passed');
