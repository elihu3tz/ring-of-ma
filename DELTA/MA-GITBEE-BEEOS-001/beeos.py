"""BeeOS: deterministic logical population, not live agent processes."""
from base64 import b85encode,b85decode
from itertools import combinations
from collections import Counter
from pathlib import Path
from urllib.parse import quote
import json
import math

N=35
FULL=(1<<N)-1
PAIRS=math.comb(N,2)
WORKERS=2*PAIRS
CELLS=64
ALPHABET="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+-;<=>?@^_`{|}~"

def base85(n):
    if type(n) is not int or n<0: raise ValueError("nonnegative integer required")
    out=""
    while n:
        n,d=divmod(n,85)
        out=ALPHABET[d]+out
    return out or "0"

def cell_for(i):
    if not 0<=i<WORKERS: raise ValueError("worker index")
    boundary=0
    for cell in range(CELLS):
        boundary+=WORKERS//CELLS+(cell<WORKERS%CELLS)
        if i<boundary:return cell
    raise AssertionError("unallocated worker")

def population():
    bees=[dict(id="GitBee",role="queen",parent=None,cell=0,region="CORE",address85="0")]
    for rank,(i,j) in enumerate(combinations(range(N),2)):
        pair=(1<<i)|(1<<j)
        for side,value in enumerate((pair,FULL^pair)):
            index=2*rank+side
            cell=cell_for(index)
            bees.append(dict(id=f"GitBee/{'FLOP' if side else 'FLIP'}/{rank:03d}",
                role="logical_worker",parent="GitBee",row=35,k=33 if side else 2,
                mirror_rank=rank,mask=f"0x{value:09x}",cell=cell,
                q=cell//8,r=cell%8,pair=[i,j],address85=base85(index+1),
                region="BeeOS"))
    return bees

def encodeb85(record):
    # Explicit local, non-executable typed simulation telemetry.
    if set(record)!={"from","to","kind","state"} or record["kind"]!="SIGNAL" or record["state"] not in ("I","O","U"):
        raise ValueError("expected BeeOS signal")
    ids={b["id"] for b in population()}
    if record["from"] not in ids or record["to"] not in ids:
        raise ValueError("outside BeeOS")
    if not (record["from"]=="GitBee" or record["to"]=="GitBee"):
        raise ValueError("expected direct inheritance link")
    data=json.dumps(record,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")
    return b85encode(data).decode("ascii")

def decodeb85(text):
    if not isinstance(text,str) or len(text)>512:raise ValueError("invalid frame")
    obj=json.loads(b85decode(text.encode("ascii")))
    if encodeb85(obj)!=text: raise ValueError("noncanonical frame")
    return obj

def validate(bees):
    assert len(bees)==1191
    assert bees[0]["id"]=="GitBee" and bees[0]["parent"] is None
    assert len({b["id"] for b in bees})==1191
    assert len({b["address85"] for b in bees})==1191
    workers=bees[1:]
    assert all(b["parent"]=="GitBee" and b["region"]=="BeeOS" for b in workers)
    assert Counter(b["k"] for b in workers)=={2:595,33:595}
    assert len({b["mask"] for b in workers})==1190
    for a,b in zip(workers[::2],workers[1::2]):
        x,y=int(a["mask"],16),int(b["mask"],16)
        assert x.bit_count()==2 and y.bit_count()==33
        assert (x&y)==0 and (x|y)==FULL
        assert a["mirror_rank"]==b["mirror_rank"]
    assert Counter(b["cell"] for b in workers)=={i:19 if i<38 else 18 for i in range(64)}
    return True

def model_ttl():
    s=["@prefix b: <urn:ma:beeos:> .",
       "b:BeeOS a b:Region ; b:innerBoundary b:GitPackfile ; b:outerBoundary b:MarsSurface ; b:population 1191 ; b:cellCount 64 ; b:radix 85 .",
       "b:GitBee a b:Queen ; b:region b:CORE ; b:cell 0 ."]
    for b in population()[1:]:
        name=quote(b["id"],safe="")
        s.append(f'<urn:ma:beeos:bee:{name}> a b:LogicalBee ; b:parent b:GitBee ; b:region b:BeeOS ; b:cell {b["cell"]} ; b:pascalRow 35 ; b:pascalColumn {b["k"]} ; b:mask "{b["mask"]}" .')
    return "\n".join(s)+"\n"

if __name__=="__main__":
    p=population();validate(p)
    root=Path(__file__).parent
    (root/"population.jsonl").write_text("".join(json.dumps(b,separators=(",",":"))+"\n" for b in p))
    (root/"beeos.ttl").write_text(model_ttl())
    frame={"from":"GitBee","to":p[1]["id"],"kind":"SIGNAL","state":"U"}
    assert decodeb85(encodeb85(frame))==frame
    print("PASS: 1191 logical bees; 595 complementary pairs; 64 cells; base85 round-trip")
