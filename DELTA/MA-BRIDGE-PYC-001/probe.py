import hashlib
import json
from pathlib import Path
p = Path(__file__).with_name("source.json")
raw = p.read_bytes()
doc = json.loads(raw)
assert doc["id"] == "MA-LEAN-CI-LINK-001"
assert doc["mode"] == "reference-only"
assert doc["actual_access_changes"] is False
assert doc["reference"]["repository"] == "elihu3tz/ring_of_alefbet"
print(json.dumps({"id": doc["id"], "sha256": hashlib.sha256(raw).hexdigest(), "workflow": doc["reference"]["workflow"], "status": "PASS", "mode": "reference-only"}, sort_keys=True))
