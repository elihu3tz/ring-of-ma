import json,subprocess,tempfile, pathlib, os
P=pathlib.Path(__file__).parent
CACHE='.godot/editor/project_metadata.cfg'
def guard(status,root):
    if status=='failure':return 1,'CI=F'
    if status!='success':return 2,'CI=U'
    try:
        (root/CACHE).stat()
        return 0,'CI=T CACHE=T'
    except FileNotFoundError:pass
    except OSError:return 2,'CI=T CACHE=U INACCESSIBLE'
    r=subprocess.run(['git','check-ignore','-q','--',CACHE],cwd=root,capture_output=True)
    if r.returncode==0:return 0,'CI=T CACHE=U OPTIONAL=TRUE'
    if r.returncode==1:return 2,'CI=T CACHE=U NOT_IGNORED'
    return 2,'CI=T CACHE=U IGNORE_UNAVAILABLE'
rows=[]
with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp)
    for scenario in ['present','missing_ignored','missing_unignored','ignore_unavailable','inaccessible']:
        d=root/scenario;d.mkdir()
        if scenario!='ignore_unavailable':subprocess.run(['git','init','-q',str(d)],check=True)
        if scenario=='missing_ignored':(d/'.gitignore').write_text('.godot/\n')
        if scenario=='present':(d/CACHE).parent.mkdir(parents=True);(d/CACHE).write_text('cache')
        if scenario=='inaccessible':(d/'.godot').write_text('not a directory')
        for status in ['success','failure','cancelled','skipped','unknown']:
            code,reason=guard(status,d)
            expected=1 if status=='failure' else 2 if status!='success' else 0 if scenario in ('present','missing_ignored') else 2
            assert code==expected,(scenario,status,code,expected)
            rows.append({'required':status,'cache':scenario,'exit':code,'expected':expected,'reason':reason})
out={'schema':'ma/sparse-ci-guard/1','tests_passed':len(rows),'cases':rows,'native_zig':False,'note':'independent Python decision harness with real git check-ignore; not a live workflow test; no required failures suppressed'}
(P/'result.json').write_text(json.dumps(out,indent=2)+'\n')
print('PASS',len(rows),'cases')
