import math,json,ctypes
from pathlib import Path
P=Path(__file__).parent
lib=ctypes.CDLL(str(P/'gate.so'))
tick=lib.gate_tick;tick.argtypes=[ctypes.c_uint8]*3;tick.restype=ctypes.c_uint8
def nand(a,b):
 if a==0 or b==0:return 1
 if a==1 and b==1:return 0
 return None
def model(events):
 n=0;q=0;rows=[]
 for t,e in enumerate(events):
  if e is None:
   # Unknown observation is not a measured hold; exact physical count is unknown thereafter.
   n=None;q=None
  elif n is not None:
   n+=e;q=tick(q,1,e)
  rows.append({'step':t,'edge':e,'n':n,'q':q,'theta_pi':n,'mod_pi':0 if n is not None else None,'mod_2pi':q,'turns':n//2 if n is not None else None})
 return rows
traces={}; count=0
for step in [1,2,4,5,8,10,25,100]:
 events=[int((t+1)%step==0) for t in range(1000)]
 rows=model(events)
 assert rows[-1]['n']==1000//step and rows[-1]['q']==(1000//step)%2
 assert all(r['q']==r['n']%2 for r in rows)
 count+=len(rows)
 traces[str(step)]={'n':rows[-1]['n'],'turns':rows[-1]['turns'],'q':rows[-1]['q'],'mars_clock_s':1000*86400/88775.244}
unknown=model([1,0,None,1,0]);assert unknown[2]['n'] is None and unknown[-1]['q'] is None
# Double NAND on replicated bit is identity, separate from actual PYC/GHC statuses.
assert all(nand(nand(x,x),nand(x,x))==x for x in (0,1,None))
r={'schema':'ma/pi-loop/1','duration_earth_s':1000,'simulated_not_wall_clock':True,'observed_steps':count,'cases':traces,'unknown_trace':unknown,'double_nand_identity':True,'native_so_tested':True,'actual_runtime_status':None}
(P/'result.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
