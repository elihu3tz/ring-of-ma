import {writeFileSync} from "node:fs";
import {directions,key,uri,side,wrap,build,links,mask,tick,svg} from "./hive.mjs";
const core = [
  "const directions="+JSON.stringify(directions)+";",
  "const key="+key.toString()+";",
  "const side="+side+";",
  "const wrap="+wrap.toString()+";",
  "const uri="+uri.toString()+";",
  ...[build,links,mask,tick,svg].map(fn=>fn.toString())
].join("\n");
const ui = `
let cells=build(2), counter=0;
const byId=id=>document.getElementById(id);
const selected=byId("cell");
for(const id of cells.keys()){
  const opt=document.createElement("option");opt.value=id;opt.textContent=id;selected.append(opt);
}
selected.value="0,0";
function render(){
  byId("graph").innerHTML=svg(cells);
  const c=cells.get(selected.value),m=mask(links(cells,c.q,c.r));
  byId("stats").textContent="Tick "+counter+" · Selected "+selected.value+" = "+c.state+
    " · Known "+m.known.toString(2).padStart(6,"0")+
    " · Active "+m.active.toString(2).padStart(6,"0");
  byId("ports").replaceChildren(...links(cells,c.q,c.r).map((l,i)=>{
    const row=document.createElement("tr");
    for(const v of [i,l.to.split(":").slice(-2).join(","),l.mask.toString(),l.state,l.wrapped?"wrapped":"local"]){
      const td=document.createElement("td");td.textContent=v;row.append(td);
    }return row;
  }));
}
selected.addEventListener("change",render);
for(const state of ["I","O","U"]) byId("set-"+state).addEventListener("click",()=>{
  cells=tick(cells,new Map([[selected.value,state]]));counter++;render();
});
byId("clock").addEventListener("click",()=>{cells=tick(cells);counter++;render();});
byId("clear").addEventListener("click",()=>{cells=build(2);counter=0;render();});
const delta=byId("delta"),missing=byId("missing");
function eps(){
 const d=Number(delta.value);
 byId("eps").textContent=missing.checked?"U — unobserved":(d/1000).toFixed(3)+" — "+(Math.abs(d)<=50?"HOLD":"TRANSITION");
}
delta.addEventListener("input",eps);missing.addEventListener("change",eps);
render();eps();
`;
const page=`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GitBee · Honeycomb laboratory</title>
<style>
:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;background:#182225;color:#f7e7b0;font:16px system-ui,sans-serif}
main{max-width:1000px;margin:auto;padding:24px}h1{margin:0 0 8px;font-size:32px}p{color:#c0ccca}
.grid{display:grid;grid-template-columns:1.1fr 1fr;gap:24px;align-items:start}
section{background:#223136;padding:16px;border:1px solid #526565;border-radius:10px}
#graph svg{width:100%;height:auto}button,select{padding:9px 12px;background:#263b40;color:#f7e7b0;border:1px solid #9a8040;border-radius:6px;margin:4px}
button:hover{background:#415558}button:focus-visible,select:focus-visible{outline:2px solid #e8b245}
table{width:100%;border-collapse:collapse;margin-top:9px}td,th{text-align:left;border-bottom:1px solid #526565;padding:6px}input[type=range]{width:100%}
@media(max-width:760px){.grid{grid-template-columns:1fr}}
</style><main><h1>🐝 GitBee · Honeycomb laboratory</h1><p>64-cell toroidal synthetic experiment · I = active · O = inactive · U = unknown. No live runtime or device connection.</p>
<div class="grid"><section><div id="graph"></div><div id="stats" role="status"></div></section>
<section><h2>Cell terminal</h2><label>Cell <select id="cell"></select></label><div><button id="set-I">Input I</button><button id="set-O">Input O</button><button id="set-U">Input U</button><button id="clock">Clock +1</button><button id="clear">Reset</button></div>
<table><thead><tr><th>Port</th><th>Target</th><th>Mask</th><th>State</th><th>Scope</th></tr></thead><tbody id="ports"></tbody></table>
<h2>EPS test</h2><label>Residual (milli-units)<input id="delta" type="range" min="-100" max="100" step="1" value="50"></label>
<label><input id="missing" type="checkbox"> Missing observation</label><p id="eps" role="status"></p></section></div>
<p>Deadband ±0.05 inclusive. Synthetic propagation is an experiment, not the FET control contract.</p></main>
<script>${core}\n${ui}</script></html>`;
writeFileSync(new URL("./honeycomb-lab.html",import.meta.url),page);
