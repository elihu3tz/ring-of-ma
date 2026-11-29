import hashlib, json, math, subprocess, tempfile, zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
result=json.loads((root/'result.json').read_text())
envelope=json.loads((root/'BARE/envelope.json').read_text())
checks=[]
for g in result['geometries']:
    r=g['r']; R=g['R']; sphere=g['name']=='sphere'; pi=math.pi
    area=4*pi*r*r if sphere else 4*pi*pi*R*r
    volume=4*pi*r**3/3 if sphere else 2*pi*pi*R*r*r
    assert math.isclose(area,g['total_surface'],rel_tol=1e-12)
    assert math.isclose(volume,g['volume'],rel_tol=1e-12)
    for p in g['samples']:
        t=p['theta_rad']; S=2*pi*r*r*(1-math.cos(t)) if sphere else 2*pi*r*(R*t+r*math.sin(t))
        s=1+S/area
        for key,value in [('area',S),('s',s),('log_s',math.log(s)),('s_log_s',s*math.log(s))]: assert math.isclose(p[key],value,rel_tol=1e-12,abs_tol=1e-12)
    checks.append(g['name']+' polar surface samples')
with zipfile.ZipFile(root/'BARE/polar-bare.zip') as z:
    assert z.testzip() is None
    for e in envelope['files']:
        p=root/'BARE'/e['file']; data=p.read_bytes() if p.exists() else z.read(next(n for n in z.namelist() if n.endswith('/'+e['file'])))
        assert hashlib.sha256(data).hexdigest()==e['sha256'] and len(data)==e['bytes']
        assert len(data)/1000==e['kB'] and len(data)/1024==e['KiB']
    checks.append('ZIP and three artifact hashes and unit conversions')
with tempfile.TemporaryDirectory() as d:
    subprocess.run(['git','init','--bare','-q',d],check=True)
    subprocess.run(['git','-C',d,'bundle','verify',str(root/'BARE/polar.bundle')],check=True,capture_output=True)
    subprocess.run(['git','-C',d,'fetch','-q',str(root/'BARE/polar.bundle'),'refs/heads/main:refs/heads/main'],check=True,capture_output=True)
    subprocess.run(['git','-C',d,'fsck','--strict'],check=True,capture_output=True)
    snapshot=subprocess.check_output(['git','-C',d,'show','refs/heads/main:result.json'])
    assert snapshot==(root/'result.json').read_bytes()
    checks.append('bare Git bundle integrity and snapshot identity')
print(json.dumps({'status':'PASS','scope':'polar math and archive integrity only','checks':checks,'unverified':'physical link between geometric ratios and KiB/kB','runtime':'CPython bytecode, external local check, not GitHub Actions'},indent=2))
