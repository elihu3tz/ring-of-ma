#!/usr/bin/env python3
"""Build a minimal Git event archive or replay its symbolic observations."""
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HISTORY = Path("GITHISTORY/MA-APRES-SKI-001.json")
TAPE = Path("DELTA/MA-APRES-SKI-001.json")

def git(repo, *args, **kwargs):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, **kwargs)

def build(out):
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        git(repo, "init", "-q", "-b", "main")
        for path in (HISTORY, TAPE, Path("scripts/ma_party.py"), Path("scripts/ma_party.pyc")):
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, repo / path)
        git(repo, "add", ".")
        git(repo, "-c", "user.name=MA Archive", "-c", "user.email=ma-archive@example.invalid",
            "commit", "-qm", "MA Après-ski replay snapshot")
        git(repo, "bundle", "create", str(out / "ma-party.bundle"), "HEAD", "main")
        with (out / "ma-party.pack").open("wb") as fp:
            git(repo, "pack-objects", "--all", "--stdout", stdout=fp)
        git(repo, "bundle", "verify", str(out / "ma-party.bundle"))
        with (out / "ma-party.pack").open("rb") as fp:
            git(repo, "index-pack", "--stdin", "--strict", stdin=fp)
    files = ["ma-party.bundle", "ma-party.pack"]
    (out / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256((out / f).read_bytes()).hexdigest()}  {f}\n" for f in files))
    print("Created:", out)

def replay(speed):
    data = json.loads((ROOT / HISTORY).read_text())
    obs = data["api_observation"]
    print("MA Après-ski | REPLAY (not live) | FUSE unchanged")
    previous = None
    for event in obs["events"]:
        stamp = float(event["slack_ts"])
        if previous is not None and speed:
            time.sleep(max(0, stamp - previous) / speed)
        print(f'{event["utc"]} 🟡 {event["source_label"]} | {event["kind"]} | {event["meaning"]}', flush=True)
        previous = stamp
    print(f'End: {len(obs["events"])} observed events; silence is not failure.')

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("build")
    p.add_argument("--out", type=Path, default=Path("artifacts"))
    p = sub.add_parser("replay")
    p.add_argument("--speed", type=float, default=0, help="0 = instant; 1 = original gaps")
    args = parser.parse_args()
    if args.command == "build":
        build(args.out)
    else:
        if args.speed < 0:
            parser.error("speed must be nonnegative")
        replay(args.speed)
