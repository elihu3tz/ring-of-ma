"""MA volume allocation; local observation only."""
import json, os, math
from pathlib import Path

def allocate(total):
    if not math.isfinite(total) or total < 0:
        raise ValueError("volume must be finite and nonnegative")
    return {"volume": total, "godot": total / 4, "elapsed_earth": total * 3 / 4}

if __name__ == "__main__":
    raw=os.environ.get("MA_TOTAL_VOLUME")
    total=float(raw) if raw is not None else math.pi
    record={"schema":"ma/godot-volume/1","basis":"pi default" if raw is None else "supplied volume",**allocate(total)}
    path=Path("LOCAL/godot/volume.json")
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(record,indent=2)+"\n")
    print(json.dumps(record))
