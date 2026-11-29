// Synthetic axial-coordinate honeycomb. No external I/O except explicit export.
import { writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
export const directions = [[1,0],[1,-1],[0,-1],[-1,0],[-1,1],[0,1]];
export const key = (q,r) => `${q},${r}`;
export const uri = (q,r) => `urn:ma:honeycomb:cell:${q}:${r}`;
export const side = 8;
export const wrap = n => ((n % side) + side) % side;
export function build() {
  const cells = new Map();
  for(let q=0;q<side;q++) for(let r=0;r<side;r++)
    cells.set(key(q,r),{q,r,state:"U"});
  return cells;
}
export function links(cells,q,r) {
  return directions.map(([dq,dr],i)=>{
    const nq=wrap(q+dq),nr=wrap(r+dr),target=cells.get(key(nq,nr));
    return {id:`urn:ma:honeycomb:link:${q}:${r}:${i}`,from:uri(q,r),to:uri(nq,nr),
      mask:1n<<BigInt(i),state:target?.state??"U",boundary:false,
      wrapped:nq!==q+dq||nr!==r+dr};
  });
}
export function mask(links) {
  return links.reduce((a,l)=>({known:a.known|(l.state==="U"?0n:l.mask),active:a.active|(l.state==="I"?l.mask:0n)}),{known:0n,active:0n});
}
// Single synchronous tick: an observed input seeds a cell, all others hold.
// Unknown cells can observe an active neighbor on a subsequent tick.
// This is one experimental rule, not part of the FET contract.
export function tick(cells,inputs=new Map()) {
  for (const [id,state] of inputs) if(!cells.has(id)||!["I","O","U"].includes(state)) throw new Error("bad input");
  return new Map([...cells].map(([id,c])=>{
    const l=links(cells,c.q,c.r);
    const state=inputs.has(id)?inputs.get(id):c.state!=="U"?c.state:l.some(x=>x.state==="I")?"I":"U";
    return [id,{...c,state}];
  }));
}
export function svg(cells) {
  const size=26, W=600,H=390;
  const points = (x,y)=>Array.from({length:6},(_,i)=>{
    const a=(60*i-30)*Math.PI/180;
    return `${(x+size*Math.cos(a)).toFixed(1)},${(y+size*Math.sin(a)).toFixed(1)}`;
  }).join(" ");
  const center=({q,r})=>[45+Math.sqrt(3)*size*(q+r/2),52+1.5*size*r];
  const s=[`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">`,
    '<rect width="100%" height="100%" fill="#182225"/>',
    '<text x="20" y="25" fill="#f7e7b0" font-size="17" font-family="sans-serif">GitBee · Honeycomb · 8×8 torus (synthetic)</text>'];
  for(const c of cells.values()){
    const [x,y]=center(c),m=mask(links(cells,c.q,c.r));
    s.push(`<polygon points="${points(x,y)}" fill="${({I:"#edb646",O:"#667c7f",U:"#263b40"})[c.state]}" stroke="#d1a34b" stroke-width="1.5"/>`,
      `<text x="${x}" y="${y-5}" text-anchor="middle" font-size="12" fill="${c.state==="I"?"#182225":"#f7e7b0"}" font-family="monospace">${c.q},${c.r} ${c.state}</text>`,
      `<text x="${x}" y="${y+11}" text-anchor="middle" font-size="9" fill="${c.state==="I"?"#182225":"#f7e7b0"}" font-family="monospace">K:${m.known.toString(16)} A:${m.active.toString(16)}</text>`);
  }
  s.push('</svg>');return s.join("\n");
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href) {
  let c=build();c=tick(c,new Map([["0,0","I"]]));
  c=tick(c);writeFileSync(new URL("./hive.svg",import.meta.url),svg(c));
}
