"""Project read-only Rust TSV into the existing Godot bridge map."""
import json, math, sys
from pathlib import Path
base = Path(__file__).resolve().parent
model = json.loads((base / "model.json").read_text())
rows = [line.split("\t") for line in Path(sys.argv[1]).read_text().splitlines()]
assert len(rows) == 9 and len({r[0] for r in rows}) == 9
colors = {"T":"#3f9f6b","F":"#c0392b","U":"#e5b84c"}
terrain=[]
for i, (name,value,commit,blob,keep,notes) in enumerate(rows):
    a = i * math.tau / len(rows)
    terrain.append(dict(id=name.replace("-","_"),name="keep/"+name,role="root .gitkeep = note: "+value,position=[round(11*math.cos(a),3),0,round(7.7*math.sin(a),3)],radius=1.6,height=3.2 if value=="T" else 1.4,color=colors[value],anchor_id=blob[:7],keep=commit,blob=blob or None,keep_blob=keep or None,note_blobs=notes.split(",") if notes else [],value=value))
model.update(version="bridge-map-so-001",terrain=terrain,live_presence=False,current_changed=False,fuse_changed=False)
model["frame"]["kind"]="Nine selected Git keeps; strict root .gitkeep equality to native or legacy note; synthetic positions"
model["semantics"].update(T="root .gitkeep matches a note blob",F="note exists but root .gitkeep does not match",U="no note on keep",selection="owner's nine cells; two additional triple refs intentionally not rendered")
(base/"model.json").write_text(json.dumps(model,ensure_ascii=False,indent=2)+"\n")
