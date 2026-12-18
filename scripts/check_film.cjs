// Exercise the shipped offline controller without a network or browser dependencies.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const file = fs.readFileSync("docs/film.html","utf8");
const elements = new Map();
class Element {
  constructor(tag) {
    this.tag = tag;
    this.value = "";
    this.children = [];
    this.checked = false;
    this.attributes = {};
  }
  set innerHTML(value) {
    this.markup = value;
    this.replaceChildren();
    for (const match of value.matchAll(/id="(\w+)"/g)) {
      elements.set(match[1], new Element("child"));
    }
  }
  append(child) { this.children.push(child); }
  add(child) { this.append(child); }
  replaceChildren() { this.children = []; }
  setAttribute(k, v) { this.attributes[k] = v; }
  click() { if (!this.disabled && this.onclick) this.onclick(); }
  focus() { this.focused = true; }
  style = {};
}
const get = id => elements.get(id);
const root = new Element("main");
root.innerHTML = file.split("<script>")[0];
const document = {createElement: tag => new Element(tag), getElementById:get};
let tick, csv;
const context = {
  document, Option: class {}, Blob,
  URL: {createObjectURL(blob) { csv = blob; return "blob:example"; }, revokeObjectURL(){}},
  setTimeout: fn => fn(),
  setInterval(fn) { tick = fn; return 1; },
  clearInterval() { tick = undefined; }
};
vm.runInNewContext(file.split("<script>")[1].split("</script>")[0],context,{timeout:3000});
assert.equal(get("analysis").hidden,true);
assert.equal(get("reveal").disabled,true);
get("read0").children[0].click();
get("read1").children[1].click();
assert.equal(get("reveal").disabled,false);
get("reveal").click();
assert.equal(get("verdict").textContent,"Reversal · Help → Relocation");
assert.equal(get("pairs").children.length,3);
assert.equal(get("trace").children.length,26);
assert.equal(get("list").children.length,4);


const cells=()=>get("offsets").children.filter(x=>x.tag==="button");
assert.equal(cells().length,49);
assert.equal(cells().filter(x=>x.disabled).length,21);
assert.match(get("offsetCount").textContent,/0 of 28 available/);
assert.equal(cells()[24].attributes["aria-pressed"],true);
cells()[0].click();
assert.equal(get("time0").textContent,"0.88 s");
assert.equal(get("time1").textContent,"1.88 s");
assert.equal(cells()[0].focused,true);
assert.equal(cells()[0].attributes["aria-pressed"],true);
get("reset").click();
get("blind").click();
get("run").click();
assert.equal(get("read0").children[0].disabled,true);
tick();get("run").click();
assert.equal(get("read0").children[0].disabled,false);
get("reset").click();
get("read0").children[0].click();
get("read1").children[1].click();
get("reveal").click();
assert.match(get("read1").children[0].textContent,/You chose Relocation/);
get("margin").value="3";
get("margin").onchange();
assert.match(get("verdict").textContent,/^Unclear/);
get("reset").click();
get("list").children[1].click();
assert.equal(get("verdict").textContent,"Reversal · Relocation → Help");
get("focus").value="c–C";
get("focus").onchange();
assert.match(get("court0").markup,/opacity="0.36"/);
get("trail").checked=true;
get("trail").onchange();
assert.match(get("court0").markup,/stroke-width=".31"/);
get("run").click();
for(let i=0;i<30 && tick;i++) tick();
assert.equal(tick,undefined);
assert.equal(get("time1").textContent,"2.00 s");
get("filter").value="Stable";
get("filter").onchange();
assert.equal(get("list").children.length,1);
get("download").click();
csv.text().then(text => {
  assert.equal(text.split("\n").length,2);
  assert.match(text,/Play-03,25,50,1,Help,Help,Stable/);
  console.log("Offline film controller passed");
});
get("filter").value="";
get("filter").onchange();
get("list").children[3].click();
assert.match(get("verdict").textContent,/^Unclear/);
assert.match(get("offsetCount").textContent,/^4 of 28 available/);
cells()[3].click();
assert.match(get("verdict").textContent,/^Stable/);

// Compare every interactive cell with the Python audit embedded in the export.
get("reset").click();
const audit = JSON.parse(file.split("const report=")[1].split(";")[0]);
for (const [index,screen] of audit.screens.entries()) {
  get("play").onchange({target:{value:index}});
  const buttons = cells();
  for (const [key,pair] of Object.entries(screen.stress.jitter)) {
    const [a,b]=key.split(",").map(Number);
    const pos=(a-audit.pauses[0]+3)*7+b-audit.pauses[1]+3;
    assert.equal(buttons[pos].disabled,pair===null);
    if(pair===null) continue;
    const [left,right]=pair.split(" / ");
    const expected=pair.includes("Unclear")?"Unclear":left===right?"Stable":"Reversal";
    assert.equal(buttons[pos].attributes["data-state"],expected);
    cells()[pos].click();
    assert.equal(get("verdict").textContent,expected+" · "+left+" → "+right);
  }
}
