#!/usr/bin/env python3
"""Opt-in GPU image/template helper; leaves all legacy build scripts unchanged."""
import argparse,subprocess
from datetime import datetime,timezone
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('build','template'))
    parser.add_argument('--image',default='sagetvopen/sagetv-server-java11-gpu:latest')
    parser.add_argument('--target',choices=('production','debug'),default='production')
    parser.add_argument('--date',default=datetime.now(timezone.utc).date().isoformat())
    args=parser.parse_args()
    if args.action=='build':
        revision=subprocess.run(['git','-c',f'safe.directory={ROOT}','rev-parse','HEAD'],
                                cwd=ROOT,capture_output=True,text=True)
        source=revision.stdout.strip() if revision.returncode==0 else 'unknown'
        subprocess.run(['docker','build','--target',args.target,'--build-arg','SOURCE_REVISION='+source,
                        '-t',args.image,str(ROOT/'sagetv-server-java11-gpu')],check=True)
    else:
        datetime.strptime(args.date,'%Y-%m-%d')
        text=(ROOT/'unRAID/template/sagetv-server-java11-gpu.xml.hbs').read_text(encoding='utf-8')
        assert text.count('{{TEMPLATE_DATE}}')==1
        text=text.replace('{{TEMPLATE_DATE}}',args.date)
        ET.fromstring(text)
        path=ROOT/'unRAID/sagetvopen-sagetv/sagetv-server-java11-gpu.xml'
        path.write_text(text,encoding='utf-8',newline='\n')
        print(path)
if __name__=='__main__':main()
