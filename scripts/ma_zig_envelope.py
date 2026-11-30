"""Package a bounded Zig build and execution record, not process memory."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zlib

FILES = ("CURRENT/model.json", "DELTA/MA-BYTE-078.gitnote",
         "DELTA/MA-NODE-ZIG-001/node.zig")
def run(args, cwd):
    return subprocess.check_output(args, cwd=cwd, stderr=subprocess.STDOUT)
def sha(data):
    return hashlib.sha256(data).hexdigest()
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, default=Path.cwd())
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--zig", default="zig")
    a = p.parse_args()
    source, out = a.source.resolve(), a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        work, archive = root/"build", root/"archive"
        work.mkdir()
        archive.mkdir()
        for f in FILES:
            dest = work/f
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source/f, dest)
        zigfile = FILES[-1]
        version = run([a.zig, "version"], work).decode().strip()
        if version != "0.13.0":
            raise RuntimeError(f"Expected Zig 0.13.0, got {version}")
        tests = run([a.zig, "test", zigfile], work)
        run([a.zig, "build-exe", zigfile, "-O", "ReleaseSafe", "-femit-bin=zig-node"], work)
        stdout = run([str(work/"zig-node")], work)
        result = (work/"LOCAL/godot/zig-node.json").read_bytes()
        assert json.loads(result)["status"] == "PASS"
        payloads = {f: (work/f).read_bytes() for f in FILES}
        payloads.update({"zig-node": (work/"zig-node").read_bytes(), "stdout.txt": stdout,
                         "tests.txt": tests, "zig-node.json": result})
        evidence = {"schema":"ring-of-ma/zig-envelope/1","zig":version,
                    "scope":"build artifacts and output; no live process memory",
                    "files":{}}
        for name, data in payloads.items():
            dst = archive/name
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
            compressed = zlib.compress(data, 9)
            assert zlib.decompress(compressed) == data
            (archive/(name+".zlib")).write_bytes(compressed)
            evidence["files"][name] = {"bytes":len(data),"zlib_bytes":len(compressed),"sha256":sha(data)}
        (archive/"manifest.json").write_text(json.dumps(evidence, indent=2)+"\n")
        run(["git","init","-q","-b","main"],archive)
        run(["git","add","--","."],archive)
        run(["git","-c","user.name=MA","-c","user.email=ma@example.invalid","commit","-qm","Zig evidence envelope"],archive)
        bundle = out/"zig.bundle"
        run(["git","bundle","create",str(bundle),"refs/heads/main"],archive)
        run(["git","bundle","verify",str(bundle)],archive)
        restored = root/"restored.git"
        run(["git","clone","--bare","-q",str(bundle),str(restored)],root)
        run(["git","fsck","--full"],restored)
        for name,data in payloads.items():
            assert run(["git","show","main:"+name],restored)==data
            assert zlib.decompress(run(["git","show","main:"+name+".zlib"],restored))==data
        (out/"stdout.txt").write_bytes(stdout)
        (out/"zig-node.json.zlib").write_bytes(zlib.compress(result,9))
        evidence["bundle_sha256"] = sha(bundle.read_bytes())
        evidence["roundtrip"] = "PASS"
        (out/"manifest.json").write_text(json.dumps(evidence,indent=2)+"\n")
        print(stdout.decode().strip())
        print("ZLIB + BUNDLE | byte-exact restore | PASS")
if __name__=="__main__":
    main()
