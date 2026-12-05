#!/usr/bin/env python3
"""Isolated real stock runtime/hooks/discovery/negative tests; no GPU claim.

Only deletes resources carrying this run's exact ownership label. No plugin
registrations, external server controls, host networking or recording inputs.
"""
import argparse,json,socket,subprocess,time,uuid
from datetime import datetime,timezone
from pathlib import Path

def docker(*args,check=True):
    result=subprocess.run(['docker',*map(str,args)],capture_output=True,text=True,timeout=150)
    if check and result.returncode:raise RuntimeError('Docker command failed: '+result.stderr[-1200:])
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--image',required=True)
    p.add_argument('--runner-container',help='Existing Docker test runner to attach to this owned network')
    p.add_argument('--version',default=json.loads((Path(__file__).resolve().parents[1]/'stock-release.json').read_text())['version'],
                   help='Exact deterministic test release; latest explicitly tests discovery')
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Choose a unique report path')
    run='sagetv-gpu-test-'+uuid.uuid4().hex[:12];label='org.sagetv.gpu.test';rows=[];attached=False
    name=run;volume=run+'-data';network=run+'-net'
    report=dict(passed=False,utc=datetime.now(timezone.utc).isoformat(),image=a.image,
                scope='Isolated no-GPU stock runtime, not actual manager or hardware playback',rows=rows)
    def mark(key,detail):rows.append(dict(gate=key,passed=True,detail=detail));print(key+': PASS',flush=True)
    def shell(script,user=None):
        return docker('exec',*(['--user',user] if user else []),name,'bash','-euc',script).stdout
    def healthy():
        for _ in range(120):
            state=json.loads(docker('inspect',name).stdout)[0]['State']
            if state.get('Health',{}).get('Status')=='healthy' and docker(
                'exec',name,'bash','-c','exec 3<>/dev/tcp/127.0.0.1/42024',check=False).returncode==0:return
            if not state['Running']:raise RuntimeError('Stock server exited before readiness')
            time.sleep(1)
        raise RuntimeError('Stock health timeout')
    def remove(kind,target):
        inspected=docker(kind,'inspect',target,check=False)
        if inspected.returncode:return
        data=json.loads(inspected.stdout)[0]
        labels=(data.get('Config',{}).get('Labels') if kind=='container' else data.get('Labels')) or {}
        if labels.get(label)!=run:raise RuntimeError('Refuse cleanup of unowned '+target)
        docker(kind,'rm',*(['-f','-v'] if kind=='container' else []),target)
    try:
        metadata=json.loads(docker('image','inspect',a.image).stdout)[0]
        if metadata['Config']['Labels'].get('org.sagetv.core.flavor')!='stock':raise RuntimeError('Expected labelled stock image')
        report['imageId']=metadata['Id']
        docker('network','create','--label',label+'='+run,network)
        docker('volume','create','--label',label+'='+run,volume)
        ports=[] if a.runner_container else ['-p','127.0.0.1::42024','-p','127.0.0.1::7818','-p','127.0.0.1::31099','-p','127.0.0.1::31100/udp']
        docker('run','-d','--name',name,'--network',network,'--label',label+'='+run,
               '--mount','type=volume,source='+volume+',target=/opt/sagetv','-e','JAVA_MEM_MB=512',
               '-e','VERSION='+a.version,*ports,a.image)
        if a.runner_container:docker('network','connect',network,a.runner_container);attached=True
        healthy();mark('no-gpu-boot','No GPU mapping/runtime, no add-on or capture setup')
        checks=shell('cd "$SAGETV_HOME"; sha256sum -c .sagetv-gpu-stock/protected.sha256; ./ffmpeg -version >/dev/null; command -v ifconfig')
        count=checks.count(': OK');assert count>=3;report['protectedFiles']=count
        shell('test "$(stat -c %u /proc/$(cat /tmp/sagetv.pid))" = 99; test ! -e /usr/bin/ffmpeg; test ! -d /usr/local/share/sagetv-options')
        mark('stock-nonroot',f'{count} original protected files; original ffmpeg executes; UID99')
        shell('''cd "$SAGETV_HOME"
./ffmpeg -y -f rawvideo -pix_fmt yuv420p -s 320x240 -r 25 -i /dev/zero -t 1 -an -vcodec mpeg2video -f mpegts /tmp/stock-cpu.ts >/tmp/stock-cpu.log 2>&1
test "$(stat -c %s /tmp/stock-cpu.ts)" -gt 1000
./ffmpeg -i /tmp/stock-cpu.ts -an -f null /dev/null >>/tmp/stock-cpu.log 2>&1
''',user='99:100')
        mark('stock-software-transcode','Unchanged original FFmpeg actually encodes and decodes a generated MPEG-TS fixture')
        if a.runner_container:host=name;mapping={x:x for x in (42024,7818,31099,31100)}
        else:
            host='127.0.0.1';state=json.loads(docker('inspect',name).stdout)[0]['NetworkSettings']['Ports']
            mapping={x:int(state[str(x)+('/udp' if x==31100 else '/tcp')][0]['HostPort']) for x in (42024,7818,31099,31100)}
        for port in (42024,7818,31099):
            with socket.create_connection((host,mapping[port]),timeout=5):pass
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as udp:
            udp.settimeout(5);packet=bytearray(32);packet[:4]=b'STV\x01'
            udp.sendto(packet,(host,mapping[31100]));reply,_=udp.recvfrom(512)
            assert len(reply)==15 and reply[:4]==b'STV\x02' and int.from_bytes(reply[13:15],'big')==31099
        mark('tcp-discovery','42024/7818/31099 and real STV UDP discovery reply')
        previous_pid=shell('cat /tmp/sagetv.pid').strip()
        shell('''cd "$SAGETV_HOME"
mkdir -p plugins/gpu-contract-test
printf keep > plugins/gpu-contract-test/marker
printf obsolete > plugins/gpu-contract-test/old
printf upgraded > plugins/gpu-contract-test/incoming
printf '%s\n' plugins/gpu-contract-test/old > stageddeletes.txt
printf '%s\n' plugins/gpu-contract-test/incoming plugins/gpu-contract-test/updated > stagedrenames.txt
printf '#!/bin/sh\nprintf hook > plugins/gpu-contract-test/hook\n' > presage99gpucontract
chmod 0755 presage99gpucontract
touch restart restartsvc
kill -TERM "$(cat /tmp/sagetv.pid)"
''',user='99:100')
        for _ in range(60):
            if shell('cat /tmp/sagetv.pid').strip()!=previous_pid:break
            time.sleep(1)
        else:raise RuntimeError('Requested JVM restart did not produce a new PID')
        healthy()
        shell('''cd "$SAGETV_HOME"
test "$(cat plugins/gpu-contract-test/marker)" = keep
test "$(cat plugins/gpu-contract-test/updated)" = upgraded
test "$(cat plugins/gpu-contract-test/hook)" = hook
for path in plugins/gpu-contract-test/old plugins/gpu-contract-test/incoming stageddeletes.txt stagedrenames.txt restart restartsvc; do test ! -e "$path"; done
sha256sum --quiet -c .sagetv-gpu-stock/protected.sha256''')
        mark('stagecleaner-restart-hooks','Actual official cleaner and presage hook; synthetic marker request, not plugin install')
        docker('restart','--time','20',name);healthy()
        shell('test "$(cat "$SAGETV_HOME/plugins/gpu-contract-test/marker")" = keep')
        mark('container-restart','Persistent sentinel retained; stock boot healthy')
        docker('stop','--time','20',name)
        stopped=json.loads(docker('inspect',name).stdout)[0]['State'];assert stopped['ExitCode']==0
        mark('graceful-stop','Tini/supervisor stop returns0, no forced SIGKILL')
        # Deliberately change only this fresh throwaway test volume.
        docker('run','--rm','--network','none','--entrypoint','bash','--mount',
               'type=volume,source='+volume+',target=/opt/sagetv',a.image,'-euc',
               'printf mismatch >> /opt/sagetv/server/Sage.jar')
        docker('start',name)
        for _ in range(30):
            state=json.loads(docker('inspect',name).stdout)[0]['State']
            if not state['Running']:break
            time.sleep(1)
        assert state['ExitCode']==31
        mark('mismatch-refused','Changed test-volume Core refused without overwrite')
        report['passed']=True
    except Exception as error:report.update(errorType=type(error).__name__,error=str(error)[:1400])
    finally:
        a.output.parent.mkdir(parents=True,exist_ok=True)
        logs=docker('logs',name,check=False)
        a.output.with_suffix('.log').write_text(logs.stdout+logs.stderr,encoding='utf-8')
        try:
            remove('container',name)
            if attached:docker('network','disconnect',network,a.runner_container)
            remove('network',network);remove('volume',volume)
            report['ownedCleanupComplete']=True
        except Exception as error:report.update(passed=False,cleanupError=str(error))
        a.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=report['passed'],rows=len(rows),report=str(a.output))))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
