from pathlib import Path
import json, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=Path(__file__).parent
rows=json.loads((p/'godot-result.json').read_text())
theta=math.pi*9810.429/14000
def project(r,b):
    k=b/100
    if r<=2.8:return np.array([85*r/2.8*k,0])
    d=15*(1-2.8/r); q=1.5*theta
    return k*np.array([85+d*math.cos(q),d*math.sin(q)])
err=max(np.linalg.norm(np.array([r['projection']['x'],r['projection']['y']])-project(r['au'],r['base'])) for r in rows)
assert err<1e-10
a=[r for r in rows if r['base']==100]
outer=[r for r in a if r['projection']['flag']==32768]
shadow=np.array([r['projection']['y'] for r in outer])
mse=float(np.mean(shadow**2)); rmse=math.sqrt(mse)
# Sparse IDs are independent of scale and absence is unknown.
res={'native_godot':'PASS','zig_source':'prepared; compiler not installed','anchors':len(a),'outer_anchors':len(outer),'numeric_crosscheck_max_abs':err,'outer_shadow_mse':mse,'outer_shadow_rmse':rmse,'base_scaled_shadow_rmse':{str(b):rmse*b/100 for b in [20,100,500]},'ceres_phase':None,'unobserved_cell':None,'phase_mod_pi_alias':'theta and theta+pi have opposite centered vectors but identical axis','note':'nominal semantic planet anchors; not actual galactic sky positions'}
(p/'result.json').write_text(json.dumps(res,indent=2)+'\n')
plt.style.use('dark_background')
fig,axes=plt.subplots(3,1,figsize=(12,8),layout='constrained')
for ax,b in zip(axes,[20,100,500]):
    rr=[r for r in rows if r['base']==b]
    ax.axvline(.85*b,color='#facc15',linestyle='--',alpha=.7)
    for i,r in enumerate(rr):
        q=r['projection']; col='#b89cff' if q['flag'] else '#68d9d0'
        ax.scatter(q['x'],q['y'],s=40,c=col)
        ax.annotate(r['anchor'],(q['x'],q['y']),xytext=(0,5+12*(i%2)),textcoords='offset points',fontsize=7,rotation=20)
    ax.set_xlim(0,b*1.03);ax.set_ylim(-b*.18,b*.2);ax.set_title(f'Base {b}: {b*.85:g} + {b*.15:g} | 10 sparse anchors');ax.grid(alpha=.15)
fig.savefig(p/'rebase.png',dpi=160)
print(json.dumps(res,indent=2))
