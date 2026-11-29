import {dag,checkDAG} from "./torus-dag.mjs";
import assert from "node:assert/strict";
const g=dag(2);
assert.equal(g.vertices.length,192);
assert.equal(new Set(g.vertices.map(x=>x.cell)).size,64);
assert.equal(g.edges.length,896);
assert(checkDAG(g));
assert(g.edges.some(e=>e.type==="neighbor"&&e.from.cell.endsWith(":7:0")&&e.to.cell.endsWith(":0:0")));
console.log("PASS: periodic adjacency, 64 cells, and strictly forward DAG");
