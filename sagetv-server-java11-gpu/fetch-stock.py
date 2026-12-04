#!/usr/bin/env python3
"""Fetch one hash-pinned official release; no compilation or application patch."""
import hashlib,json,subprocess,tarfile
from pathlib import Path,PurePosixPath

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
        if jar is None or hashlib.sha256(jar.read()).hexdigest()!=pin['sage_jar_sha256']:
            raise ValueError('Official Sage.jar SHA256 mismatch')
        output.mkdir(parents=True)
        source.extractall(output,members=members,filter='data')
    files={p.relative_to(output).as_posix():digest(p) for p in sorted(output.rglob('*')) if p.is_file()}
    protected={n:h for n,h in files.items() if n in ('Sage.jar','ffmpeg') or n.endswith('.so')}
    if not {'Sage.jar','ffmpeg','libImageLoader.so'}<=protected.keys():
        raise ValueError('Incomplete stock binary release')
    metadata=output.parent/'metadata';metadata.mkdir()
    (metadata/'release.json').write_text(json.dumps(dict(pin,files=files),indent=2)+'\n')
    (metadata/'protected.sha256').write_text(''.join(f'{h}  {n}\n' for n,h in sorted(protected.items())))

if __name__=='__main__':
    pin=json.loads(Path('/stock-release.json').read_text())
    archive=Path('/tmp/official.tar.gz')
    subprocess.run(['curl','--fail','--location','--retry','3','--connect-timeout','30',
                    '--max-time','600','--output',str(archive),pin['url']],check=True)
    extract(archive,Path('/stock/server'),pin)
