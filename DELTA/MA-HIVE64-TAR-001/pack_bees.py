import collections, hashlib, io, json, math, pathlib, tarfile, sys, zlib, tempfile, subprocess
src=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2])
out.mkdir(parents=True,exist_ok=False)
rows=[json.loads(l) for l in src.read_text().splitlines()]
assert len(rows)==1191 and len({r['id'] for r in rows})==1191
assert rows[0]['id']=='GitBee' and rows[0]['parent'] is None
assert all(r['parent']=='GitBee' for r in rows[1:])
assert collections.Counter(r['k'] for r in rows[1:])=={2:math.comb(35,2),33:math.comb(35,33)}
assert collections.Counter(r['cell'] for r in rows[1:])=={c:19 if c<38 else 18 for c in range(64)}
def obj(kind, data):
    raw=kind.encode()+b' '+str(len(data)).encode()+b'\0'+data
    oid=hashlib.sha1(raw).hexdigest()
    return oid, zlib.compress(raw)

def member_objects(row, parent=None):
    data=(json.dumps(row,sort_keys=True,separators=(',',':'))+'\n').encode()
    blob, b=obj('blob',data)
    tree, t=obj('tree',b'100644 member.json\0'+bytes.fromhex(blob))
    identity='GitBee <gitbee@localhost> 1795975200 +0000'
    commit_data=f'tree {tree}\n'+(f'parent {parent}\n' if parent else '')+f'author {identity}\ncommitter {identity}\n\n{row["id"]}\n'
    head, c=obj('commit',commit_data.encode())
    return data, head, {blob:b,tree:t,head:c}

queen_data, queen_head, queen_objects=member_objects(rows[0])
manifest=[]
with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp)
    for r in rows:
        name=r['id'].replace('/','-')+'.tar'
        data, head, objects=member_objects(r, None if r is rows[0] else queen_head)
        files={'member.json':data,
               '.git/HEAD':b'ref: refs/heads/main\n',
               '.git/refs/heads/main':(head+'\n').encode(),
               '.git/config':b'[core]\n\trepositoryformatversion = 0\n\tbare = false\n'}
        for oid, payload in (queen_objects|objects).items():
            files[f'.git/objects/{oid[:2]}/{oid[2:]}']=payload
        # Verify the independent Git repository before packing it.
        import shutil
        gd=root/'.git'
        if gd.exists():shutil.rmtree(gd)
        for path, content in files.items():
            f=root/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(content)
        def git(*args):
            return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.PIPE)
        assert git('rev-parse','HEAD').decode().strip()==head
        assert git('show','HEAD:member.json')==data
        if r is not rows[0]:assert git('rev-parse','HEAD^').decode().strip()==queen_head
        git('read-tree','HEAD')
        files['.git/index']=(gd/'index').read_bytes()
        path=out/name
        with tarfile.open(path,'w',format=tarfile.USTAR_FORMAT) as t:
            for entry, payload in sorted(files.items()):
                info=tarfile.TarInfo(entry);info.size=len(payload);info.mode=0o644;info.mtime=0
                t.addfile(info,io.BytesIO(payload))
        with tarfile.open(path,'r:') as t:
            assert set(t.getnames())==set(files)
            assert all(t.extractfile(entry).read()==payload for entry,payload in files.items())
        manifest.append({'id':r['id'],'file':name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'cell':r['cell'],'head':head,'parent_head':None if r is rows[0] else queen_head})
assert len(list(out.glob('*.tar')))==1191
assert len({r['head'] for r in manifest})==1191
(out/'manifest.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in manifest))
result={'status':'PASS','archives':len(manifest),'workers':1190,'queen':'GitBee','queen_head':queen_head,'unique_heads':1191,'cells':64,'scope':'logical data archives; no agent execution'}
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
