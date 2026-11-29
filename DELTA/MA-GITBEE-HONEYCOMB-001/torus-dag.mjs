// 64 toroidal cells are the topology. Their time-expanded computation is a DAG.
import {build,links,uri} from "./hive.mjs";
import {writeFileSync} from "node:fs";
export function dag(ticks=1){
  if(!Number.isInteger(ticks)||ticks<1||ticks>100)throw new RangeError("ticks");
  const cells=build(), vertices=[], edges=[];
  const sample=(cell,t)=>({id:cell+"@"+t,cell,t});
  for(let t=0;t<=ticks;t++)
    for(const c of cells.values())vertices.push(sample(uri(c.q,c.r),t));
  for(let t=0;t<ticks;t++)
    for(const c of cells.values()){
      const to=sample(uri(c.q,c.r),t+1);
      edges.push({from:sample(to.cell,t),to,type:"hold"});
      for(const l of links(cells,c.q,c.r))
        edges.push({from:sample(l.to,t),to,type:"neighbor",link:l.id,mask:l.mask});
    }
  return {vertices,edges};
}
export function checkDAG(graph){
  const ids=new Set(graph.vertices.map(v=>v.id));
  return graph.edges.every(e=>ids.has(e.from.id)&&ids.has(e.to.id)&&e.to.t===e.from.t+1);
}
export function mermaid(){
  return "flowchart LR\n    A[64 cells at t] --> B[64 cells at t+1]\n    B --> C[64 cells at t+2]\n    D[Periodic torus links] -.-> A\n    D -.-> B\n";
}
const g=dag(2);
if(!checkDAG(g))throw Error("DAG invariant failed");
writeFileSync(new URL("./torus-dag.mmd",import.meta.url),mermaid());
console.log(`DAG: ${g.vertices.length} time-stamped vertices, ${g.edges.length} forward edges; 64 distinct torus cells`);
