"""Read-only synthetic Manchester/Git/GIF probe of pinned project artifacts."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "DELTA/MA-MARS-CORE-PACK-001/mars-core.pack"
GIF = ROOT / "DELTA/MA-MANCHESTER-GIT-GIF-001/hive.gif"

def checked(path, digest):
    data=path.read_bytes()
    assert hashlib.sha256(data).hexdigest()==digest, path
    return data

def gif_frames(data):
    assert data[:6] in (b"GIF87a",b"GIF89a")
    pos=13
    if data[10]&128: pos+=3*(1<<((data[10]&7)+1))
    frames=0
    def blocks(i):
        while i<len(data):
            n=data[i]; i+=1
            if n==0: return i
            i+=n
            assert i<=len(data)
        raise ValueError("unterminated GIF data")
    while pos<len(data):
        v=data[pos]; pos+=1
        if v==0x3b:
            assert pos==len(data)
            return frames
        if v==0x21:
            pos=blocks(pos+1)
        elif v==0x2c:
            flags=data[pos+8]; pos+=9
            if flags&128: pos+=3*(1<<((flags&7)+1))
            pos=blocks(pos+1); frames+=1
        else: raise ValueError("unknown GIF block")
    raise ValueError("missing GIF trailer")

def main():
    core=checked(PACK,"407ce8b33c515227dd20a32fb97a9367023f9e5fd4956ca2eaf4cdc5f6c0eb54")
    gif=checked(GIF,"2f1126b3262366cdbcf8423c6ded0f2073bec9c14c52fd6b98d607846f459b96")
    assert len(core)==2380 and core[:4]==b"PACK" and int.from_bytes(core[8:12],"big")==5
    cells=[(core[2*i],core[2*i+1],core[(2*i+2)%len(core)]) for i in range(1190)]
    assert all(c[2]==cells[(i+1)%len(cells)][0] for i,c in enumerate(cells))
    assert bytes(v for c in cells for v in c[:2])==core
    bits="".join(f"{v:08b}" for v in core)
    manchester="".join("10" if b=="1" else "01" for b in bits)
    pairs=[manchester[i:i+2] for i in range(0,len(manchester),2)]
    assert all(p in ("01","10") for p in pairs)
    restored="".join("1" if p=="10" else "0" for p in pairs)
    assert restored==bits and len(manchester)==38080
    assert gif_frames(gif)==24
    print(json.dumps({"status":"PASS","core_bytes":len(core),"cells":len(cells),
        "manchester_half_symbols":len(manchester),"gif_frames":24,
        "live_transport":None,"godot":None},separators=(",",":")))

if __name__=="__main__":
    main()
