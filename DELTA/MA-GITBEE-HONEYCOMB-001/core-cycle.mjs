// Exact symbolic sequence supplied by MA: marker moves through a fixed glyph row.
import {readFileSync,writeFileSync} from "node:fs";
export const marker="巛";
export const fixed=[..."田方丰必夂回宀虫木蜂巢戶亥田"];
export const slots=fixed.length+1;
export function row(position){
  if(!Number.isInteger(position)||position<0||position>=slots)throw new RangeError("position");
  const chars=[...fixed];chars.splice(position,0,marker);return chars.join("");
}
export function advance(position){
  row(position);return (position+1)%slots;
}
export function cycle(start=1){
  const result=[];let position=start;
  for(let i=0;i<=slots;i++){
    result.push({step:i,position,mask:1n<<BigInt(position),row:row(position)});
    position=advance(position);
  }
  return result;
}
// MA defines the observed loop as a pi arc. Keep symbolic closure
// separate from geometry: step 0 and step 15 are antipodal.
export function arc(radius=1){
  if(!Number.isFinite(radius)||radius<=0)throw new RangeError("radius");
  return cycle().map(s=>{
    const theta=Math.PI*s.step/slots;
    return {...s,theta,x:radius*Math.cos(theta),y:radius*Math.sin(theta)};
  });
}
export function arcTTL(){
  return '@prefix h: <urn:ma:honeycomb:core:> .\n'+
    'h:PiArc a h:Arc ; h:angleUnit "rad" ; h:angleSymbol "pi" ; h:intervals 15 ; h:start h:sample0 ; h:end h:sample15 .\n'+
    arc().map(s=>`h:sample${s.step} a h:ArcSample ; h:position h:slot${s.position} ; h:theta "${s.step}/15*pi" ; h:x ${s.x.toExponential(15)} ; h:y ${s.y.toExponential(15)}${s.step<slots?` ; h:next h:sample${s.step+1}`:""} .`).join("\n")+"\n";
}
export function ttl(){
  const prefix="@prefix h: <urn:ma:honeycomb:core:> .\n";
  return prefix+cycle().slice(0,-1).map(s=>{
    const next=advance(s.position);
    return `h:slot${s.position} a h:MarkerPosition ; h:mask ${s.mask} ; h:glyphRow "${s.row}" ; h:next h:slot${next} .`;
  }).join("\n")+"\n";
}
const source=readFileSync(new URL("./core-sequence.txt",import.meta.url),"utf8").trim().split("\n");
const generated=cycle();
if(JSON.stringify(source)!==JSON.stringify(generated.map(s=>s.row)))throw Error("received sequence mismatch");
writeFileSync(new URL("./core-cycle.ttl",import.meta.url),ttl());
const a=arc();
if(a[0].x!==1||a.at(-1).x!==-1||Math.abs(a.at(-1).y)>1e-12)throw Error("arc endpoints");
writeFileSync(new URL("./core-arc.ttl",import.meta.url),arcTTL());
console.log(`CORE: ${slots} unique positions, ${generated.length} rows, closed=${generated[0].row===generated.at(-1).row}`);
