const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const read=path=>fs.readFileSync(path,'utf8');
const html=read('docs/reliability.html');
const e=Object.fromEntries(Array.from(html.matchAll(/ id="([^"]+)"/g),m=>[m[1],{}]));
e.budget.value='1'; e.game.value='all';e.error.value='offset';
const d=JSON.parse(read('artifacts/validation/rs1.json'));
delete d.frozen;
const data=JSON.parse(html.split('const data=')[1].split(';')[0]);
assert.deepEqual(data.source,d);
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],{document:{getElementById:id=>e[id]}});
assert.equal(e.hits.textContent,'40 / 70');
assert.match(e.pointLoss.innerHTML,/1.4006/);
assert.match(e.outcomes.innerHTML,/38.73/);
const entries=Object.values(d.games);
let tested=0;
for(const k of [5,10,20])for(const g of ['all',...Object.keys(d.games)])for(const f of ['offset','drift']){
 e.game.value=g;e.error.value=f;e.budget.value=String([5,10,20].indexOf(k));e.game.onchange();
 const selected=g==='all'?entries:[d.games[g]];
 const total=(rows,fn)=>rows.reduce((a,row)=>a+fn(row),0);
 const hits=total(selected,r=>r.prediction.expanded.hits[k]);
 assert(e.metrics.innerHTML.includes('>'+hits+' / '+k*selected.length+'<'));
 assert(e.metrics.innerHTML.includes((total(selected,r=>r.prediction.expanded.log)/selected.length).toFixed(4)));
 assert(e.errors.innerHTML.includes((total(entries,r=>r.audit.loss[f].support)/entries.length).toFixed(4)));
 assert(e.queue.innerHTML.includes(total(entries,r=>r.audit.budgets[k][f].support).toFixed(2)));
 assert(!/NaN|undefined|Infinity/.test(JSON.stringify(e)));
 tested++;
}
console.log(tested+' RS1 view combinations matched');
const follow=JSON.parse(read('artifacts/validation/rs1-queue.json'));
for(const [i,k] of [5,10,20].entries())for(const f of ['offset','drift']){
 e.budget.value=String(i);e.error.value=f;e.budget.onchange();
 const hits=Object.values(follow).reduce((sum,r)=>sum+r[k][f],0);
 assert(e.queue.innerHTML.includes(hits.toFixed(2)));
}
console.log("Verified flag-preserving queue");
