#!/usr/bin/env python3
"""Build-stage only: relocate distro diagnostics and dependencies off playback PATH."""
import json, re, shutil, subprocess
from pathlib import Path

root=Path('/bundle/opt/sagetv-gpu-check/engine')
(root/'bin').mkdir(parents=True);(root/'lib').mkdir();(root/'licenses').mkdir()
shutil.copy2('/usr/bin/ffmpeg',root/'bin/ffmpeg')
dependencies=subprocess.check_output(['ldd','/usr/bin/ffmpeg'],text=True)
for line in dependencies.splitlines():
    found=re.search(r'=> (/\S+)',line)
    if not found:continue
    source=Path(found[1])
    # Use the production base's loader/glibc, not a second libc via library path.
    if re.match(r'lib(c|m|dl|pthread|rt)\.so',source.name):continue
    shutil.copy2(source.resolve(),root/'lib'/source.name)
for copyright in Path('/usr/share/doc').glob('*/copyright'):
    target=root/'licenses'/copyright.parent.name;target.mkdir()
    shutil.copy2(copyright,target/'copyright')
packages=subprocess.check_output(['dpkg-query','-W'],text=True)
(root/'os-packages.txt').write_text(packages)
(root/'provenance.json').write_text(json.dumps(dict(source='Ubuntu distribution ffmpeg package',
    purpose='Diagnostics only, never on SageTV playback PATH',
    build=subprocess.check_output(['/usr/bin/ffmpeg','-version'],text=True).splitlines()[0]),indent=2)+'\n')
