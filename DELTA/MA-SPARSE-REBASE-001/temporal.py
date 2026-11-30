from pathlib import Path
import numpy as np, json, math
P=Path(__file__).parent
T=14000.; pi=np.pi; times=np.arange(0,56000+1,1); phase=1.5*pi*times/T
# Sparse samples with fixed gap; axis-only reconstruction via unwrap of doubled phase.
def test(step):
    ix=np.arange(0,len(times),step)
    if ix[-1]!=len(times)-1:ix=np.r_[ix,len(times)-1]
    p=phase[ix]; axial=p%pi
    restored=np.unwrap(2*axial)/2
    full=np.interp(times,times[ix],restored)
    exact=np.interp(times,times[ix],p)
    return {'gap_s':step,'anchors':len(ix),'max_axial_step_rad':float(np.max(np.diff(p))),
            'phase_only_end_turns':float(restored[-1]/(2*pi)),
            'phase_plus_winding_end_turns':float(exact[-1]/(2*pi)),
            'phase_only_rmse_rad':float(np.sqrt(np.mean((full-phase)**2))),
            'phase_with_winding_rmse_rad':float(np.sqrt(np.mean((exact-phase)**2)))}
tests=[test(s) for s in [1000,4000,4666,4667,7000,14000]]
# Quantization of centered polar vector near Ceres in fixed display units.
rows=[]
for base in (20,100,500):
    for dr in (1e-3,1e-5,1e-7,1e-9):
        d=15*(1-2.8/(2.8+dr))*base/100
        x=85*base/100+d*np.cos(.8); y=d*np.sin(.8)
        xx=round(x,6)-85*base/100; yy=round(y,6)
        known=xx!=0 or yy!=0
        rows.append({'base':base,'delta_au':dr,'radius':d,'phase_recovered':float(np.arctan2(yy,xx)) if known else None})
r={'period_s':T,'outer_phase_rate_rad_s':1.5*pi/T,'max_unambiguous_axial_gap_s':T/3,
   'condition':'strictly less than pi/2 phase increment if nearest-neighbor unwrap; assumes smooth known direction bound',
   'sampling':tests,'quantization':rows,'status':'synthetic fixed-angle trajectory, not real orbit; probe sparse gaps not missing-object inference'}
assert tests[0]['phase_only_rmse_rad']<1e-10 and tests[3]['phase_only_rmse_rad']>1
assert max(x['phase_with_winding_rmse_rad'] for x in tests)<1e-10
(P/'temporal.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
