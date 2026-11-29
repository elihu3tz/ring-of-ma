import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";
import assert from "node:assert/strict";
const source=readFileSync(new URL("core-sequence.txt",import.meta.url),"utf8").trim().split("\n");
const script=readFileSync(new URL("core-arc.html",import.meta.url),"utf8").split("<script>")[1].split("</script>")[0];
class El {
  constructor(){this.value="0";this.attrs={};this.children=[];this.handlers={};}
  setAttribute(k,v){this.attrs[k]=v;}
  append(e){this.children.push(e);}
  addEventListener(k,v){this.handlers[k]=v;}
}
const els=new Map();
const get=id=>{if(!els.has(id))els.set(id,new El());return els.get(id);};
runInNewContext(script,{document:{getElementById:get,createElementNS:()=>new El()}});
assert.equal(get("samples").children.length,16);
for(let k=0;k<=15;k++){
  get("step").value=String(k);
  get("step").handlers.input();
  assert.equal(get("row").textContent,source[k]);
  assert.match(get("state").textContent,new RegExp("Step "+k+"/15"));
}
assert.equal(get("marker").attrs.cx,100);
get("reset").onclick();
assert.equal(get("marker").attrs.cx,640);
console.log("PASS: all sixteen arc UI states (mock DOM)");
