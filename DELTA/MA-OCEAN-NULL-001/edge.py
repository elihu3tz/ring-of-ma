import json,numpy as np
from model import basin,terrain,metrics,P,C
heights=[0.,.25,.5,1.,2.,4.]
rows=[]
for h in heights:
    ref=basin(256)[0](h)
    row={'height_m':h,'reference_volume_m3':ref,'grids':{}}
    for n in (2,4,8,64):
        v=basin(n)[0](h); z=terrain(n)
        row['grids'][str(n)]={'volume_m3':v,'residual_m3':v-ref,'wet_cells':int((z<h).sum()),'grid_cells':n*n}
    rows.append(row)
# Gravity input semantics: 0 is valid and yields zero flow; missing cannot compute.
def flow(g,head):
    if g is None or head is None:return None
    return float(np.sign(head)*20*np.sqrt(2*g*abs(head)))
assert flow(0,1)==0 and flow(None,1) is None
out={'dry_wet':rows,'gravity_zero':flow(0,1),'gravity_missing':flow(None,1),'gravity_empty_samples':metrics([]),'note':'wet/dry quadrature versus finer synthetic grid; zero wet cells does not imply no observations'}
(P/'edge.json').write_text(json.dumps(out,indent=2)+'\n')
for r in rows: print(r['height_m'],r['reference_volume_m3'], [(n,round(x['residual_m3'],3),x['wet_cells']) for n,x in r['grids'].items()])
