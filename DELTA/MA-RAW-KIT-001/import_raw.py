from pathlib import Path
import hashlib,json,sys,zipfile,subprocess
archive=Path(sys.argv[1]).resolve()
root=Path(sys.argv[2]).resolve()
kit=root/'kit'/'elihu3tz'
kit.mkdir(parents=True,exist_ok=True)
names=('tail.pack','tail.idx','tail.rev')
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    inventory=json.loads(z.read('inventory.json'))['files']
    for n in names:
        b=z.read(n)
        assert len(b)==inventory[n]['bytes']
        assert hashlib.sha256(b).hexdigest()==inventory[n]['sha256']
        (kit/n).write_bytes(b)
subprocess.run(['git','verify-pack',str(kit/'tail.idx')],check=True)
print('CWD='+str(kit))
print('RAW_IMPORT=T; PACK_VERIFY=T; EXEC_PAYLOAD=U')
