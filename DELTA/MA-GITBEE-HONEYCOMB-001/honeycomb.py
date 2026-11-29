"""Synthetic Honeycomb simulator; no device or network control."""
from decimal import Decimal
from enum import Enum
import json
import re
from urllib.parse import quote

class State(str, Enum):
    U = "U"
    HOLD = "HOLD"
    TRANSITION = "TRANSITION"

EPS = Decimal("0.05")
DIRECTIONS = ((1,0), (1,-1), (0,-1), (-1,0), (-1,1), (0,1))
KEYS = ("event_id", "frame", "commit", "quantity", "unit")

def classify(delta):
    if delta is None:
        return State.U
    d = Decimal(str(delta))
    if not d.is_finite():
        raise ValueError("non-finite residual")
    return State.HOLD if abs(d) <= EPS else State.TRANSITION

def compare(source, drain):
    if tuple(source[k] for k in KEYS) != tuple(drain[k] for k in KEYS):
        raise ValueError("different event/frame/model/quantity")
    if {source["runtime"], drain["runtime"]} != {"R/libdyn.so", "GODOT/godot.so"}:
        raise ValueError("expected R and Godot projections")
    for p in (source, drain):
        if p.get("schema") != "ring-of-ma/fet-projection/1":
            raise ValueError("invalid projection schema")
        if not isinstance(p["event_id"],str) or not p["event_id"] or not isinstance(p["frame"],str) or not p["frame"]:
            raise ValueError("missing event or frame")
        if not re.fullmatch(r"[0-9a-f]{40}",p["commit"]):
            raise ValueError("invalid model commit")
        if p["quantity"] != "godot_volume_allocation" or p["unit"] != "normalized_volume":
            raise ValueError("invalid quantity or unit")
        if p["status"] not in ("OBSERVED", "UNOBSERVED"):
            raise ValueError("invalid status")
        if (p["status"] == "UNOBSERVED") != (p["value"] is None):
            raise ValueError("status/value mismatch")
        if p["value"] is not None:
            if isinstance(p["value"],bool) or not isinstance(p["value"],(Decimal,int,float)):
                raise ValueError("invalid numeric projection")
            v = Decimal(str(p["value"]))
            if not v.is_finite() or v < 0:
                raise ValueError("invalid projection")
    d = None if source["value"] is None or drain["value"] is None else Decimal(str(drain["value"])) - Decimal(str(source["value"]))
    return {**{k:source[k] for k in KEYS}, "source":source["runtime"], "drain":drain["runtime"],
            "delta":None if d is None else str(d), "state":classify(d).value}

def neighbors(q, r):
    return [((q+dq)%8, (r+dr)%8) for dq,dr in DIRECTIONS]

def nand(a,b):
    if a not in ("I","O","U") or b not in ("I","O","U"):
        raise ValueError("invalid terminal")
    return "I" if "O" in (a,b) else "O" if a == b == "I" else "U"

def xor(a,b):
    n = nand(a,b)
    return nand(nand(a,n),nand(b,n))

def neighbor_masks(values):
    if len(values) != 6 or any(v not in ("I","O","U") for v in values):
        raise ValueError("six ternary terminal values required")
    return {"known":sum(1<<i for i,v in enumerate(values) if v!="U"),
            "active":sum(1<<i for i,v in enumerate(values) if v=="I")}

def rdf_link(q,r,values):
    m = neighbor_masks(values)
    lines = ["@prefix h: <urn:ma:honeycomb:> .",
             f'<urn:ma:honeycomb:cell:{q}:{r}> a h:Cell ; h:knownMask {m["known"]} ; h:activeMask {m["active"]} .']
    for i,(nq,nr) in enumerate(neighbors(q,r)):
        lines.append(f'<urn:ma:honeycomb:link:{q}:{r}:{i}> a h:Link ; h:from <urn:ma:honeycomb:cell:{q}:{r}> ; h:to <urn:ma:honeycomb:cell:{nq}:{nr}> ; h:mask {1<<i} ; h:signal "{values[i]}" .')
    return "\n".join(lines)+"\n"

def event_rdf(report):
    event = quote(report["event_id"],safe="")
    frame = quote(report["frame"],safe="")
    commit = report["commit"]
    direction = quote(report["source"]+"->"+report["drain"],safe="")
    base = f"urn:ma:honeycomb:projection:{event}:{frame}:{commit}:{direction}"
    q = lambda v: json.dumps(v,ensure_ascii=False)
    lines = ["@prefix h: <urn:ma:honeycomb:> .",
             f"<{base}> a h:Comparison ;",
             f"  h:eventId {q(report['event_id'])} ;",
             f"  h:frame {q(report['frame'])} ;",
             f"  h:modelCommit {q(commit)} ;",
             f"  h:sourceRuntime {q(report['source'])} ;",
             f"  h:drainRuntime {q(report['drain'])} ;",
             f"  h:state {q(report['state'])} ."]
    return "\n".join(lines)+"\n"

if __name__ == "__main__":
    print(rdf_link(0,0,["I","U","O","I","U","O"]),end="")
