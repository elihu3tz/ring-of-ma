"""Generate and directly evaluate ASCII AIGER combinational ACK circuits."""
from pathlib import Path
from hashlib import sha256
from itertools import product
from gitflight import git,payload
import json
ROOT=Path(__file__).parent
REPO=ROOT/"honey-godit.git"
pairs=[json.loads(l) for l in (ROOT/"ack-pairs.jsonl").read_text().splitlines()]
assert len(pairs)==595
I=4*len(pairs);ins=[2*i for i in range(1,I+1)]
gates=[];outputs=[];mapping=[]
def and_gate(a,b):
    lhs=2*(I+len(gates)+1)
    assert 0<=a<lhs and 0<=b<lhs
    gates.append((lhs,max(a,b),min(a,b)));return lhs
def xor_gate(a,b):
    return and_gate(and_gate(a,b^1)^1,and_gate(a^1,b)^1)^1
for i,p in enumerate(pairs):
    av,a,bv,b=ins[4*i:4*i+4]
    not_a=and_gate(av,a^1)
    known=and_gate(av,bv)
    target=and_gate(known,xor_gate(a^1,b))
    outputs.extend((av,not_a,known,target))
    mapping.append({"pair":i,"a_commit":p["a_commit"],"b_commit":p["b_commit"],
                    "inputs":dict(a_valid=av,a_value=a,b_valid=bv,b_value=b),
                    "outputs":dict(not_valid=av,not_value=not_a,cnot_valid=known,cnot_value=target),
                    "phase_status":"UNOBSERVED"})
M=I+len(gates)
lines=[f"aag {M} {I} 0 {len(outputs)} {len(gates)}",*map(str,ins),*map(str,outputs),
       *(" ".join(map(str,g)) for g in gates)]
for p in mapping:
    i=p["pair"]
    for j,label in enumerate(("A_valid","A_value","B_valid","B_value")):lines.append(f"i{4*i+j} pair{i}_{label}")
    for j,label in enumerate(("NOT_valid","NOT_value","CNOT_valid","CNOT_value")):lines.append(f"o{4*i+j} pair{i}_{label}")
lines+=["c","BeeOS ACK pair gates; CNOT(NOT(A), B); unknown is represented by separate validity."]
raw=("\n".join(lines)+"\n").encode("ascii")
(ROOT/"beeos.aag").write_bytes(raw);(ROOT/"beeos.donag").write_bytes(raw)
(ROOT/"aag-map.jsonl").write_bytes(b"".join(payload(x) for x in mapping))

# Independent parser/evaluator consumes the emitted file rather than in-memory circuit.
def parse(data):
    s=data.decode("ascii").splitlines();magic,m,ni,nl,no,na=s[0].split()
    assert magic=="aag";m,ni,nl,no,na=map(int,(m,ni,nl,no,na));assert nl==0 and m==ni+na
    inputs=list(map(int,s[1:1+ni]));out=list(map(int,s[1+ni:1+ni+no]))
    gs=[tuple(map(int,x.split())) for x in s[1+ni+no:1+ni+no+na]]
    assert inputs==list(range(2,2*ni+1,2))
    assert all(lhs==2*(ni+i+1) and lhs>r1>=r2>=0 for i,(lhs,r1,r2) in enumerate(gs))
    assert all(0<=x<=2*m+1 for x in out)
    return m,inputs,out,gs

def evaluate(parsed,bits):
    m,inputs,out,gs=parsed
    assert len(bits)==len(inputs)
    v=[0]*(m+1)
    for lit,bit in zip(inputs,bits):v[lit//2]=bit
    def val(lit):return v[lit//2]^(lit&1)
    for lhs,a,b in gs:v[lhs//2]=val(a)&val(b)
    return [val(lit) for lit in out]

p=parse((ROOT/"beeos.aag").read_bytes())
count=0
for av,a,bv,b in product((0,1),repeat=4):
    expected=[av,av&(1-a),av&bv,(av&bv)&((1-a)^b)]
    actual=evaluate(p,[av,a,bv,b]*595)
    assert actual==expected*595
    count+=595
# Direct current input: no live ACK observed, all valid bits zero.
live_output=evaluate(p,[0,0,0,0]*595)
assert live_output==[0]*2380
assert (ROOT/"beeos.donag").read_bytes()==raw
report={"schema":"beeos/aag/1","scope":"direct local evaluation, combinational circuit","pairs":595,
        "inputs":I,"outputs":len(outputs),"and_gates":len(gates),"latches":0,"pair_cases":count,
        "live_valid_pairs":0,"live_status":"UNOBSERVED","sha256":sha256(raw).hexdigest()}
(ROOT/"aag-report.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report))

# Add actual commit linkage in the existing local bare DAG; preserve .comply.
ref="refs/heads/aag"
if git(REPO,"for-each-ref","--format=%(refname)",ref).strip():
    raise FileExistsError("AAG ref already exists")
parent=git(REPO,"rev-parse","refs/heads/comply").decode().strip()
reachable=set(git(REPO,"rev-list",parent).decode().splitlines())
assert all(x["a_commit"] in reachable and x["b_commit"] in reachable for x in mapping)
buf=bytearray()
def line(s):buf.extend(s.encode()+b"\n")
def data(d):line(f"data {len(d)}");buf.extend(d+b"\n")
line("commit "+ref);line("committer BeeOS <beeos@example.invalid> 0 +0000");data(b"BeeOS: direct ASCII AIGER ACK bank")
line("from "+parent)
for f in ("beeos.aag","beeos.donag","aag-map.jsonl","aag-report.json","build_aag.py"):
    line("M 100644 inline "+f);data((ROOT/f).read_bytes())
line("");line("done");git(REPO,"fast-import","--quiet",data=bytes(buf))
commit=git(REPO,"rev-parse",ref).decode().strip()
assert git(REPO,"rev-parse",commit+"^").decode().strip()==parent
assert git(REPO,"show",commit+":beeos.aag")==raw
git(REPO,"fsck","--full")
print("AAG COMMIT",commit)
