import {writeFileSync} from "node:fs";
import {build,links,uri} from "./hive.mjs";
const cells=build();
const rows=["@prefix h: <urn:ma:honeycomb:> .",
"h:Torus a h:Topology ; h:cellCount 64 ; h:periodQ 8 ; h:periodR 8 ; h:geometry \"triangular axial adjacency on S1×S1\" ."];
for(const c of cells.values()){
  rows.push(`<${uri(c.q,c.r)}> a h:Cell ; h:topology h:Torus ; h:q ${c.q} ; h:r ${c.r} .`);
  for(const l of links(cells,c.q,c.r)) rows.push(`<${l.id}> a h:Link ; h:from <${l.from}> ; h:to <${l.to}> ; h:mask ${l.mask} ; h:wrapped ${l.wrapped} ; h:signal "U" .`);
}
writeFileSync(new URL("./torus.ttl",import.meta.url),rows.join("\n")+"\n");
