import collections, hashlib, io, json, math, pathlib, tarfile, sys
src=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2])
out.mkdir(parents=True,exist_ok=False)
rows=[json.loads(l) for l in src.read_text().splitlines()]
assert len(rows)==1191 and len({r['id'] for r in rows})==1191
assert rows[0]['id']=='GitBee' and rows[0]['parent'] is None
assert all(r['parent']=='GitBee' for r in rows[1:])
assert collections.Counter(r['k'] for r in rows[1:])=={2:math.comb(35,2),33:math.comb(35,33)}
assert collections.Counter(r['cell'] for r in rows[1:])=={c:19 if c<38 else 18 for c in range(64)}
manifest=[]
for r in rows:
    name=r['id'].replace('/','-')+'.tar'
    data=(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n').encode()
    path=out/name
    with tarfile.open(path,'w',format=tarfile.USTAR_FORMAT) as t:
        info=tarfile.TarInfo('member.json'); info.size=len(data);info.mode=0o644;info.mtime=0
        t.addfile(info,io.BytesIO(data))
    with tarfile.open(path,'r:') as t:
        assert t.getnames()==['member.json'] and t.extractfile('member.json').read()==data
    manifest.append({'id':r['id'],'file':name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'cell':r['cell']})
assert len(list(out.glob('*.tar')))==1191
(out/'manifest.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in manifest))
result={'status':'PASS','archives':len(manifest),'workers':1190,'queen':'GitBee','cells':64,'scope':'logical data archives; no agent execution'}
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
