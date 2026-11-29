from pathlib import Path
import ctypes as C, json, numpy as np
P=Path(__file__).parent
# Fixed synthetic terrain, 64 equal-area cells per basin.
y,x=np.mgrid[-3.5:4.5,-3.5:4.5]; z=(x*x+y*y)/16+0.1*x
area=1.0
T=48
v_a=24+12*np.cos(np.arange(T)*2*np.pi/24); v_b=48-v_a
levels=np.empty((T,2)); full=np.empty((T,2,8,8))
for t in range(T):
 for b,V in enumerate((v_a[t],v_b[t])):
  lo,hi=float(z.min()),float(z.max()+V)
  for _ in range(60):
   h=(lo+hi)/2
   if np.maximum(0,h-z).sum()*area<V: lo=h
   else: hi=h
  levels[t,b]=(lo+hi)/2; full[t,b]=np.maximum(0,levels[t,b]-z)
vol=full.sum(axis=(-2,-1))*area
assert np.max(abs(vol.sum(axis=1)-48))<1e-10
arrays={'terrain':z,'water_depth_8':full,'level':levels,'volume':vol,'observed_mask':np.ones_like(full)}
metrics=[]
for n in (2,4,8):
 k=8//n
 coarse=full.reshape(T,2,n,k,n,k).mean(axis=(3,5)); recon=coarse.repeat(k,axis=2).repeat(k,axis=3)
 mz=z.reshape(n,k,n,k).mean(axis=(1,3)); naive=np.maximum(0,levels[:,:,None,None]-mz)
 mse=float(np.mean((recon-full)**2)); flux=coarse.sum(axis=(-2,-1))*k*k
 err=float(np.max(abs(flux-vol))); naive_err=float(np.max(abs(naive.sum(axis=(-2,-1))*k*k-vol)))
 assert err<1e-10
 metrics.append({'grid':n,'mse_depth':mse,'rmse_depth':mse**.5,'max_volume_residual':err,'max_naive_terrain_volume_residual':naive_err,'missing':0})
 arrays[f'water_depth_{n}']=coarse
# Use installed native HDF5 directly, no Python binding dependency.
lib=C.CDLL('libhdf5_serial.so.310',mode=C.RTLD_GLOBAL); hl=C.CDLL('libhdf5_serial_hl.so.310')
hid=C.c_longlong; hsize=C.c_ulonglong
lib.H5Fcreate.argtypes=[C.c_char_p,C.c_uint,hid,hid];lib.H5Fcreate.restype=hid
lib.H5Fopen.argtypes=[C.c_char_p,C.c_uint,hid];lib.H5Fopen.restype=hid
lib.H5Fclose.argtypes=[hid];lib.H5Fclose.restype=C.c_int
hl.H5LTmake_dataset_double.argtypes=[hid,C.c_char_p,C.c_int,C.POINTER(hsize),C.POINTER(C.c_double)];hl.H5LTmake_dataset_double.restype=C.c_int
hl.H5LTread_dataset_double.argtypes=[hid,C.c_char_p,C.POINTER(C.c_double)];hl.H5LTread_dataset_double.restype=C.c_int
f=lib.H5Fcreate(str(P/'ocean.h5').encode(),2,0,0);assert f>=0
for name,a in arrays.items():
 a=np.ascontiguousarray(a,dtype=np.float64); dims=(hsize*a.ndim)(*a.shape)
 assert hl.H5LTmake_dataset_double(f,name.encode(),a.ndim,dims,a.ctypes.data_as(C.POINTER(C.c_double)))>=0
assert lib.H5Fclose(f)>=0
f=lib.H5Fopen(str(P/'ocean.h5').encode(),0,0);assert f>=0
for name,a in arrays.items():
 back=np.empty(a.shape,dtype=np.float64);assert hl.H5LTread_dataset_double(f,name.encode(),back.ctypes.data_as(C.POINTER(C.c_double)))>=0
 assert np.array_equal(a,back)
assert lib.H5Fclose(f)>=0
result={'schema':'ma/ocean-frames/1','terrain':'synthetic, equal area 1 m² per fine cell','frames':T,'basins':2,'total_volume_m3':48,'gravity_ref_m_s2':3.71,'gravity_used_in_geometry':False,'hdf5_readback':len(arrays),'metrics':metrics,'level_max_step_m':float(np.max(abs(np.diff(levels,axis=0)))),'vhdl':'address controller only; not tested in HDL simulator'}
(P/'evidence.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
