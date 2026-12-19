const fs=require('node:fs'), vm=require('node:vm'),assert=require('node:assert/strict');
const script=fs.readFileSync('docs/sensitivity.html','utf8').split('<script>')[1].split('</script>')[0];
const ids={};
function elem(){return {children:[],style:{},add(o){this.children.push(o);this.value??=o.value},append(o){this.children.push(o)},replaceChildren(){this.children=[]},setAttribute(k,v){this[k]=v},click(){this.onclick()}}}
const document={getElementById:k=>ids[k]??=elem(),createElement:elem};
document.getElementById('factor').value='confirm';
vm.runInNewContext(script,{document,Option:function(text,value){this.value=value}});
let count=0;
for (const f of ['confirm','space','horizon','speed','lag','release']) {
 ids.factor.value=f;ids.factor.onchange();
 for(const b of ids.bars.children){
  b.click();count++;
  assert(!ids.stats.innerHTML.includes('NaN'));
  assert.equal(ids.bars.children.filter(el=>el['aria-pressed']==='true').length,1);
 }
}
assert.equal(count,32);ids.reset.click();assert(ids.stats.innerHTML.includes('25 / 478'));
assert.equal(ids.pair.children.length,7);
for(const opt of ids.pair.children){ids.pair.value=opt.value;ids.pair.onchange();
 assert(!ids.interval.textContent.includes('NaN'));assert(parseFloat(ids.range.style.width)>0)}
console.log("All 27 settings and 7 uncertainty comparisons passed");
