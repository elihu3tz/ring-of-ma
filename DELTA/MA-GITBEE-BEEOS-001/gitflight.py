"""Generate a self-contained synthetic BeeOS bare Git repository."""
from collections import Counter
from hashlib import sha1
from pathlib import Path
from subprocess import run,PIPE
from beeos import population,validate
import argparse,json

def payload(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii")

def oid(data):
    return sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def git(repo,*args,data=None):
    return run(["git","-C",str(repo),*args],input=data,stdout=PIPE,stderr=PIPE,check=True).stdout

def build(repo):
    if repo.exists():
        raise FileExistsError(f"choose a new output path: {repo}")
    repo.parent.mkdir(parents=True,exist_ok=True)
    run(["git","init","--bare","--object-format=sha1","--initial-branch=beeos",str(repo)],check=True,capture_output=True)
    bees=population();validate(bees)
    fl=bytearray()
    def line(s):fl.extend(s.encode("ascii")+b"\n")
    def data(d):line(f"data {len(d)}");fl.extend(d+b"\n")
    def blob(mark,d):line("blob");line(f"mark :{mark}");data(d)
    def commit(ref,description):
        line(f"commit {ref}");line("committer BeeOS <beeos@example.invalid> 0 +0000");data(description.encode())
    blob(1,b"")
    entries=[]
    for i,b in enumerate(bees):
        body=payload(b);body_oid=oid(body)
        label="queen" if i==0 else b["id"].split("/")[-2].lower()+"-"+b["id"].split("/")[-1]
        folder=f"cells/{b['cell']:02d}/{label}"
        note=payload({"schema":"beeos/gitnote/1","bee":b["id"],"blob":body_oid,
                      "parent":b["parent"],"scope":"logical model","state":"U"})
        m=2+i*2
        blob(m,body);blob(m+1,note)
        entries.append(dict(id=b["id"],cell=b["cell"],address85=b["address85"],blob=body_oid,note_blob=oid(note),
            keep_path=folder+"/.gitkeep",body_path=folder+"/bee.json",body_mark=m,note_mark=m+1))
    manifest=[{k:v for k,v in e.items() if not k.endswith("_mark")} for e in entries]
    manifest_data=b"".join(payload(e) for e in manifest)
    mm=2+2*len(bees)
    blob(mm,manifest_data)
    commit("refs/heads/beeos","BeeOS: 1191 logical bee bodies and keep wings")
    for e in entries:
        line(f"M 100644 :{e['body_mark']} {e['body_path']}")
        line(f"M 100644 :1 {e['keep_path']}")
    line(f"M 100644 :{mm} population-map.jsonl");line("")
    commit("refs/notes/beeos","BeeOS: note wings")
    for e in entries:
        line(f"M 100644 :{e['note_mark']} {e['blob']}")
    line("");line("done")
    git(repo,"fast-import","--quiet",data=bytes(fl))
    assert git(repo,"rev-parse","--is-bare-repository").strip()==b"true"
    assert len(set(e["blob"] for e in manifest))==1191
    tree=git(repo,"ls-tree","-r","--name-only","refs/heads/beeos").decode().splitlines()
    assert len([x for x in tree if x.endswith("/.gitkeep")])==1191
    assert len([x for x in tree if x.endswith("/bee.json")])==1191
    objects={}
    for row in git(repo,"ls-tree","-r","refs/heads/beeos").decode().splitlines():
        info,path=row.split("\t",1)
        objects[path]=info.split()[2]
    assert all(objects[e["body_path"]]==e["blob"] for e in manifest)
    assert all(objects[e["keep_path"]]==oid(b"") for e in manifest)
    notes=git(repo,"notes","--ref=beeos","list").decode().splitlines()
    assert len(notes)==1191
    assert {tuple(row.split()) for row in notes}=={(e["note_blob"],e["blob"]) for e in manifest}
    for e in (manifest[0],manifest[1],manifest[-1]):
        assert git(repo,"cat-file","-t",e["blob"]).strip()==b"blob"
        note=json.loads(git(repo,"notes","--ref=beeos","show",e["blob"]))
        assert note["bee"]==e["id"]
    git(repo,"fsck","--full")
    return manifest

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("repo",type=Path)
    a.add_argument("--map",type=Path,required=True)
    args=a.parse_args()
    if args.map.exists():raise FileExistsError("choose a new mapping output")
    result=build(args.repo.resolve())
    args.map.write_bytes(b"".join(payload(x) for x in result))
    print(f"PASS: {len(result)} distinct bee blobs, {len(result)} keep paths, {len(result)} Git notes; bare repository fsck PASS")
