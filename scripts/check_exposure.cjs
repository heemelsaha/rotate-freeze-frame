const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const script=fs.readFileSync('docs/help.html','utf8').split('<script>')[1].split('</script>')[0];
const canvas=new Proxy({}, {get:()=>()=>{}});
const el={}, elements=['filter','pick','run','time','csv','stamp','stats','clock','detail','rules','reset','plot','court','call','values'];
for(const id of elements) el[id]={value:'',replaceChildren(...items){this.items=items},getContext(){return canvas}};
el.filter.value='all';
let tick,download;
vm.runInNewContext(script,{document:{getElementById:id=>el[id],createElement:()=>({click(){}})},
 Option:function(label){this.label=label},setInterval:fn=>{tick=fn;return 1},clearInterval(){},setTimeout(){},Blob,
 URL:{createObjectURL:b=>{download=b;return 'blob:local'}}});
assert.equal(el.pick.items.length,4);
for(let i=0;i<4;i++){
 el.pick.value=i; el.pick.onchange();
 for(let t=0;t<=50;t++){el.time.value=t;el.time.oninput();assert.equal(el.clock.textContent,(t/25).toFixed(2)+' s')}
}
el.filter.value='open';el.filter.onchange();assert.deepEqual(el.pick.items.map(x=>x.label),['No-fill']);
el.run.onclick();for(let i=0;i<50;i++)tick();assert.equal(el.run.textContent,'Play');
el.reset.onclick();assert.equal(el.clock.textContent,'1.00 s');
el.csv.onclick();download.text().then(text=>{assert.equal(text.split('\n').length,2);assert.match(text,/No-fill,flagged/);console.log('HC1 offline controls OK')});
