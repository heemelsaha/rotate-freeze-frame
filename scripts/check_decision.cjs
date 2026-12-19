const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const src=fs.readFileSync('docs/decision.html','utf8').split('<script>')[1].split('</script>')[0];
function check(blind) {
 let tick,download=false;
 const e={},node=()=>({children:[],selectedIndex:0,value:'',replaceChildren(){this.children=[]},append(x){this.children.push(x)},add(){},click(){download=true},setAttribute(k,v){this[k]=v}});
 const document={getElementById:id=>e[id]??=node(),createElement:node};
 vm.runInNewContext(blind?src.replace('"mode":"demo"','"mode":"blind"'):src,
 {document,Option:function(){},setInterval:f=>{tick=f;return 1},clearInterval(){},Blob,URL,setTimeout:f=>f()});
 assert.equal(e.menu.hidden,blind);assert.equal(e.clock.max,12);assert(e.commit.disabled);assert(!e.answer.textContent);
 e.play.onclick();for(let i=0;i<12;i++)tick();assert.equal(e.clock.value,12);
 for(let i=0;i<4;i++){
   e.actions.children[i+1].onclick();
   if(blind){assert(e.commit.disabled);e.useful.value='Yes';e.useful.onchange();assert(e.commit.disabled);for(const k of 'SABC'){e['rate'+k].value='Unsure';e['rate'+k].onchange()}}
   assert(!e.commit.disabled);e.commit.onclick();
   assert(e.question.hidden);
   if(blind){assert(e.detail.hidden);assert.equal(e.clock.max,12)}
   else{assert.match(e.answer.innerHTML,/Fits/);assert.equal(e.clock.max,75);tick();assert.equal(e.clock.value,13);e.pause.onclick();assert.equal(e.clock.value,12)}
   if(i<3)e.next.onclick();
 }
 if(blind){assert(!e.save.disabled);e.save.onclick();assert(download)}
 e.pick.selectedIndex=0;e.pick.onchange();assert(e.question.hidden);
}
check(false);check(true);
console.log('Pass or hold controls, replay, locking and response export passed');
