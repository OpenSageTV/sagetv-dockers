import hashlib,importlib.util,io,json,tarfile,tempfile,unittest
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('stock',ROOT/'fetch-stock.py')
stock=importlib.util.module_from_spec(spec);spec.loader.exec_module(stock)

class StockGpuContract(unittest.TestCase):
    def fixture(self,base,extra=None):
        path=base/'official.tar.gz'
        entries={'Sage.jar':b'official','ffmpeg':b'stock','libImageLoader.so':b'loader'}
        entries.update(extra or {})
        with tarfile.open(path,'w:gz') as tar:
            for name,data in entries.items():
                entry=tarfile.TarInfo(name);entry.size=len(data);tar.addfile(entry,io.BytesIO(data))
        return path,dict(archive_sha256=stock.digest(path),sage_jar_sha256=hashlib.sha256(b'official').hexdigest())

    def test_stock_byte_preservation_and_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);archive,pin=self.fixture(base)
            stock.extract(archive,base/'server',pin)
            self.assertEqual((base/'server/Sage.jar').read_bytes(),b'official')
            self.assertIn('  ffmpeg\n',(base/'metadata/protected.sha256').read_text())
            self.assertEqual(len(json.loads((base/'metadata/release.json').read_text())['files']),3)

    def test_mismatched_download_and_jar_refuse_before_extract(self):
        for field in ('archive_sha256','sage_jar_sha256'):
            with self.subTest(field=field),tempfile.TemporaryDirectory() as temp:
                base=Path(temp);archive,pin=self.fixture(base);pin[field]='0'*64
                with self.assertRaises(ValueError):stock.extract(archive,base/'server',pin)
                self.assertFalse((base/'server').exists())

    def test_archive_traversal_and_links_refused(self):
        for name in ('../escape','/escape',r'a\escape','C:escape','a/../escape'):
            with self.subTest(name=name),tempfile.TemporaryDirectory() as temp:
                base=Path(temp);archive,pin=self.fixture(base,{name:b'bad'})
                with self.assertRaises(ValueError):stock.extract(archive,base/'server',pin)
                self.assertFalse((base/'server').exists())
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);archive,pin=self.fixture(base)
            with tarfile.open(archive,'w:gz') as tar:
                entry=tarfile.TarInfo('Sage.jar');entry.type=tarfile.SYMTYPE;entry.linkname='/escape';tar.addfile(entry)
            pin['archive_sha256']=stock.digest(archive)
            with self.assertRaises(ValueError):stock.extract(archive,base/'server',pin)

    def test_no_core_addon_or_kernel_driver_substitution(self):
        docker=(ROOT/'Dockerfile').read_text()
        production=docker.split('AS production',1)[1].split('FROM production AS debug')[0]
        for forbidden in (' apt-get install ffmpeg',' nvidia-driver-', 'COPY ../','core-mcp','xmltv','gentuner','comskip'):
            self.assertNotIn(forbidden,production)
        for required in ('libfaad2','net-tools','libvpl2','mesa-va-drivers','intel-media-va-driver-non-free','COPY --from=stock'):
            self.assertIn(required,docker)
        self.assertNotIn('NVIDIA_VISIBLE_DEVICES=',production)

    def test_nonroot_groups_hooks_and_loader_order(self):
        scripts=ROOT/'rootfs/usr/local/bin'
        entry=(scripts/'sagetv-gpu-entrypoint').read_text()
        self.assertIn('device_gid=',entry);self.assertIn('usermod -aG',entry)
        self.assertIn('getent group "$device_gid" | cut -d: -f1 || true',entry)
        self.assertIn('gosu sagetv',(scripts/'sagetv-gpu-supervisor').read_text())
        launch=(scripts/'sagetv-gpu-launch').read_text()
        for token in ('sage.plugin.StageCleaner','presage??*','restart restartsvc','JARs/*.jar'):
            self.assertIn(token,launch)
        self.assertLess(launch.index('"./$hook"'),launch.index('sha256sum --quiet'))
        self.assertLess(launch.index('sha256sum --quiet'),launch.index('export LD_PRELOAD='))
        self.assertIn('.sagetv-gpu-stock/protected.sha256',launch)
        self.assertIn('flock -n 9',entry)
        self.assertNotIn('9.2.17',entry)
        self.assertNotIn('java.se.ee',launch)

    def test_templates_and_vendor_overrides_are_opt_in(self):
        template=ROOT.parent/'unRAID/template/sagetv-server-java11-gpu.xml.hbs'
        tree=ET.fromstring(template.read_text())
        self.assertEqual(tree.findtext('Name'),'sagetvopen-sagetv-server-java11-gpu')
        self.assertEqual(tree.findtext('Privileged'),'false')
        devices=[x for x in tree.findall('Config') if x.get('Type')=='Device']
        self.assertEqual(devices,[])  # Unraid emits even blank Device values.
        hints={x.get('Target'):x for x in tree.findall('Config')}
        for key in ('SAGETV_INTEL_GPU_DEVICE','SAGETV_AMD_GPU_DEVICE'):
            self.assertEqual(hints[key].get('Default'),'');self.assertFalse(hints[key].text)
            self.assertEqual(hints[key].get('Required'),'false')
            self.assertIn('does NOT map',hints[key].get('Description'))
        self.assertIn('/dev/dri/renderD128',hints['SAGETV_INTEL_GPU_DEVICE'].get('Description'))
        self.assertIn('/dev/dri/renderD129',hints['SAGETV_AMD_GPU_DEVICE'].get('Description'))
        self.assertIn('--runtime=nvidia',tree.findtext('Overview'))
        self.assertIn('/dev/nvidia-uvm',tree.findtext('Overview'))
        base=(ROOT/'compose.yaml').read_text()
        self.assertNotIn('devices:',base);self.assertNotIn('runtime:',base)
        nvidia=(ROOT/'compose.nvidia.yaml').read_text()
        self.assertIn('capabilities: [gpu]',nvidia);self.assertIn('NVIDIA_GPU_UUID:?',nvidia)
        self.assertNotIn('count:',nvidia)

    def test_generator_and_default_build_target(self):
        docker=(ROOT/'Dockerfile').read_text()
        self.assertTrue(docker.strip().endswith('FROM production AS final'))
        self.assertIn("sed -i 's/\\r$//' /usr/local/bin/sagetv-gpu-*",docker)
        helper=(ROOT.parent/'buildJava11Gpu.py').read_text()
        self.assertIn("default='production'",helper)
        template=(ROOT.parent/'unRAID/template/sagetv-server-java11-gpu.xml.hbs').read_text()
        generated=(ROOT.parent/'unRAID/sagetvopen-sagetv/sagetv-server-java11-gpu.xml').read_text()
        date=ET.fromstring(generated).findtext('Date')
        self.assertEqual(template.replace('{{TEMPLATE_DATE}}',date),generated)
        self.assertIn('Target="VERSION" Default=""',template)
        self.assertIn('Name="SageTV version (optional)"',template)
        self.assertIn('VERSION: "${VERSION-}"',(ROOT/'compose.yaml').read_text())
        self.assertIn('VERSION=""',docker)
        self.assertIn('--version "${VERSION-}"',(ROOT/'rootfs/usr/local/bin/sagetv-gpu-entrypoint').read_text())
        self.assertIn('/mnt/user/sagemedia/tv',template)
        self.assertNotIn('9.2.17',(ROOT/'Dockerfile').read_text())

    def test_private_diagnostic_engine_and_local_source(self):
        docker=(ROOT/'Dockerfile').read_text()
        self.assertIn('AS gpu-diagnostics',docker)
        self.assertIn('COPY --from=gpu-diagnostics /bundle/opt/sagetv-gpu-check/',docker)
        self.assertNotIn('/usr/bin/ffmpeg /usr/bin/',docker)
        source=ROOT/'gpu-check'
        for name in ('checker.py','bundle_engine.py','LICENSE','README.md','tests/test_checker.py'):
            self.assertTrue((source/name).is_file())
        self.assertFalse((source/'snapshot.json').exists())
        checker=(source/'checker.py').read_text()
        self.assertIn("ENGINE=Path('/opt/sagetv-gpu-check/engine/bin/ffmpeg')",checker)
        self.assertNotIn("shutil.which('ffmpeg')",checker)

if __name__=='__main__':unittest.main()
