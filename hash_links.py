"""Content-addressed metadata for BeeOS Git commits; not a signature scheme."""
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPOS = ("beeos-flight.git", "beeos-commits.git", "honey-godit.git")

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")

def digest(name, value):
    return hashlib.new(name, canonical(value)).hexdigest()

def entry(sha1):
    if not re.fullmatch("[0-9a-f]{40}", sha1):
        raise ValueError("invalid SHA-1 tag")
    body = {"schema": "beeos/sha1-tag/1", "sha1": sha1}
    layer = {"schema": "beeos/sha3-envelope/1", "sha3_256": digest("sha3_256", body), "tag": body}
    return {"schema": "beeos/md5-template/1", "md5": digest("md5", layer), "sha3": layer}

def link(kind, a, b):
    endpoints = [{"md5": e["md5"], "sha3_256": e["sha3"]["sha3_256"]} for e in (a,b)]
    payload = {"schema": "beeos/sha2-link/1", "kind": kind, "endpoints": endpoints}
    return {**payload, "sha256": digest("sha256", payload)}

def collect():
    observed = {}
    parents = set()
    for repo in REPOS:
        rows = subprocess.check_output(["git", "--git-dir="+str(ROOT/repo), "rev-list", "--all", "--parents"], text=True)
        for row in rows.splitlines():
            oid, *p = row.split()
            observed.setdefault(oid, set()).add(repo)
            parents.update((parent, oid) for parent in p)
    boundaries = json.loads((ROOT/"boundaries.json").read_text())
    anchor = [boundaries[k]["commit"] for k in ("inner_boundary","outer_boundary")]
    records = {oid: entry(oid) for oid in sorted(set(observed)|set(anchor))}
    if len({e["md5"] for e in records.values()}) != len(records):
        raise ValueError("MD5 label collision")
    edges = [link("git-parent", records[a], records[b]) for a,b in sorted(parents)]
    lc = json.loads((ROOT/"honey-godot/lc-links.json").read_text())["links"]
    for l in lc:
        a,b = l["godot_a"],l["godot_b"]
        assert a in observed and b in observed
        edges.append(link("lc-peer",records[a],records[b]))
    # External core/shell references are explicitly model boundary edges, never Git ancestry.
    head = subprocess.check_output(["git","--git-dir="+str(ROOT/"honey-godit.git"),"rev-parse","refs/heads/lc-els"],text=True).strip()
    edges += [link("core-anchor",records[anchor[0]],records[head]),link("shell-anchor",records[head],records[anchor[1]])]
    return {"schema":"beeos/hash-graph/1","scope":"local Git commit DAG plus symbolic LC/boundary links; MD5 is a label only","records":[{**e,"repositories":sorted(observed.get(oid,[])),"status":"LOCAL_COMMIT" if oid in observed else "EXTERNAL_REFERENCE"} for oid,e in records.items()],"links":edges}

def verify(graph):
    by_md5 = {}
    for e in graph["records"]:
        expected = entry(e["sha3"]["tag"]["sha1"])
        assert all(e[k]==v for k,v in expected.items())
        assert e["md5"] not in by_md5
        by_md5[e["md5"]] = e
    for l in graph["links"]:
        a,b = [by_md5[x["md5"]] for x in l["endpoints"]]
        assert l == link(l["kind"],a,b)
    assert sum(l["kind"]=="lc-peer" for l in graph["links"])==192

if __name__ == "__main__":
    graph=collect()
    verify(graph)
    (ROOT/"commit-hash-links.json").write_bytes(canonical(graph)+b"\n")
    from collections import Counter
    print("HASH GRAPH PASS",len(graph["records"]),dict(Counter(l["kind"] for l in graph["links"])))
