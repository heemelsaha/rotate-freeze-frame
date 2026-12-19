const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('docs/outlet.html','utf8');
const d=JSON.parse(fs.readFileSync('artifacts/validation/lo1.json','utf8'));
const e={slice:{value:'horizons'}};
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],{document:{getElementById:id=>e[id]??={style:{}}}});
assert.equal(e.total.textContent,'101 / 152');
assert.match(e.return.textContent,/23 of 92/);
assert.match(e.miss.textContent,/4 of 44/);
let views=0;
for(const s of ['horizons','backups','coverage','games']){
 e.slice.value=s;e.slice.onchange();
 for(const [,k] of e.choice.innerHTML.matchAll(/value="([^"]+)"/g)){
  const r=d[s][k];
  e.choice.value=k;e.choice.onchange();
  assert.equal(e.total.textContent,r.lost+' / '+(r.lost+r.covered));
  assert.ok(e.cross.innerHTML.includes('<td>'+r.lost_full.empty+'</td>'));
  assert(Math.abs(parseFloat(e.left.style.width)+parseFloat(e.right.style.width)-100)<1e-7);
  views++;
 }
}
assert.equal(views,15);
assert.deepEqual(JSON.parse(html.split('const data=')[1].split(';')[0]),d);
assert.match(e.models.innerHTML,/0.9626/);
assert.match(e.points.innerHTML,/0.72/);
console.log('LO1 verified all 15 views, model scores and outcomes');
const rank=JSON.parse(fs.readFileSync('artifacts/validation/outlet-budget.json','utf8')).totals;
assert.deepEqual(JSON.parse(html.split('const ranking=')[1].split(';')[0]),rank);
for(const [b,r] of Object.entries(rank)){
 e.budget.value=b;e.budget.onchange();
 for(const [k,v] of Object.entries(r)){
  if(k==='random_expectation')assert(e.random.textContent.includes(v.toFixed(1)));
  else assert(e.yieldRows.innerHTML.includes('>'+v+' / '+7*Number(b)+'</b>'));
 }
}
console.log('Verified three film budgets across five rankings');
