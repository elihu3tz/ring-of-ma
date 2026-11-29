import base64,hashlib,math,subprocess,tempfile,json
from pathlib import Path
def go(*args,cwd):return subprocess.run(['git',*args],cwd=cwd,check=True,capture_output=True,text=True).stdout
cases=[b'',b'\0',b'\xff',bytes(range(256)),'間'.encode(), '間'.encode('utf-16le')]
for x in cases:
    y=base64.b64decode(bytes.fromhex(x.hex()) and base64.b64encode(bytes.fromhex(x.hex())) or b'',validate=True)
    assert x==y and hashlib.sha256(x).digest()==hashlib.sha256(y).digest()
with tempfile.TemporaryDirectory() as d:
    p=Path(d);go('init','-q',cwd=p)
    (p/'.gitignore').write_text('local/\n');(p/'local').mkdir();(p/'local/residual.json').write_text('{"residual":null}')
    assert go('check-ignore','local/residual.json',cwd=p).strip()=='local/residual.json'
    go('add','.gitignore',cwd=p)
    go('-c','user.name=NULL','-c','user.email=null@example.invalid','commit','-qm','test',cwd=p)
    assert not go('log','--','local/residual.json',cwd=p)
    assert (p/'local/residual.json').exists()
wrap=lambda x:(x+math.pi/2)%math.pi-math.pi/2
assert abs(wrap(math.pi-.02)+.02)<1e-12
assert abs(wrap(math.pi))<1e-12
r=[.1,.3];mse=sum(x*x for x in r)/len(r)
assert abs(mse-.05)<1e-12
result={'encoding_cases_passed':len(cases),'all_256_bytes_roundtrip':True,'gitignore_local_file_present_history_empty':True,'phase_examples_passed':2,'synthetic_mse':mse,'synthetic_rmse':math.sqrt(mse),'empty_observed_mse':None,'empty_observed_rmse':None}
print(json.dumps(result))
