import assert from "node:assert/strict";
import {test} from "node:test";
import {build,links,tick,mask} from "./hive.mjs";
test("radius two has 19 cells, 42 undirected adjacencies",()=>{
  const c=build(2);assert.equal(c.size,19);
  const edges=[...c.values()].flatMap(x=>links(c,x.q,x.r)).filter(l=>!l.boundary);
  assert.equal(edges.length,84);
  for(const l of edges) assert(edges.some(r=>r.from===l.to&&r.to===l.from));
});
test("synchronous synthetic propagation",()=>{
  const c=build(2),one=tick(c,new Map([["0,0","I"]])),two=tick(one),three=tick(two);
  const count=m=>[...m.values()].filter(x=>x.state==="I").length;
  assert.deepEqual([count(c),count(one),count(two),count(three)],[0,1,7,19]);
  assert.equal(mask(links(two,0,0)).active,63n);
  assert.equal(mask(links(c,0,0)).known,0n);
});
