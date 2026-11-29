import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";
import assert from "node:assert/strict";
const html=readFileSync(new URL("./honeycomb-lab.html",import.meta.url),"utf8");
const script=html.split("<script>")[1].split("</script>")[0];
class Element {
  constructor(){this.children=[];this.events={};this.value="";this.checked=false;}
  append(item){this.children.push(item);}
  replaceChildren(...items){this.children=items;}
  addEventListener(event,fn){this.events[event]=fn;}
}
const elements=new Map();
const document={
  getElementById(id){if(!elements.has(id))elements.set(id,new Element());return elements.get(id);},
  createElement(){return new Element();}
};
document.getElementById("delta").value="50";
runInNewContext(script,{document});
const el=id=>elements.get(id);
assert.equal((el("graph").innerHTML.match(/<polygon/g)||[]).length,64);
el("set-I").events.click();el("clock").events.click();
assert.match(el("stats").textContent,/Active 111111/);
el("missing").checked=true;el("missing").events.change();
assert.match(el("eps").textContent,/U — unobserved/);
el("missing").checked=false;el("delta").value="51";el("delta").events.input();
assert.match(el("eps").textContent,/TRANSITION/);
el("clear").events.click();
assert.match(el("stats").textContent,/Tick 0/);
console.log("PASS: dashboard script behavior (mock DOM, not a visual browser test)");
