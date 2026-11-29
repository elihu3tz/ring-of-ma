"""Extract raw marshal payloads from previously verified local PYC fixtures; never execute them."""
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('verified_fixture',type=Path);p.add_argument('output',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
files=sorted(a.verified_fixture.glob('*.pyc'))
if len(files)!=16:raise ValueError('expected 16 verified PYC files')
for f in files:
 b=f.read_bytes()
 if len(b)<=16 or b[:8]!=bytes.fromhex('cb0d0d0a03000000'):raise ValueError(f'invalid CPython 3.12 checked-hash header: {f.name}')
 (a.output/(f.stem+'.marshal')).write_bytes(b[16:])
print('Prepared 16 raw marshal payloads; no code loaded or executed.')
