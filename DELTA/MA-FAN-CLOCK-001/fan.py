from pathlib import Path
from subprocess import check_output
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import json,hashlib,ctypes as C,shutil
P=Path(__file__).resolve().parent; bare=P.parent/'ma-fan-clock.git'
def git(*a): return check_output(['git','--git-dir='+str(bare),*a],text=True).strip()
ref=git('rev-parse','HEAD'); base=git('rev-parse',ref+'^'); t=datetime.now(timezone.utc)
msd=(t.timestamp()/86400+2440587.5+69.184/86400-2451549.5)/1.0274912517+44796-.0009626
with ThreadPoolExecutor(max_workers=3) as pool:
 fs={k:pool.submit(git,*args) for k,args in {'REF':('rev-parse',ref+'^{commit}'),'DELTA':('diff','--name-status',base,ref),'TRACE':('log','--format=%H %ct',ref)}.items()}
 out={k:f.result() for k,f in fs.items()}
assert out['REF']==ref and out['TRACE'].splitlines()[0].split()[0]==ref
assert 'ocean.h5' in out['DELTA']
frame={'schema':'ma/fan-clock/1','UTC':t.isoformat(),'MTC_hours':24*(msd%1),'MSD':msd,'git_bare':True,'scope':'local reproducible snapshot; not remote live sync','ref':ref,'base':base,'queries':out,'source_hdf5_sha256':hashlib.sha256((P/'ocean.h5').read_bytes()).hexdigest()}
shutil.copyfile(P/'ocean.h5',P/'fan.h5')
lib=C.CDLL('libhdf5_serial.so.310',mode=C.RTLD_GLOBAL);hl=C.CDLL('libhdf5_serial_hl.so.310');hid=C.c_longlong
lib.H5Fopen.argtypes=[C.c_char_p,C.c_uint,hid];lib.H5Fopen.restype=hid
lib.H5Fclose.argtypes=[hid];lib.H5Fclose.restype=C.c_int
hl.H5LTmake_dataset_string.argtypes=[hid,C.c_char_p,C.c_char_p];hl.H5LTmake_dataset_string.restype=C.c_int
hl.H5LTread_dataset_string.argtypes=[hid,C.c_char_p,C.c_char_p];hl.H5LTread_dataset_string.restype=C.c_int
f=lib.H5Fopen(str(P/'fan.h5').encode(),1,0);assert f>=0
raw=json.dumps(frame,ensure_ascii=False).encode();assert hl.H5LTmake_dataset_string(f,b'git_fan_frame',raw)>=0
assert lib.H5Fclose(f)>=0
f=lib.H5Fopen(str(P/'fan.h5').encode(),0,0);buf=C.create_string_buffer(len(raw)+1);assert hl.H5LTread_dataset_string(f,b'git_fan_frame',buf)>=0 and buf.value==raw;assert lib.H5Fclose(f)>=0
frame['fan_hdf5_sha256']=hashlib.sha256((P/'fan.h5').read_bytes()).hexdigest();frame['readback']='PASS';(P/'fan.json').write_text(json.dumps(frame,indent=2,ensure_ascii=False)+'\n');print(json.dumps(frame,indent=2))
