import contextlib, hashlib, importlib.util, io, json, marshal, os, pathlib, sys, types
root=pathlib.Path.cwd()
(root/'LOCAL/godot').mkdir(parents=True, exist_ok=True)
os.environ.setdefault('GITHUB_STEP_SUMMARY',str(root/'LOCAL/godot/summary.md'))
core=(root/'scripts/MA.rs').read_text()
results=[]
expected={
    "ma_godot_volume":"55ff925b3f549ef9a0267cb382164fc302e192f221e50bbed7a6e815e052ec55",
    "ma_integrity":"b0f2e89b000279d3443f0a90a8ee9a4a47212256948c94d09730ff9fb57785b6"
}
for name in ('ma_godot_volume','ma_integrity'):
    p=root/'scripts'/(name+'.pyc')
    assert 'scripts/'+p.name in core
    data=p.read_bytes()
    assert hashlib.sha256(data).hexdigest()==expected[name]
    assert data[:4]==importlib.util.MAGIC_NUMBER and data[4:8]==b'\x03\x00\x00\x00'
    assert data[8:16]==importlib.util.source_hash(p.with_suffix('.py').read_bytes())
    code=marshal.loads(data[16:]); assert isinstance(code,types.CodeType)
    stream=io.StringIO()
    with contextlib.redirect_stdout(stream): exec(code, {'__name__':'__main__','__file__':str(p)})
    results.append({'file':p.name,'sha256':hashlib.sha256(data).hexdigest(),'output':stream.getvalue().strip()})
allocation=json.loads(results[0]['output'])
assert allocation['godot']==allocation['volume']/4
assert allocation['elapsed_earth']==allocation['volume']*3/4
assert results[1]['output']=='Recorded observation: 78 / F8; missing 80. DOT decision remains independent.'
print(json.dumps({'status':'PASS','scope':'MA.rs modeled workload via CPython marshal; native Rust/R not executed','runtime':sys.version.split()[0],'results':results,'fuse_changed':False},indent=2))
