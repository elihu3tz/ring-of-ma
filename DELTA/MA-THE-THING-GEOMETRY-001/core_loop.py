"""Close the normalized radial projection against pinned MA repository records."""
import json, math, pathlib, subprocess, sys, tomllib
P = pathlib.Path(__file__).resolve().parent
exe = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else P/'out/the_thing.exec'
volume = tomllib.loads((P/'core-volume.toml').read_text())
geo = json.loads((P/'mars-anchors.json').read_text())

def measure(xyz):
    lines = subprocess.check_output([str(exe), *map(str, xyz)], text=True).splitlines()
    vals = dict(line.split() for line in lines[1:-1])
    return {k:float(v) if v != "NULL" else math.nan for k,v in vals.items()}

def inverse(v):
    r,a,b = (v[k] for k in ('r','azimuth_rad','inclination_rad'))
    return [r*math.sin(b)*math.cos(a),r*math.sin(b)*math.sin(a),r*math.cos(b)]

rows=[]
for anchor in geo['anchors']:
    p,l = map(math.radians,(anchor['latitude_deg'],anchor['longitude_east_deg']))
    xyz=[math.cos(p)*math.cos(l),math.cos(p)*math.sin(l),math.sin(p)]
    v=measure(xyz); back=inverse(v)
    error=math.dist(xyz,back)
    rows.append({'name':anchor['name'],'xyz':xyz,'r':v['r'],'azimuth_rad':v['azimuth_rad'],'inclination_rad':v['inclination_rad'],'roundtrip_residual':error,'surface':v['sphere_area'],'volume':v['sphere_volume']})
v=measure([1,0,0]); delta=v['sphere_volume']-volume['sum_exact']; expected=math.prod(volume['shape']); center=measure([0,0,0]);
assert expected==volume['cells']==336 and volume['anchors']==42
assert center['r']==0 and center['sphere_volume']==0 and math.isnan(center['azimuth_rad']) and math.isnan(center['inclination_rad'])
assert abs(delta)<1e-12 and max(x['roundtrip_residual'] for x in rows)<1e-12
result={'schema':'ring-of-ma/mars-core-geometry/1','status':'LOCAL_MATHEMATICAL_CLOSURE','origin':'GitHub logical Mars center [0,0,0]','units':'dimensionless normalized radius, not physical core radius','frame':'planetocentric east-positive, z north','source_refs':{'anchors':'b6a252a40450dbbc720e795f3984b6d357dd2412:DELTA/MA-MARS-GEO-001.json','volume':'f8fbdb1281dcb4dddf78e48076593a68684cc3f0:DELTA/MA-THE-THING-VOLUME-001/result.toml'},'center':{'r':0,'volume':0,'angles':None},'shell':{'r':1,'area':v['sphere_area'],'volume':v['sphere_volume'],'cells':expected,'anchor_count':42,'julia_volume_sum':volume['sum_exact'],'volume_residual':delta},'anchors':rows,'physical_core_radius':None,'current_changed':False,'fuse_changed':False}
print(json.dumps(result,indent=2))
