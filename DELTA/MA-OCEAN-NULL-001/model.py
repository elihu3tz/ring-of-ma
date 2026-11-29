from pathlib import Path
import numpy as np, json, math, tomllib, datetime, time, concurrent.futures
P=Path(__file__).parent
C=tomllib.loads((P/'CTX.toml').read_text()); T=C['cycle_earth_s']; G=C['gravity_m_s2']; K=86400/C['mars_sol_earth_s']; dt=C['dt_earth_s']; N=C['duration_earth_s']//dt; V0=C['initial_total_volume_m3']
def phase(t): return math.pi*t/T
def wrap(p): return (p+math.pi/2)%math.pi-math.pi/2
def terrain(n):
    x=(np.arange(n)+.5)/n*2-1
    X,Y=np.meshgrid(x,x)
    return 2*(X*X+Y*Y)+.35*X+.15*np.cos(np.pi*Y)
def basin(n):
    z=terrain(n); a=C['basin_area_m2']/n**2
    def vol(h): return float(np.maximum(h-z,0).sum()*a)
    def level(v):
        lo=float(z.min()); hi=float(z.max()+v/C['basin_area_m2']+1)
        for _ in range(45):
            m=(lo+hi)/2
            if vol(m)<v:lo=m
            else:hi=m
        return (lo+hi)/2
    return vol,level
def simulate(n,clock):
    start=time.monotonic(); vol,level=basin(n); va=V0*.5; vb=V0-va; rows=[]
    # A conservative transfer, with a prescribed semantic phase forcing.
    for j in range(N+1):
        t=j*dt; mars=t*K; u=phase(t); m=phase(mars); driver=wrap(u-m)
        a,b=level(va),level(vb)
        rows.append([t,mars,u%math.pi,m%math.pi,driver,va,vb,a,b,va+vb-V0])
        if j==N:break
        # Direction reversal isolates the two clock conventions.
        sign=1 if clock=='UTC' else -1
        head=a-b+sign*math.sin(driver)
        q=20*math.copysign(math.sqrt(2*G*abs(head)),head)
        transfer=min(va,max(-vb,q*dt))
        va-=transfer; vb+=transfer
    ar=np.array(rows)
    return n,clock,ar,time.monotonic()-start
def metrics(v):
    v=np.asarray(v)
    return {'mse':float(np.mean(v*v)),'rmse':float(np.sqrt(np.mean(v*v)))} if len(v) else {'mse':None,'rmse':None}
def main():
    start=time.monotonic(); jobs=[(n,k) for n in C['grid_sizes'] for k in ('UTC','MTC')]
    with concurrent.futures.ProcessPoolExecutor(max_workers=2) as pool:
        f=[pool.submit(simulate,*j) for j in jobs]; results=[x.result() for x in f]
    by={(n,k):a for n,k,a,_ in results}; out=[]
    for n,k,a,t in results:
        ref=by[64,k]
        out.append({'grid':n,'clock':k,'samples':len(a),'wall_s':t,'volume':metrics(a[:,9]),'level_vs64':metrics(a[:,7]-ref[:,7]),'max_volume_error':float(np.max(abs(a[:,9]))),'min_basin_volume':float(np.min(a[:,5:7])),'max_step_level_change':float(np.max(abs(np.diff(a[:,7]))))})
        assert np.max(abs(a[:,9]))<1e-7 and np.min(a[:,5:7])>=0
        np.savetxt(P/f'{n}-{k}.csv',a,delimiter=',',header='earth_s,mars_clock_s,utc_phase,mtc_phase,phase_residual,day_m3,night_m3,day_h,night_h,volume_residual',comments='')
    # Same data, whitespace only: JSON parses identically; tab has same data.
    fixture={'day':12,'night':12,'residual':None,'observed':[],'zero':0}
    formats={}
    for indent in [2,4,8,'\t']:
        b=json.dumps(fixture,indent=indent).encode();assert json.loads(b)==fixture
        formats[str(indent)]={'bytes':len(b),'same_data':True}
    # Zero, missing and no samples are intentionally separate.
    assert metrics([0])=={'mse':0.,'rmse':0.} and metrics([])=={'mse':None,'rmse':None}
    # Verify the mirror symmetry of opposite drivers in identical basins.
    mirror=max(float(np.max(abs(by[n,'UTC'][:,5]-by[n,'MTC'][:,6]))) for n in C['grid_sizes'])
    assert mirror<1e-7
    o={'configuration':C,'clock_rate':K,'mtc_elapsed_s':N*dt*K,'phase_difference_end_rad':wrap(phase(N*dt)-phase(N*dt*K)),'simulations':out,'mirror_volume_max_error_m3':mirror,'whitespace':formats,'zero_mse':metrics([0]),'missing_mse':None,'empty_mse':metrics([]),'runtime_wall_s':time.monotonic()-start,'limitations':'synthetic terrain, prescribed forcing, not physical Mars ocean; phase clock-rate model, not actual absolute MTC; native language comparisons pending'}
    (P/'result.json').write_text(json.dumps(o,indent=2)+'\n');print(json.dumps(o,indent=2))
if __name__=='__main__':main()
