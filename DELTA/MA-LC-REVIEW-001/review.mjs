import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
function review(links, lc) {
  const E=links.links.map(x=>[x.a,x.b].sort((a,b)=>a-b));
  const degree=Array(64).fill(0);
  for(const [a,b] of E){degree[a]++;degree[b]++}
  const keys=new Set(E.map(e=>e.join(":")));
  if(E.length!==192||keys.size!==192||degree.some(d=>d!==6)) throw Error("topology mismatch");
  const sums=Array(16).fill(0), alloc=Array.from({length:16},()=>Array(64).fill(0));
  let residual=0,count=0;
  const seen=new Set();
  for(const e of lc.edges){
    const k=[e.a,e.b].sort((a,b)=>a-b).join(":");
    if(!keys.has(k)||seen.has(k)||e.samples.length!==16) throw Error("sample topology mismatch");
    seen.add(k);const steps=new Set();
    for(const s of e.samples){
      if(!Number.isInteger(s.step)||s.step<0||s.step>=16||steps.has(s.step)) throw Error("invalid step");
      steps.add(s.step);
      if(![s.electric_energy_norm,s.magnetic_energy_norm,s.total_energy_norm].every(Number.isFinite)) throw Error("missing energy");
      const q=s.electric_energy_norm+s.magnetic_energy_norm;
      residual=Math.max(residual,Math.abs(q-s.total_energy_norm));sums[s.step]+=q;alloc[s.step][e.a]+=q/2;alloc[s.step][e.b]+=q/2;count++;
    }
  }
  if(seen.size!==keys.size) throw Error("missing edge");
  let arc=0,rad=0,overlap=0,touch=0;
  const pos=Array.from({length:64},(_,i)=>{const a=Math.floor(i/8),r=1+i%8;return [r*Math.cos(2*Math.PI*a/8),r*Math.sin(2*Math.PI*a/8)]});
  const eps=1e-9;
  const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
  const within=(a,b,c)=>[0,1].every(j=>Math.min(a[j],b[j])-eps<=c[j]&&c[j]<=Math.max(a[j],b[j])+eps);
  for(let i=0;i<E.length;i++)for(let j=0;j<i;j++){
    const [a,b]=E[i],[c,d]=E[j];if(new Set([a,b,c,d]).size!==4)continue;
    if((a<c&&c<b&&b<d)||(c<a&&a<d&&d<b))arc++;
    const A=pos[a],B=pos[b],C=pos[c],D=pos[d],o=[cross(A,B,C),cross(A,B,D),cross(C,D,A),cross(C,D,B)];
    if(o[0]*o[1]<-eps&&o[2]*o[3]<-eps)rad++;
    else if(o.every(x=>Math.abs(x)<eps)){const axis=Math.abs(A[0]-B[0])>=Math.abs(A[1]-B[1])?0:1;const len=Math.min(Math.max(A[axis],B[axis]),Math.max(C[axis],D[axis]))-Math.max(Math.min(A[axis],B[axis]),Math.min(C[axis],D[axis]));if(len>eps)overlap++;else if(Math.abs(len)<=eps)touch++}
    else if((Math.abs(o[0])<eps&&within(A,B,C))||(Math.abs(o[1])<eps&&within(A,B,D))||(Math.abs(o[2])<eps&&within(C,D,A))||(Math.abs(o[3])<eps&&within(C,D,B)))touch++;
  }
  const aggregate=v=>{const observed=v.filter(Number.isFinite);const sum=observed.reduce((a,b)=>a+b,0);return {observed:observed.length,sum,full:observed.length===v.length?sum:null}};
  const missing=alloc[0].slice(),zero=alloc[0].slice();missing[27]=null;zero[27]=0;
  const totalResidual=Math.max(...sums.map(x=>Math.abs(x-96)));
  const endpointResidual=Math.max(...alloc.map(v=>Math.abs(v.reduce((a,b)=>a+b,0)-96)));
  return {nodes:64,edges:192,degree:6,samples:count,max_energy_residual:residual,max_total_residual:totalResidual,max_endpoint_residual:endpointResidual,pass:Math.max(residual,totalResidual,endpointResidual)<1e-10,arc_crossings:arc,hive_proper_crossings:rad,hive_collinear_overlaps:overlap,hive_nonincident_touches:touch,missing:aggregate(missing),zero:aggregate(zero)};
}
const names=["lc-links.json","lc-electrostatic.json"];
const pinned={"lc-links.json":"3680b7778dfa0a8d3c2cacf114f19bc369a7dfcc","lc-electrostatic.json":"af0c9da21f587faa21acc250f7da0dede435cdf3"};
const data=names.map((n,i)=>{const b=readFileSync(process.argv[i+2]??new URL("./inputs/"+n,import.meta.url));const sha=createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");if(sha!==pinned[n])throw Error("Git blob mismatch "+n);return JSON.parse(b);});
const result=review(...data);console.log(JSON.stringify(result,null,2));if(!result.pass)process.exitCode=1;
