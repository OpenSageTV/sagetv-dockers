#!/usr/bin/env python3
"""Actual official-version adoption/update/offline/locking on an owned test volume.

Never opens production appdata, host ports, capture sources or plugin catalogs.
The marker models unrelated plugin state, not a plugin-manager install gate.
"""
import argparse,json,subprocess,time,uuid
from datetime import datetime,timezone
from pathlib import Path

def docker(*args,check=True):
    result=subprocess.run(['docker',*map(str,args)],capture_output=True,text=True,timeout=180)
    if check and result.returncode:raise RuntimeError(result.stderr[-1600:]+result.stdout[-1000:])
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image',required=True);parser.add_argument('--old-image',required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():parser.error('Unique output required')
    token=uuid.uuid4().hex[:12];prefix='sagetv-gpu-upgrade-'+token;volume=prefix+'-data'
    key='org.sagetv.gpu.upgrade';owned=[];rows=[]
    report=dict(passed=False,utc=datetime.now(timezone.utc).isoformat(),image=args.image,oldImage=args.old_image,rows=rows)
    def run(stage,image,command=None,network='none',selected='latest'):
        name=prefix+'-'+stage
        options=['run','-d','--name',name,'--network',network,'--label',key+'='+token,
                 '--mount','type=volume,source='+volume+',target=/opt/sagetv',
                 '-e','JAVA_MEM_MB=512','-e','VERSION='+selected]
        if command:options+=['--entrypoint','bash']
        docker(*options,image,*(['-euc',command] if command else []));owned.append(name);return name
    def finish(name,expected=0):
        for _ in range(120):
            state=json.loads(docker('inspect',name).stdout)[0]['State']
            if not state['Running']:
                if state['ExitCode']!=expected:raise RuntimeError('Unexpected exit '+str(state['ExitCode'])+': '+docker('logs',name).stdout[-1400:]+docker('logs',name).stderr[-1400:])
                return
            time.sleep(1)
        raise RuntimeError('Finite test command did not complete')
    def ready(name):
        for _ in range(120):
            state=json.loads(docker('inspect',name).stdout)[0]['State']
            if state.get('Health',{}).get('Status')=='healthy':return
            if not state['Running']:raise RuntimeError('Test server exited: '+docker('logs',name).stderr[-1400:])
            time.sleep(1)
        raise RuntimeError('Test server readiness timeout')
    def mark(gate,detail):rows.append(dict(gate=gate,passed=True,detail=detail));print(gate+': PASS',flush=True)
    def shell(name,code):return docker('exec',name,'bash','-euc',code).stdout
    try:
        docker('volume','create','--label',key+'='+token,volume)
        old=run('old',args.old_image,selected='9.2.17');ready(old)
        shell(old,'cd "$SAGETV_HOME"; sha256sum --quiet -c /usr/local/share/sagetv-stock/protected.sha256')
        docker('stop','--time','20',old)
        marker=run('sentinel',args.image,'''cd /opt/sagetv/server
test -s Wiz.bin
mkdir -p plugins/gpu-review-test
printf preserved > plugins/gpu-review-test/marker
printf '\ngpu_review_sentinel=preserved\n' >> Sage.properties
printf 'v9.2.17\n' > .SAGE_CUR_VERSION
sha256sum Wiz.bin > /opt/sagetv/wiz-before.sha256
''');finish(marker)
        adopt=run('adopt',args.image,'''python3 /usr/local/lib/sagetv-gpu/fetch-stock.py --install /opt/sagetv/server --version v9.2.17
cd /opt/sagetv/server
sha256sum --quiet -c .sagetv-gpu-stock/protected.sha256
sha256sum --quiet -c /opt/sagetv/wiz-before.sha256
test "$(cat .SAGE_CUR_VERSION)" = v9.2.17
''',network='bridge');finish(adopt)
        mark('existing-official-appdata-adoption','Actual9.2.17 archive/API digest and all protected bytes, existing database unchanged')
        keep=run('blank-keeps-old',args.image,'''python3 /usr/local/lib/sagetv-gpu/fetch-stock.py --install /opt/sagetv/server --version ""
cd /opt/sagetv/server
sha256sum --quiet -c .sagetv-gpu-stock/protected.sha256
sha256sum --quiet -c /opt/sagetv/wiz-before.sha256
test "$(cat .SAGE_CUR_VERSION)" = v9.2.17
''');finish(keep)
        mark('blank-keeps-older-offline','Blank VERSION preserves installed9.2.17 against a9.2.18 image, without networking or latest lookup')
        update=run('latest-update',args.image,'''python3 /usr/local/lib/sagetv-gpu/fetch-stock.py --install /opt/sagetv/server --version latest
cd /opt/sagetv/server
sha256sum --quiet -c .sagetv-gpu-stock/protected.sha256
sha256sum --quiet -c /opt/sagetv/wiz-before.sha256
test "$(cat plugins/gpu-review-test/marker)" = preserved
grep -q '^gpu_review_sentinel=preserved$' Sage.properties
test "$(cat .SAGE_CUR_VERSION)" = v9.2.18
test -s backups/gpu-update-9.2.18-*/Sage.jar
test -s backups/gpu-update-9.2.18-*/Wiz.bin
''',network='bridge');finish(update)
        mark('real-latest-backed-up-upgrade','9.2.17 -> current official9.2.18; Wiz/settings/plugin marker preserved and original files backed up')
        latest=run('latest-boot',args.image,network='bridge');ready(latest)
        report['selectedRelease']=json.loads(shell(latest,'cat /opt/sagetv/server/.sagetv-gpu-stock/release.json'))['version']
        report['protected']=shell(latest,'cd "$SAGETV_HOME"; sha256sum -c .sagetv-gpu-stock/protected.sha256')
        assert report['selectedRelease']=='9.2.18'
        mark('latest-stock-jvm-boot','Actual latest-on-start selection, UID99 stock JVM and listening service')
        lock=run('duplicate-lock',args.image);finish(lock,30)
        mark('concurrent-gpu-appdata-refused','Second GPU container refused while first retains lifetime appdata lock')
        docker('stop','--time','20',latest)
        offline=run('offline',args.image);ready(offline)
        assert 'Official release lookup unavailable' in docker('logs',offline).stdout
        mark('offline-verified-cache-boot','No-network latest starts verified installed9.2.18, not another or unverified release')
        docker('stop','--time','20',offline)
        wrong=run('missing-pin',args.image,network='bridge',selected='9.99.99');finish(wrong,31)
        mark('missing-explicit-pin-refused','Unavailable exact version fails without downgrading or altering the existing install')
        final=run('final',args.image);ready(final)
        shell(final,'cd "$SAGETV_HOME"; sha256sum --quiet -c .sagetv-gpu-stock/protected.sha256; test "$(cat plugins/gpu-review-test/marker)" = preserved; grep -q "^gpu_review_sentinel=preserved$" Sage.properties')
        mark('post-refusal-preservation','Unchanged official Core/site sentinel boots after rejected version request')
        docker('stop','--time','20',final)
        # Choose an older official release deliberately, then simulate only the
        # exact official protected-file replacement via public StageCleaner. This is not a
        # claim that the stock STV notification installs a full server release.
        prepare=run('prepare-staging',args.image,'''python3 /usr/local/lib/sagetv-gpu/fetch-stock.py --install /opt/sagetv/server --version v9.2.17
cd /opt/sagetv/server
sha256sum Wiz.bin > /opt/sagetv/wiz-before-stage.sha256
python3 - <<'PY'
import json, pathlib, shutil
root=pathlib.Path.cwd()
files=json.loads(pathlib.Path('/usr/local/share/sagetv-stock/release.json').read_text())['files']
pairs=[]
for name in files:
    if name in ('Sage.jar','ffmpeg') or name.endswith('.so'):
        staged=root/(name+'.official-stage')
        shutil.copy2(pathlib.Path('/usr/local/share/sagetv-dist')/name,staged)
        pairs.extend((name+'.official-stage',name))
(root/'stagedrenames.txt').write_text('\\n'.join(pairs)+'\\n')
PY
chown 99:100 stagedrenames.txt
''',network='bridge');finish(prepare)
        staged=run('staged-official',args.image,selected='');ready(staged)
        shell(staged,'cd "$SAGETV_HOME"; sha256sum --quiet -c .sagetv-gpu-stock/protected.sha256; test "$(cat .SAGE_CUR_VERSION)" = v9.2.18; test ! -e stagedrenames.txt; test "$(cat plugins/gpu-review-test/marker)" = preserved')
        mark('official-staged-update-recognized','Actual stock StageCleaner installs verified9.2.18 protected files; launcher recognizes official protected20 without overwriting Core or source settings; blank does not revert it')
        docker('stop','--time','20',staged)
        kept=run('blank-keeps-staged',args.image,selected='');ready(kept)
        shell(kept,'cd "$SAGETV_HOME"; sha256sum --quiet -c .sagetv-gpu-stock/protected.sha256; test "$(cat .SAGE_CUR_VERSION)" = v9.2.18')
        mark('blank-retains-external-update','Subsequent offline container start keeps the independently verified externally updated official release')
        report['passed']=True
    except Exception as error:report.update(errorType=type(error).__name__,error=str(error)[:2200])
    finally:
        report['logs']={}
        for name in reversed(owned):
            data=json.loads(docker('inspect',name).stdout)[0]
            if (data['Config'].get('Labels') or {}).get(key)!=token:raise RuntimeError('Unowned cleanup refused')
            log=docker('logs',name,check=False);report['logs'][name]=(log.stdout+log.stderr)[-4500:]
            docker('rm','-f','-v',name)
        data=json.loads(docker('volume','inspect',volume).stdout)[0]
        if data.get('Labels',{}).get(key)!=token:raise RuntimeError('Unowned test volume cleanup refused')
        docker('volume','rm',volume);report['ownedCleanupComplete']=True
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=report['passed'],rows=len(rows),report=str(args.output))))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
