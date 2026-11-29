"""Compare local Godot script with the C ABI, not a production FET observation."""
import ctypes as C
import json
import math
import os
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
C_FILE = ROOT.parent / "r-bus/scripts/NodeRuntime/libdyn.c"
if not C_FILE.exists():
    C_FILE = ROOT.parent.parent / "scripts/NodeRuntime/libdyn.c"
with tempfile.TemporaryDirectory() as temp:
    p = pathlib.Path(temp)
    env = dict(os.environ, XDG_DATA_HOME=str(p/"data"), XDG_CACHE_HOME=str(p/"cache"), XDG_CONFIG_HOME=str(p/"config"))
    so = p/"libdyn.so"
    subprocess.run(["cc","-std=c11","-O2","-fPIC","-shared",str(C_FILE),"-lm","-o",str(so)],check=True)
    lib=C.CDLL(str(so))
    lib.ma_dyn_split.argtypes=[C.c_double,C.POINTER(C.c_double)]
    lib.ma_dyn_split.restype=C.c_int
    result=subprocess.run(["godot","--headless","--script",str(ROOT/"honeycomb_probe.gd")],
                          env=env,check=True,text=True,capture_output=True)
    values=[json.loads(l.split(" ",1)[1]) for l in result.stdout.splitlines() if l.startswith("HONEYCOMB_SYNTHETIC ")]
    assert len(values)==4
    for v in values:
        out=(C.c_double*3)()
        assert lib.ma_dyn_split(v["volume"],out)==0
        assert math.isclose(out[0],v["godot_allocation"],rel_tol=1e-12,abs_tol=1e-12)
    print("PASS: four synthetic Godot calculations vs native C ABI. Not RCall/Godot .so.")
