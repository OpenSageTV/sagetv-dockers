#!/usr/bin/env python3
"""Disposable PNG ABI and synthetic numeric GPU-group gates; not GPU playback."""
import argparse,json,subprocess,tempfile,time,uuid
from pathlib import Path
def command(*args,check=True):
    result=subprocess.run(['docker',*map(str,args)],capture_output=True,text=True,timeout=120)
    if check and result.returncode:raise RuntimeError('Diagnostic command exit '+str(result.returncode)+': '+result.stderr[-1600:]+result.stdout[-800:])
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--production',required=True)
    p.add_argument('--debug',required=True,help='Image whose actual stock library/OS is tested')
    p.add_argument('--compiler-image',help='Optional existing toolchain image; compiler never enters production')
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Unique output required')
    token=uuid.uuid4().hex[:12];label='org.sagetv.gpu.native';owned=[]
    report=dict(passed=False,scope='PNG native decode and synthetic mapped-group handling; not a GPU or STV matrix')
    try:
        name='sagetv-gpu-png-'+token
        # Explicit command on the created container instead of modifying image/Core.
        command('create','--name',name,'--label',label+'='+token,'--network','none',
                '--ulimit','core=0','--entrypoint','sleep',a.debug,'300');owned.append(name)
        command('cp',Path(__file__).with_name('png-probe.c'),name+':/tmp/png-probe.c')
        command('start',name)
        compiler=name
        if a.compiler_image:
            compiler='sagetv-gpu-compiler-'+token
            command('create','--name',compiler,'--label',label+'='+token,'--network','none',
                    '--entrypoint','sleep',a.compiler_image,'300');owned.append(compiler)
            command('cp',Path(__file__).with_name('png-probe.c'),compiler+':/tmp/png-probe.c')
            command('start',compiler)
        command('exec',compiler,'gcc','-o','/tmp/png-probe','/tmp/png-probe.c','-ldl')
        if a.compiler_image:
            with tempfile.TemporaryDirectory(prefix='sagetv-png-probe-') as tmp:
                binary=Path(tmp)/'png-probe';command('cp',compiler+':/tmp/png-probe',binary)
                command('cp',binary,name+':/tmp/png-probe')
        base='/usr/local/share/sagetv-dist';png=base+'/STVs/SageTV7/Themes/Standard/BlackBGFillSquare.png'
        negative=command('exec','-e','LD_LIBRARY_PATH='+base,name,'/tmp/png-probe',base+'/libImageLoader.so',png,check=False)
        if negative.returncode not in (6,134):raise RuntimeError('Expected isolated PNG conflict not reproduced: '+str(negative.returncode))
        positive=command('exec','-e','LD_LIBRARY_PATH='+base,'-e','LD_PRELOAD='+base+'/libImageLoader.so',
                         name,'/tmp/png-probe',base+'/libImageLoader.so',png)
        report['png']=dict(negativeExit=negative.returncode,positiveExit=positive.returncode,positive=positive.stdout.strip())
        command('exec',name,'bash','-ec','cd /usr/local/share/sagetv-dist; sha256sum --quiet -c /usr/local/share/sagetv-stock/protected.sha256')
        group='sagetv-gpu-group-'+token
        command('create','--name',group,'--label',label+'='+token,'--network','none','--entrypoint','/usr/bin/tini',
                '-e','JAVA_MEM_MB=512',a.production,'--','bash','-euc',
                'mkdir -p /dev/dri; mknod /dev/dri/renderD128 c 1 3; chown 0:65432 /dev/dri/renderD128; chmod 660 /dev/dri/renderD128; exec /usr/local/bin/sagetv-gpu-entrypoint')
        owned.append(group);command('start',group)
        for _ in range(100):
            state=json.loads(command('inspect',group).stdout)[0]['State']
            if state.get('Health',{}).get('Status')=='healthy':break
            if not state['Running']:raise RuntimeError('Synthetic group server exited')
            time.sleep(1)
        else:raise RuntimeError('Synthetic group startup timeout')
        report['syntheticGroupDiagnostics']=command('exec',group,'bash','-euc',
                'pid=$(cat /tmp/sagetv.pid); id sagetv; stat -c "Java UID: %u" /proc/$pid; grep "^Groups:" /proc/$pid/status; ls -l /dev/dri/renderD128').stdout
        command('exec',group,'bash','-euc',
                'pid=$(cat /tmp/sagetv.pid); test "$(stat -c %u /proc/$pid)" = 99; grep "^Groups:" /proc/$pid/status | grep -qw 65432')
        report['accessPredicateWritable']=command('exec',group,'gosu','sagetv','test','-w','/dev/dri/renderD128',check=False).returncode==0
        command('exec',group,'gosu','sagetv','bash','-ec',': > /dev/dri/renderD128')
        report['actualSyntheticDeviceOpen']=True
        report['syntheticGroup']=dict(gid=65432,javaUid=99,supplementaryGroupRetained=True,realGpu=False)
        report['passed']=True
    except Exception as error:report.update(errorType=type(error).__name__,error=str(error)[:1800])
    finally:
        for name in owned:
            data=json.loads(command('inspect',name).stdout)[0]
            if (data['Config'].get('Labels') or {}).get(label)!=token:raise RuntimeError('Unowned cleanup target')
            command('rm','-f','-v',name)
        report['ownedCleanupComplete']=True
        a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report));return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
