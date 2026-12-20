#!/usr/bin/env python3
"""Plugin-independent finite GPU smoke tests; never touches SageTV appdata."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time

VERSION='1.1.4'
ENGINE=Path('/opt/sagetv-gpu-check/engine/bin/ffmpeg')
VENDORS={'0x8086':'intel','0x1002':'amd','0x10de':'nvidia'}
STATUSES=('PASS','FAIL','UNSUPPORTED','NOT_TESTED')

def run(argv,timeout=35,env=None):
    start=time.monotonic()
    try:
        result=subprocess.run([str(x) for x in argv],stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE,text=True,errors='replace',
                              timeout=timeout,env=env)
        return dict(code=result.returncode,seconds=round(time.monotonic()-start,3),
                    out=result.stdout[-262144:],err=result.stderr[-4000:])
    except subprocess.TimeoutExpired as error:
        # A timeout does not prove zero frames. Keep the engine's real partial
        # progress/driver diagnostics while preserving the failed bounded exit.
        # TimeoutExpired may carry bytes even when run(text=True) was used.
        def tail(value,limit):
            return (value.decode(errors='replace') if isinstance(value,bytes) else value or '')[-limit:]
        return dict(code=124,seconds=round(time.monotonic()-start,3),
                    out=tail(error.stdout,262144),
                    err=tail(error.stderr,3920)+'\nBounded test timeout; child killed/reaped')
    except OSError as error:
        return dict(code=127,seconds=round(time.monotonic()-start,3),out='',err=str(error))

def engine_env(engine):
    env=os.environ.copy();env.pop('LD_PRELOAD',None)
    # Keep private diagnostic dependencies out of SageTV's environment.
    private=engine.parent.parent/'lib'
    if engine==ENGINE and private.is_dir():
        env['LD_LIBRARY_PATH']=str(private)+(':'+env['LD_LIBRARY_PATH'] if env.get('LD_LIBRARY_PATH') else '')
    return env

def feature_names(text):
    return set(re.findall(r'^\s*[A-Z.]{6}\s+(\S+)\s',text,re.M))

def filter_names(text):
    return set(re.findall(r'^\s*[A-Z.|]{2,3}\s+(\S+)\s',text,re.M))

def wsl_d3d12(devroot=Path('/dev'),release=None,environment=None):
    """Never apply Windows driver policy to an ordinary Linux/Unraid node."""
    environment=os.environ if environment is None else environment
    if release is None:
        try:release=Path('/proc/sys/kernel/osrelease').read_text()
        except OSError:return False
    try:dxg=stat.S_ISCHR((devroot/'dxg').stat().st_mode)
    except OSError:dxg=False
    return ('microsoft' in release.lower() and 'wsl2' in release.lower() and dxg
            and environment.get('LIBVA_DRIVER_NAME','')=='d3d12')


def discover(devroot=Path('/dev'),sysroot=Path('/sys'),executor=run):
    devices=[]
    d3d12=wsl_d3d12(devroot)
    nodes=set((devroot/'dri').glob('renderD*'))
    if d3d12:nodes.update((devroot/'dri').glob('card[0-9]*'))
    for node in sorted(nodes):
        vendor='unknown';pci='';driver=''
        base=sysroot/'class/drm'/node.name/'device'
        try:vendor=VENDORS.get((base/'vendor').read_text().strip().lower(),'unknown')
        except OSError:pass
        try:pci=base.resolve().name;driver=(base/'driver').resolve(strict=True).name
        except OSError:pass
        item=dict(id=str(node),vendor=vendor,pci=pci,driver=driver,kind='wsl-d3d12' if d3d12 else 'drm')
        if d3d12:
            item.update(requestedAdapter=os.environ.get('MESA_D3D12_DEFAULT_ADAPTER_NAME',''),
                        note='Explicit WSL D3D12 node; adapter request is not PCI/vendor identification')
        try:
            info=node.stat();item.update(uid=info.st_uid,gid=info.st_gid,mode=oct(stat.S_IMODE(info.st_mode)))
            if not stat.S_ISCHR(info.st_mode):raise OSError('Not a character device')
            fd=os.open(node,os.O_RDWR|os.O_NONBLOCK);os.close(fd);item['access']='PASS'
        except OSError as error:item.update(access='FAIL',accessError=str(error))
        devices.append(item)
    smi=shutil.which('nvidia-smi')
    if smi:
        result=executor([smi,'--query-gpu=uuid,name,driver_version','--format=csv,noheader,nounits'],timeout=10)
        if result['code']==0:
            for line in result['out'].splitlines():
                fields=[x.strip() for x in line.split(',',2)]
                if len(fields)==3 and re.fullmatch(r'GPU-[A-Fa-f0-9-]+',fields[0]):
                    devices.append(dict(id=fields[0],vendor='nvidia',model=fields[1],driver=fields[2],kind='nvidia',
                                        access='NOT_TESTED',note='nvidia-smi is inventory, not encoder proof'))
        else:devices.append(dict(id='nvidia-runtime',vendor='nvidia',kind='nvidia',access='FAIL',accessError=result['err']))
    elif list(devroot.glob('nvidia[0-9]*')):
        devices.append(dict(id='nvidia-runtime',vendor='nvidia',kind='nvidia',access='FAIL',
                            accessError='NVIDIA nodes exposed without nvidia-smi/utility runtime; cannot select/identify GPU safely'))
    return devices

def operations(device,encoders,filters):
    """Each recipe forces the specified hardware path; no automatic CPU fallback."""
    vendor=device['vendor'];node=device['id'];recipes=[]
    backends=[]
    if device.get('kind')=='wsl-d3d12':backends.append('vaapi')
    else:
        if vendor in ('intel','amd'):backends.append('vaapi')
        if vendor=='intel':backends.append('qsv')
        if vendor=='nvidia' and node.startswith('GPU-'):backends.append('cuda')
    for backend in backends:
        if backend=='vaapi':
            init=['-init_hw_device','vaapi=gpu:'+node,'-filter_hw_device','gpu'];upload='format=nv12,hwupload'
            download='hwdownload,format=nv12';enc='h264_vaapi'
            scale='scale_vaapi=w=320:h=180';deinterlace='deinterlace_vaapi'
            hardware=['-hwaccel','vaapi','-hwaccel_device','gpu','-hwaccel_output_format','vaapi']
        elif backend=='qsv':
            init=['-init_hw_device','vaapi=va:'+node,'-init_hw_device','qsv=gpu@va','-filter_hw_device','gpu']
            upload='format=nv12,hwupload=extra_hw_frames=32';download='hwdownload,format=nv12';enc='h264_qsv'
            scale='scale_qsv=w=320:h=180';deinterlace='vpp_qsv=deinterlace=bob'
            hardware=['-hwaccel','qsv','-hwaccel_device','gpu','-hwaccel_output_format','qsv']
        else:
            # CUDA_VISIBLE_DEVICES narrows this UUID to logical device zero.
            init=['-init_hw_device','cuda=gpu:0','-filter_hw_device','gpu'];upload='format=nv12,hwupload_cuda'
            download='hwdownload,format=nv12';enc='h264_nvenc'
            scale='scale_cuda=w=320:h=180';deinterlace='yadif_cuda=mode=send_frame:parity=tff:deint=all'
            hardware=['-hwaccel','cuda','-hwaccel_device','gpu','-hwaccel_output_format','cuda']
        for codec in ('h264','hevc','av1'):
            selected=codec+('_nvenc' if backend=='cuda' else '_'+backend)
            recipes.append(dict(name=backend+'-encode-'+codec,encoder=selected,init=init,input='progressive',
                                input_options=[],vf=upload,filters=upload.split(',')[-1].split('=')[0:1]))
        for codec in ('mpeg2','h264','hevc'):
            recipes.append(dict(name=backend+'-decode-'+codec,encoder='rawvideo',init=init,input=codec,
                                input_options=hardware,vf=download,raw=True,filters=['hwdownload']))
        recipes.append(dict(name=backend+'-scale',encoder=enc,init=init,input='progressive',input_options=[],
                            vf=upload+','+scale,filters=[scale.split('=')[0]]))
        recipes.append(dict(name=backend+'-deinterlace',encoder=enc,init=init,input='interlaced',input_options=[],
                            vf=upload+','+deinterlace,filters=[deinterlace.split('=')[0]]))
        recipes.append(dict(name=backend+'-decode-scale-encode',encoder=enc,init=init,input='h264',input_options=hardware,
                            vf=scale,filters=[scale.split('=')[0]]))
        recipes.append(dict(name=backend+'-decode-encode-no-filter',encoder=enc,init=init,input='h264',input_options=hardware,
                            vf='null',filters=['null']))
        recipes.append(dict(name=backend+'-decode-deinterlace-encode',encoder=enc,init=init,input='mpeg2',input_options=hardware,
                            vf=deinterlace+','+scale,filters=[deinterlace.split('=')[0],scale.split('=')[0]]))
        if backend=='cuda':
            recipes.append(dict(name='cuda-deinterlace-bwdif',encoder=enc,init=init,input='interlaced',input_options=[],
                                vf=upload+',bwdif_cuda=mode=send_frame:parity=tff:deint=all',filters=['bwdif_cuda']))
            recipes.append(dict(name='cuda-decode-bwdif-encode',encoder=enc,init=init,input='mpeg2',input_options=hardware,
                                vf='bwdif_cuda=mode=send_frame:parity=tff:deint=all,'+scale,filters=['bwdif_cuda','scale_cuda']))
        for software_filter in ('yadif','bwdif'):
            vf=software_filter+'=mode=send_frame:parity=tff:deint=all,'+upload
            recipes.append(dict(name=backend+'-software-'+software_filter+'-hardware-encode',encoder=enc,init=init,
                                input='mpeg2',input_options=[],vf=vf,filters=[software_filter,upload.split(',')[-1].split('=')[0]],
                                decodeFilter='Software',encode='Hardware'))
    for recipe in recipes:
        if device.get('kind')=='wsl-d3d12' and recipe['encoder'] in ('h264_vaapi','hevc_vaapi'):
            # Independently qualified WSL Mesa/NVIDIA reference-picture guard.
            # Native Linux VAAPI/QSV/NVENC recipes retain their original options.
            recipe['output_options']=['-bf','0','-refs','1','-g','30']
        missing=[]
        if recipe['encoder'] not in encoders:missing.append(recipe['encoder'])
        missing.extend(x for x in recipe['filters'] if x not in filters)
        recipe['missing']=missing
    return recipes

def run_pipeline(engine,env,recipe,fixtures,directory,execute=run):
    name=recipe['name'];result=dict(name=name,status='NOT_TESTED')
    for key in ('decodeFilter','encode'):
        if key in recipe:result[key]=recipe[key]
    if recipe['missing']:
        result.update(status='UNSUPPORTED',reason='Not built into diagnostic engine: '+', '.join(recipe['missing']));return result
    source=fixtures.get(recipe['input'])
    if not source or not source.is_file():
        result['reason']='Required synthetic fixture generation failed';return result
    raw=recipe.get('raw',False);output=directory/(name+('.raw' if raw else '.mkv'))
    argv=[engine,'-hide_banner','-nostdin','-v','error','-xerror','-y',*recipe['init'],*recipe['input_options'],
          '-i',source,'-an','-vf',recipe['vf'],'-frames:v','30','-c:v',recipe['encoder']]
    if not raw:argv+=['-b:v','1000k',*recipe.get('output_options',[])]
    argv+=['-threads','1','-progress','pipe:1','-f','rawvideo' if raw else 'matroska',output]
    tested=execute(argv,env=env);result.update(command=[str(x) for x in argv],seconds=tested['seconds'])
    frames=[int(x) for x in re.findall(r'^frame=(\d+)\s*$',tested['out'],re.M)]
    result['frames']=max(frames,default=0)
    if tested['code']!=0 or result['frames']<30 or not output.is_file() or output.stat().st_size==0:
        # Only explicit codec-capability rejection is UNSUPPORTED. Missing
        # libraries, permissions, device/session initialization remain FAIL.
        unsupported=(tested['code']>0 and tested['code']!=124 and any(message in tested['err'].lower() for message in (
                     'codec not supported',"provided device doesn't support required nvenc features",
                     'no support for codec','no usable decoding profile','no usable encoding profile',
                     'no usable encoding entrypoint found for profile')))
        result.update(status='FAIL',reason='Hardware pipeline failed or produced fewer than30 frames',
                      exitCode=tested['code'],diagnostics=tested['err'])
        if unsupported:result.update(status='UNSUPPORTED',reason='Hardware/driver explicitly rejects requested codec profile/features')
        return result
    if raw:
        # Hardware decoder + explicit hwdownload/rawvideo, not another decoder.
        result.update(status='PASS',verification='30 hardware-decoded frames downloaded to CPU raw output')
    else:
        verify=execute([engine,'-hide_banner','-nostdin','-v','error','-xerror','-err_detect','explode','-i',output,'-an','-frames:v','30',
                        '-threads','1','-progress','pipe:1','-f','null','-'],env=env)
        decoded=[int(x) for x in re.findall(r'^frame=(\d+)\s*$',verify['out'],re.M)]
        result.update(status='PASS' if verify['code']==0 and max(decoded,default=0)>=30 else 'FAIL',
                      decodedFrames=max(decoded,default=0),verification='Independent software decode of produced video',
                      decodeDiagnostics=verify['err'])
    return result

def fixtures(engine,env,directory):
    sources={};records=[]
    for name in ('progressive','interlaced','mpeg2','h264','hevc'):
        target=directory/(name+'.mkv');codec='mpeg2video' if name=='mpeg2' else 'ffv1' if name in ('progressive','interlaced') else 'libx265' if name=='hevc' else 'libx264'
        interlaced=name in ('interlaced','mpeg2')
        argv=[engine,'-hide_banner','-nostdin','-v','error','-y','-f','lavfi','-i','testsrc2=size=640x360:rate=30',
              # Temporal GPU filters can retain startup/reference fields.
              # Supply headroom; every output still must emit/decode30 frames.
              '-t','3' if interlaced else '1','-an']
        if interlaced:
            argv[argv.index('testsrc2=size=640x360:rate=30')]='testsrc2=size=640x360:rate=60'
            argv+=['-vf','tinterlace=mode=interleave_top']
        argv+=['-c:v',codec,'-threads','1']
        if codec=='mpeg2video':argv+=['-flags','+ilme+ildct','-top','1']
        if codec=='libx264':argv+=['-preset','ultrafast']
        if codec=='libx265':argv+=['-preset','ultrafast','-x265-params','pools=1:frame-threads=1:log-level=error','-pix_fmt','yuv420p']
        argv+=[target];result=run(argv,env=env)
        records.append(dict(name=name,status='PASS' if result['code']==0 else 'FAIL',diagnostics=result['err']))
        if result['code']==0:sources[name]=target
    return sources,records

def exit_code(report):
    rows=report['tests']
    if any(x['status']=='FAIL' for x in rows):return 1
    if not any(x['status']=='PASS' and x.get('pipeline') for x in rows):return 2
    return 0

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory',action='store_true',help='No encode/decode workload')
    parser.add_argument('--json',action='store_true',help='JSON to stdout (redirect outside appdata if desired)')
    parser.add_argument('--vendor',choices=('intel','amd','nvidia'))
    parser.add_argument('--device',help='Exact discovered render node or NVIDIA UUID')
    parser.add_argument('--engine',type=Path,default=ENGINE,help='Explicit diagnostic FFmpeg, never auto-selects SageTV stock FFmpeg')
    args=parser.parse_args(argv)
    if sys.platform!='linux':parser.error('Run inside the Linux container; host-side unit tests remain portable')
    if os.geteuid()==0:
        import pwd
        try:account=pwd.getpwnam('sagetv')
        except KeyError:account=None
        if account:
            os.initgroups(account.pw_name,account.pw_gid);os.setgid(account.pw_gid);os.setuid(account.pw_uid)
    report=dict(tool='sagetv-gpu-check',version=VERSION,utc=datetime.now(timezone.utc).isoformat(),
                uid=os.geteuid(),gids=os.getgroups(),engine=str(args.engine),
                scope='Diagnostic-engine synthetic smoke tests; not plugin/client or runtime-bitrate certification',
                devices=discover(),tests=[])
    selected=[x for x in report['devices'] if (not args.vendor or x['vendor']==args.vendor) and
              (not args.device or x['id']==args.device)]
    tests=report['tests']
    for vendor,key in (('intel','SAGETV_INTEL_GPU_DEVICE'),('amd','SAGETV_AMD_GPU_DEVICE')):
        expected=os.environ.get(key,'').strip()
        if expected and not any(x['id']==expected and x['vendor']==vendor for x in report['devices']):
            tests.append(dict(name='configured-'+vendor+'-device',status='FAIL',device=expected,
                              reason='Expected vendor/node not exposed; template variable does not create a Docker Device mapping'))
    if args.device and not selected:tests.append(dict(name='selected-device',status='FAIL',reason='Requested device not discovered'))
    for device in selected:
        if device['kind']=='drm' and device['vendor']=='nvidia':
            tests.append(dict(name='optional-nvidia-drm',device=device['id'],status='NOT_TESTED',
                              reason='CUDA/NVENC uses the NVIDIA UUID/runtime, not this optional DRM node'));continue
        tests.append(dict(name='device-access',device=device['id'],status=device['access'],reason=device.get('accessError',device.get('note','Opened read/write non-root'))))
    if not selected and not args.device:tests.append(dict(name='hardware',status='NOT_TESTED',reason='No matching GPU exposed'))
    if not args.inventory and selected:
        if not args.engine.is_file():tests.append(dict(name='diagnostic-engine',status='NOT_TESTED',reason='Private diagnostic engine missing; no stock or plugin fallback'))
        else:
            env=engine_env(args.engine)
            for flag,key in (('-version','build'),('-encoders','encoders'),('-filters','filters')):
                value=run([args.engine,'-hide_banner',flag],env=env)
                report[key]=value['out']
                if value['code']!=0:tests.append(dict(name='engine'+flag,status='FAIL',diagnostics=value['err']))
            encoders=feature_names(report.get('encoders',''));filters=filter_names(report.get('filters',''))
            with tempfile.TemporaryDirectory(prefix='sagetv-gpu-check-') as tmp:
                directory=Path(tmp)
                # docker exec starts as root before dropping uid. Do not leave
                # Mesa trying to write the inherited /root/.cache directory.
                cache=directory/'cache';cache.mkdir(mode=0o700)
                env['XDG_CACHE_HOME']=str(cache)
                sources,report['fixtures']=fixtures(args.engine,env,directory)
                for device in selected:
                    if device['kind']=='drm' and device['vendor']=='nvidia':continue
                    if device['access']=='FAIL' or (device['vendor']=='unknown' and device['kind']!='wsl-d3d12'):
                        tests.append(dict(name='hardware-pipelines',device=device['id'],status='NOT_TESTED',reason='Device access/vendor identification required'));continue
                    local=env.copy()
                    if device['kind']=='nvidia':local['CUDA_VISIBLE_DEVICES']=device['id']
                    for recipe in operations(device,encoders,filters):
                        row=run_pipeline(args.engine,local,recipe,sources,directory);row.update(device=device['id'],pipeline=True);tests.append(row)
                    tests.append(dict(name='active-encoder-bitrate-change',device=device['id'],status='NOT_TESTED',
                                      reason='Ordinary CLI has no runtime control channel; use separately qualified plugin test with external packet-rate/identity/continuity checks'))
    report['exitCode']=exit_code(report)
    if args.json:print(json.dumps(report,indent=2))
    else:
        print('sagetv-gpu-check '+VERSION+' | UID '+str(report['uid'])+' | '+report['scope'])
        for row in tests:print(row['status'].ljust(12)+row['name']+' '+row.get('device','')+' '+row.get('reason',row.get('verification','')))
        print('Exit '+str(report['exitCode'])+'; no SageTV files changed')
    return report['exitCode']

if __name__=='__main__':raise SystemExit(main())
