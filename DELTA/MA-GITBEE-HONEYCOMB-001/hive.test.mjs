import assert from "node:assert/strict";
import {test} from "node:test";
import {build,links,tick,mask} from "./hive.mjs";
test("8 by 8 torus has 64 cells and 192 undirected edges",()=>{
  const c=build();assert.equal(c.size,64);
  const edges=[...c.values()].flatMap(x=>links(c,x.q,x.r));
  assert.equal(edges.length,384);
  for(const l of edges) assert(edges.some(r=>r.from===l.to&&r.to===l.from));
  for(const x of c.values()) assert.equal(new Set(links(c,x.q,x.r).map(l=>l.to)).size,6);
  assert(links(c,0,0).some(l=>l.wrapped&&l.to.endsWith(":7:0")));
});
test("synchronous synthetic propagation",()=>{
  const c=build(),one=tick(c,new Map([["0,0","I"]])),two=tick(one);
  const count=m=>[...m.values()].filter(x=>x.state==="I").length;
  assert.deepEqual([count(c),count(one),count(two)],[0,1,7]);
  let filled=two;for(let i=0;i<20;i++)filled=tick(filled);
  assert.equal(count(filled),64);
  assert.equal(mask(links(two,0,0)).active,63n);
  assert.equal(mask(links(c,0,0)).known,0n);
});
