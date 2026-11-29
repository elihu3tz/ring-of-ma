"""Create local-only exact byte fixtures from an authorized pinned checkout; no PYC execution."""
import argparse,base64,hashlib,importlib.util,json,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('checkout',type=Path);p.add_argument('output',type=Path);p.add_argument('--ref',required=True);a=p.parse_args();root=a.checkout.resolve();out=a.output;out.mkdir(parents=True,exist_ok=True)
manifest=json.loads((root/'DELTA/MA-PYC-EXPERIMENT-001/manifest.json').read_text());assert importlib.util.MAGIC_NUMBER.hex()==manifest['magic_hex']
def content(name):
 f=(root/name).resolve();assert f.is_relative_to(root);return f.read_bytes()
rows=[];lines=[]
for i,f in enumerate(manifest['files']):
 src,pyc=content(f['source']),content(f['bytecode']);assert len(pyc)>=16 and len(pyc)==f['bytes'];assert hashlib.sha256(src).hexdigest()==f['source_sha256'];assert hashlib.sha256(pyc).hexdigest()==f['pyc_sha256'];assert pyc[:4]==importlib.util.MAGIC_NUMBER;assert struct.unpack('<I',pyc[4:8])[0]==3;assert pyc[8:16]==importlib.util.source_hash(src)
 rows.append({**f,'source_b64':base64.b64encode(src).decode(),'bytecode_b64':base64.b64encode(pyc).decode()});(out/f'{i:02d}.src').write_bytes(src);(out/f'{i:02d}.pyc').write_bytes(pyc);lines.append('\t'.join([f'{i:02d}',f['source_sha256'],f['pyc_sha256'],str(f['bytes']),pyc[8:16].hex()]))
(out/'pairs.tsv').write_text('\n'.join(lines)+'\n');(out/'input.json').write_text(json.dumps({'ref':a.ref,'magic_hex':manifest['magic_hex'],'files':rows})+'\n');print(f'CPython header/source PASS={len(rows)}/{len(rows)} executed=0')
