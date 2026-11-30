// MA polar surface sweep. Run: node polar.cjs
function calculate() {
  const pi=Math.PI, r=1, R=3, N=4096;
  const geometries=[
    {name:"sphere",end:pi,area:t=>2*pi*r*r*(1-Math.cos(t)),density:t=>2*pi*r*r*Math.sin(t),volume:4*pi*r**3/3,total:4*pi*r*r},
    {name:"torus",end:2*pi,area:t=>2*pi*r*(R*t+r*Math.sin(t)),density:t=>2*pi*r*(R+r*Math.cos(t)),volume:2*pi*pi*R*r*r,total:4*pi*pi*R*r}
  ];
  const assert=(v,msg)=>{if(!v)throw Error(msg)};
  const out=geometries.map(g=>{
    const samples=[], errors=[];let integral=0,prior=0;
    for(let k=1;k<=N;k++){
      const t=g.end*k/N, prev=g.end*(k-1)/N, mid=(prev+t)/2;
      integral+=(t-prev)*(g.density(prev)+4*g.density(mid)+g.density(t))/6;
      const area=g.area(t), fraction=area/g.total, s=1+fraction;
      assert(area>=prior-1e-12,"nonmonotone area");prior=area;
      errors.push(Math.abs(integral-area));
      if(k%(N/8)===0) samples.push({theta_rad:t,area,fraction,s,log_s:Math.log(s),s_log_s:s*Math.log(s),volume_per_swept_area:g.volume/area});
    }
    const max_error=Math.max(...errors);
    assert(max_error<1e-9,"quadrature mismatch");
    assert(Math.abs(integral-g.total)<1e-9,"total area mismatch");
    assert(Math.abs(g.volume/g.total-(g.name==="sphere"?r/3:r/2))<1e-12,"volume/area");
    return {name:g.name,r,R:g.name==="torus"?R:null,theta_end_rad:g.end,total_surface:g.total,volume:g.volume,volume_per_total_surface:g.volume/g.total,max_quadrature_error:max_error,samples};
  });
  return {status:"PASS",steps:N,assumptions:"r=1 fixed; torus R=3 fixed; theta radians, azimuth integrated over full turn; s=1+swept area/total area (dimensionless); log(s) and s*log(s) evaluated without feedback",geometries:out};
}
console.log(JSON.stringify(calculate(),null,2));
