const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const code=fs.readFileSync('docs/index.html','utf8').split('<script>')[1].split('</script>')[0];
const games=Object.values(JSON.parse(fs.readFileSync('artifacts/validation/rs1.json','utf8')).games);
const box={},buttons=['5','10','20'].map(clips=>({dataset:{clips},setAttribute(k,v){this[k]=v}}));
vm.runInNewContext(code,{document:{querySelectorAll:()=>buttons,getElementById:()=>box}});
for(const b of buttons){
 b.onclick();
 const total=Number(b.dataset.clips)*games.length;
 for(const model of ['expanded','count']){
  const hits=games.reduce((n,g)=>n+g.prediction[model].hits[b.dataset.clips],0);
  assert(box.innerHTML.includes('>'+hits+' of '+total+'<'));
 }
 assert.deepEqual(buttons.filter(x=>x['aria-pressed']==='true'),[b]);
}
console.log('Overview clip control matched saved forecasts');
