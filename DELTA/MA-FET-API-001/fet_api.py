"""Pure FET comparison; no native loading or remote execution."""
import json, math, re, sys

KEYS = {"schema","event_id","frame","commit","runtime","quantity","unit","status","value"}
def validate(p, runtime):
    if not isinstance(p,dict) or set(p)!=KEYS: raise ValueError("record fields")
    if p["schema"]!="ring-of-ma/fet-projection/1" or p["runtime"]!=runtime: raise ValueError("schema/runtime")
    if not all(isinstance(p[k],str) and p[k] for k in ("event_id","frame")): raise ValueError("event/frame")
    if not isinstance(p["commit"],str) or not re.fullmatch(r"[0-9a-f]{40}",p["commit"]): raise ValueError("commit")
    if p["quantity"]!="godot_volume_allocation" or p["unit"]!="normalized_volume": raise ValueError("quantity/unit")
    v=p["value"]
    if p["status"]=="UNOBSERVED":
        if v is not None: raise ValueError("unobserved must be null")
    elif p["status"]=="OBSERVED":
        if type(v) not in (int,float) or not math.isfinite(v) or v<0: raise ValueError("observed must be finite and nonnegative")
    else: raise ValueError("status")

def compare(source,drain):
    if not isinstance(source,dict) or not isinstance(drain,dict): raise ValueError("record fields")
    pair=(source.get("runtime"),drain.get("runtime"))
    if pair not in (("R/libdyn.so","GODOT/godot.so"),("GODOT/godot.so","R/libdyn.so")): raise ValueError("runtime pair")
    validate(source,pair[0]); validate(drain,pair[1])
    out={"schema":"ring-of-ma/fet-result/1","source":source,"drain":drain,"delta":None,"tolerance":1e-12,"current_changed":False,"fuse_changed":False}
    out["godot_bypass"]={"lower":-0.05,"upper":0.05,"width":0.10,"active":None}
    if any(source[k]!=drain[k] for k in ("event_id","frame","commit","quantity","unit")):
        out["status"]="FRAME_MISMATCH"
    elif source["status"]!="OBSERVED" or drain["status"]!="OBSERVED":
        out["status"]="UNOBSERVED"
    else:
        out["delta"]=drain["value"]-source["value"]
        out["status"]="MATCH" if abs(out["delta"])<=out["tolerance"] else "RESIDUAL"
        out["godot_bypass"]["active"]=abs(out["delta"])<=0.05+out["tolerance"]
    return out

if __name__=="__main__":
    records=[json.loads(line) for line in sys.stdin if line.strip()]
    if len(records)!=2: raise ValueError("expected exactly two JSONL records")
    print(json.dumps(compare(*records),allow_nan=False,separators=(",",":")))
