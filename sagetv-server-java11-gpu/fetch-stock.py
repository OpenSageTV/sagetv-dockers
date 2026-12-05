#!/usr/bin/env python3
"""Select verified official releases; no compilation, patching or add-on seeds."""
import argparse,hashlib,json,re,shutil,tarfile,tempfile,time,zipfile
from pathlib import Path,PurePosixPath
from urllib.error import HTTPError,URLError
from urllib.request import Request,urlopen

REPOSITORY='OpenSageTV/sagetv-linux'
API='https://api.github.com/repos/'+REPOSITORY+'/releases/'
STATE='.sagetv-gpu-stock'
MUTABLE={'Wiz.bin','Wiz.bak','Sage.properties','Sage.properties.autobackup','sagesettings','.SAGE_CUR_VERSION'}

class OfflineError(RuntimeError):
    """Only a transport outage, not invalid/unsafe downloaded content."""

def version(value):
    value=value.removeprefix('v')
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+){2,3}',value):
        raise ValueError('VERSION must be latest or an official numeric release (with optional v)')
    return value

def release_pin(data,baseline,requested='latest'):
    """Trust only an official server asset with GitHub's SHA256 (or exact baked pin)."""
    tag=data.get('tag_name','');number=version(tag)
    if data.get('draft') or (requested=='latest' and data.get('prerelease')):
        raise ValueError('Expected a published stable official release')
    if requested!='latest' and number!=version(requested):
        raise ValueError('Official API returned a different release')
    name='sagetv-server_'+number+'_amd64.tar.gz'
    matches=[a for a in data.get('assets',[]) if a.get('name')==name]
    if len(matches)!=1:raise ValueError('Expected exactly one official Linux amd64 server archive')
    asset=matches[0];url='https://github.com/'+REPOSITORY+'/releases/download/'+tag+'/'+name
    if asset.get('browser_download_url')!=url:raise ValueError('Unexpected official download URL')
    checksum=asset.get('digest') or ''
    if re.fullmatch(r'sha256:[a-f0-9]{64}',checksum):checksum=checksum[7:]
    elif number==baseline['version'] and url==baseline['url']:checksum=baseline['archive_sha256']
    else:raise ValueError('Release has no official SHA256; use a verified build pin, not unchecked bytes')
    return dict(version=number,url=url,archive_sha256=checksum)

def resolve(requested,baseline):
    endpoint='latest' if requested=='latest' else 'tags/v'+version(requested)
    request=Request(API+endpoint,headers={'Accept':'application/vnd.github+json','User-Agent':'SageTV-Java11-GPU'})
    try:
        with urlopen(request,timeout=30) as stream:
            body=stream.read(3*1024*1024+1)
    except HTTPError as error:
        if error.code in (403,429,500,502,503,504):raise OfflineError('Official release service unavailable') from error
        raise ValueError('Official release not found: '+endpoint) from error
    except (URLError,TimeoutError,OSError) as error:
        raise OfflineError('Cannot reach official release service') from error
    if len(body)>3*1024*1024:raise ValueError('Release metadata exceeds limit')
    return release_pin(json.loads(body),baseline,requested)

def download(pin,path):
    try:
        with urlopen(pin['url'],timeout=60) as source,path.open('wb') as target:
            size=0;started=time.monotonic()
            while block:=source.read(1024*1024):
                size+=len(block)
                if time.monotonic()-started>600:raise TimeoutError('Official download deadline')
                if size>256*1024*1024:raise ValueError('Release download exceeds limit')
                target.write(block)
    except (URLError,TimeoutError,OSError) as error:
        raise OfflineError('Official archive download unavailable') from error

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def extract(archive,output,pin):
    if digest(archive)!=pin['archive_sha256']:
        raise ValueError('Official archive SHA256 mismatch')
    if output.exists():
        raise ValueError('Output must be new; never install into appdata')
    with tarfile.open(archive,'r:gz') as source:
        members=source.getmembers();names=set();size=0
        for member in members:
            path=PurePosixPath(member.name)
            if (not path.parts or path.is_absolute() or '..' in path.parts or
                '\\' in member.name or ':' in path.parts[0] or str(path) in names or
                not (member.isfile() or member.isdir())):
                raise ValueError('Unsafe/duplicate release member')
            names.add(str(path));size+=member.size
        if len(members)>20000 or size>1024**3:
            raise ValueError('Release exceeds size/member limit')
        jar=source.extractfile('Sage.jar')
        if jar is None or ('sage_jar_sha256' in pin and
                          hashlib.sha256(jar.read()).hexdigest()!=pin['sage_jar_sha256']):
            raise ValueError('Official Sage.jar SHA256 mismatch')
        output.mkdir(parents=True)
        source.extractall(output,members=members,filter='data')
    files={p.relative_to(output).as_posix():digest(p) for p in sorted(output.rglob('*')) if p.is_file()}
    protected={n:h for n,h in files.items() if n in ('Sage.jar','ffmpeg') or n.endswith('.so')}
    if not {'Sage.jar','ffmpeg','libImageLoader.so'}<=protected.keys():
        raise ValueError('Incomplete stock binary release')
    metadata=output.parent/'metadata';metadata.mkdir()
    (metadata/'release.json').write_text(json.dumps(dict(pin,sage_jar_sha256=files['Sage.jar'],files=files),indent=2)+'\n')
    (metadata/'protected.sha256').write_text(''.join(f'{h}  {n}\n' for n,h in sorted(protected.items())))

def safe_path(root,name):
    parts=PurePosixPath(name)
    if not parts.parts or parts.is_absolute() or '..' in parts.parts or '\\' in name or ':' in name:
        raise ValueError('Unsafe installed release path')
    path=root
    for part in parts.parts:
        path=path/part
        if path.is_symlink():raise ValueError('Refuse symlink traversal: '+name)
    return path

def verified(root,metadata):
    data=json.loads(metadata.read_text())
    for name,checksum in data['files'].items():
        if name in ('Sage.jar','ffmpeg') or name.endswith('.so'):
            path=safe_path(root,name)
            if not path.is_file() or digest(path)!=checksum:
                raise ValueError('Stock binary mismatch: '+name+'; no automatic overwrite')
    if not {'Sage.jar','ffmpeg','libImageLoader.so'}<=data['files'].keys():
        raise ValueError('Incomplete installed stock metadata')
    return data

def write_state(root,source):
    state=safe_path(root,STATE);state.mkdir(exist_ok=True)
    for name in ('release.json','protected.sha256'):
        target=safe_path(state,name)
        temporary=safe_path(state,name+'.new')
        shutil.copy2(source/name,temporary)
        temporary.replace(target)
    safe_path(root,'.SAGE_CUR_VERSION').write_text('v'+json.loads((source/'release.json').read_text())['version']+'\n')

def installed_version(root):
    """A bounded version hint only; official archive hashes must still prove it."""
    try:
        with zipfile.ZipFile(safe_path(root,'Sage.jar')) as jar:
            with jar.open('sage/Version.class') as stream:body=stream.read(128*1024+1)
        if len(body)>128*1024:raise ValueError('Version class exceeds limit')
        hints=set(re.findall(rb'(?<![0-9.])([0-9]+\.[0-9]+\.[0-9]+)\.[0-9]+(?![0-9.])',body))
        if len(hints)!=1:raise ValueError('Unrecognized official version hint')
        return version(hints.pop().decode('ascii'))
    except (zipfile.BadZipFile,KeyError,OSError) as error:
        raise ValueError('Cannot identify installed official Sage.jar; preserve appdata') from error

def adopt(root,dist,baked,baseline):
    """Recognize installed official bytes without replacing any application file."""
    try:current=verified(root,baked/'release.json')
    except ValueError:
        number=installed_version(root)
        if number==baseline['version']:raise ValueError('Installed files do not match the official baked release')
        with tempfile.TemporaryDirectory(prefix='sagetv-adopt-') as tmp:
            base=Path(tmp);pin=resolve(number,baseline);download(pin,base/'official.tar.gz')
            extract(base/'official.tar.gz',base/'server',pin)
            current=verified(root,base/'metadata/release.json');write_state(root,base/'metadata')
    else:write_state(root,baked)
    print('Recognized existing official SageTV '+current['version']+'; application files unchanged.',flush=True)
    return current

def current_release(root,dist,baked,baseline):
    state=safe_path(root,STATE);metadata=safe_path(state,'release.json')
    if metadata.exists():
        try:return verified(root,metadata)
        except ValueError:
            previous=json.loads(metadata.read_text())
            # An unchanged JAR cannot justify accepting a changed native/FFmpeg.
            if digest(safe_path(root,'Sage.jar'))==previous['files']['Sage.jar']:raise
    if safe_path(root,'Sage.jar').is_file():return adopt(root,dist,baked,baseline)
    if any(p.name!='.sagetv-gpu.lock' for p in root.iterdir()):
        raise ValueError('Incomplete appdata without Sage.jar; preserve it and use a separate test directory')
    return None

def apply_release(root,payload,metadata,previous=None):
    """Only official payload files; retain site state, back up and roll back file changes."""
    target=json.loads((metadata/'release.json').read_text())
    files=target['files'];replacements={n for n in files if n not in MUTABLE}
    obsolete={n for n,h in (previous or {}).get('files',{}).items()
              if n not in files and n not in MUTABLE and safe_path(root,n).is_file()
              and digest(safe_path(root,n))==h}
    for name in replacements|obsolete:
        path=safe_path(root,name)
        if path.exists() and not path.is_file():raise ValueError('Release file conflicts with directory: '+name)
    for name in MUTABLE:
        safe_path(root,name)
    state=safe_path(root,STATE)
    for name in ('release.json','protected.sha256','release.json.new','protected.sha256.new'):
        safe_path(state,name)
    backup=None;changed=[];existing=set()
    if (root/'Sage.jar').exists():
        parent=safe_path(root,'backups');parent.mkdir(exist_ok=True)
        backup=Path(tempfile.mkdtemp(prefix='gpu-update-'+target['version']+'-',dir=parent))
        for name in replacements|obsolete|MUTABLE:
            path=safe_path(root,name)
            if path.is_file():
                saved=backup/name;saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,saved)
                existing.add(name)
        if state.exists():
            (backup/STATE).mkdir()
            for name in ('release.json','protected.sha256'):
                shutil.copy2(safe_path(state,name),backup/STATE/name)
        print('Stock update backup: '+str(backup),flush=True)
    try:
        for name in sorted(replacements):
            path=safe_path(root,name);path.parent.mkdir(parents=True,exist_ok=True)
            changed.append(name);shutil.copy2(payload/name,path)
        for name in sorted(obsolete):
            changed.append(name);safe_path(root,name).unlink()
        verified(root,metadata/'release.json')
        write_state(root,metadata)
    except Exception:
        for name in reversed(changed):
            path=safe_path(root,name)
            if backup and name in existing:shutil.copy2(backup/name,path)
            elif path.is_file():path.unlink()
        if backup and (backup/STATE).exists():
            for name in ('release.json','protected.sha256'):
                shutil.copy2(backup/STATE/name,state/name)
        if backup and '.SAGE_CUR_VERSION' in existing:
            shutil.copy2(backup/'.SAGE_CUR_VERSION',root/'.SAGE_CUR_VERSION')
        raise
    print('Official stock SageTV '+target['version']+' selected; protected bytes verified.',flush=True)

def install(root,requested,dist=Path('/usr/local/share/sagetv-dist'),
            baked=Path('/usr/local/share/sagetv-stock')):
    requested=(requested or '').strip()
    if requested and requested!='latest':version(requested)
    root.mkdir(parents=True,exist_ok=True)
    if root.is_symlink():raise ValueError('Refusing symlinked server root')
    baseline=json.loads((baked/'release.json').read_text())
    current=current_release(root,dist,baked,baseline)
    if not requested:
        if current:
            print('VERSION is blank; keeping installed official SageTV '+current['version']+' without update lookup.',flush=True)
            return
        requested='latest'
    try:pin=resolve(requested,baseline)
    except OfflineError:
        available=current or baseline
        if requested!='latest' and version(requested)!=available['version']:raise
        print('Official release lookup unavailable; using verified '+available['version']+'.',flush=True)
        if not current:apply_release(root,dist,baked)
        return
    if current and (pin['version']==current['version'] or
                    requested=='latest' and tuple(map(int,pin['version'].split('.')))<tuple(map(int,current['version'].split('.')))):
        print('Already using verified stock '+current['version']+'.',flush=True);return
    if pin['version']==baseline['version']:
        apply_release(root,dist,baked,current);return
    try:
        with tempfile.TemporaryDirectory(prefix='sagetv-release-') as tmp:
            base=Path(tmp);download(pin,base/'official.tar.gz');extract(base/'official.tar.gz',base/'server',pin)
            apply_release(root,base/'server',base/'metadata',current)
    except OfflineError:
        if not current or requested!='latest' and version(requested)!=current['version']:raise
        print('Official download unavailable; retaining verified '+current['version']+'.',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install',type=Path);parser.add_argument('--version',default='')
    parser.add_argument('--verify-installed',type=Path)
    args=parser.parse_args()
    if args.verify_installed:
        try:
            root=args.verify_installed
            baked=Path('/usr/local/share/sagetv-stock')
            current=current_release(root,Path('/usr/local/share/sagetv-dist'),baked,
                                    json.loads((baked/'release.json').read_text()))
            if not current:raise ValueError('No installed official server')
            selected=args.version.strip()
            if selected and selected!='latest' and version(selected)!=current['version']:
                raise ValueError('Installed release differs from explicit VERSION; choose blank/latest or restore the selected release')
        except Exception as error:parser.exit(31,'Installed release verification refused: '+str(error)+'\n')
    elif args.install:
        try:install(args.install,args.version)
        except Exception as error:parser.exit(31,'Stock release selection refused: '+str(error)+'\n')
    else:
        pin=json.loads(Path('/stock-release.json').read_text())
        archive=Path('/tmp/official.tar.gz');download(pin,archive)
        extract(archive,Path('/stock/server'),pin)
