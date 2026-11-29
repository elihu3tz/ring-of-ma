"""Read-only bridge to pinned GitBee data; verify exact Git object identities."""
from pathlib import Path
import hashlib,json,re
root=Path(__file__).resolve().parent
manifest=json.loads((root/"hive-binding.json").read_text())
def oid(data): return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
for item in manifest["records"]:
    data=(root/item["local_path"]).read_bytes()
    assert oid(data)==item["git_blob"], item["source_path"]
b=json.loads((root/"hive-inputs/boundaries.json").read_text())
s=json.loads((root/"hive-inputs/surface-boundary.json").read_text())
assert b["inner_boundary"]["commit"]==s["core_commit"]==manifest["core_commit"]
home=json.loads((root.parent/"MA-MARS-CORE-PACK-001/gitbee-home.json").read_text())
assert home["pack"]["git_blob"]==manifest["core_pack_blob"] and home["resident"]["label"]==b["queen"]
arc=(root/"hive-inputs/core-arc.ttl").read_text()
intervals=int(re.search(r"h:intervals (\d+)",arc).group(1))
samples=len(re.findall(r"^h:sample\d+ a h:ArcSample",arc,re.M))
assert samples==intervals+1
assert b["population"]==b["workers"]+1 and b["cells"]==64 and b["radix"]==85
print(b["population"],b["workers"],b["cells"],intervals)
