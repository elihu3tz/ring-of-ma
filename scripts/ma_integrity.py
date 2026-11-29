import hashlib, json, os
from pathlib import Path
model_bytes = Path("CURRENT/model.json").read_bytes()
model = json.loads(model_bytes)
anchor = hashlib.sha256(model_bytes).hexdigest()
assert anchor == "8e94def1b39b72562b5ca3b118d9c1fa701ba259993d30d50bbaa0ec1632dad0", "CURRENT anchor mismatch"
assert model["version"] == "0.1.0"
assert model["root"] == model["owner"] == "elihu3tz"
note = json.loads(Path("DELTA/MA-BYTE-078.gitnote").read_text())
assert note["anchor_sha256"] == anchor
observed = int(note["observed_model_ack"], 16)
required = int(note["required"], 16)
missing = required & ~observed
assert missing == int(note["missing"], 16)
assert required == 0xF8
report = f"Recorded observation: {observed:02X} / {required:02X}; missing {missing:02X}. DOT decision remains independent."
print(report)
with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
    summary.write("## MA integrity\n\n" + report + "\n\nCI success means integrity checks passed, not fuse closure.\n")
