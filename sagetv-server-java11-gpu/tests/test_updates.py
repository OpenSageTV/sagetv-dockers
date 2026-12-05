"""Official-version selection and site-state preservation without network access."""
import importlib.util,io,json,tarfile,tempfile,unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('updates',ROOT/'fetch-stock.py')
stock=importlib.util.module_from_spec(spec);spec.loader.exec_module(stock)

class StockUpdateTests(unittest.TestCase):
    def payload(self,base,number,extra=None):
        base.mkdir();archive=base/'release.tar.gz'
        entries={'Sage.jar':('official-'+number).encode(),'ffmpeg':b'original',
                 'libImageLoader.so':b'original-loader','STVs/official.xml':number.encode()}
        entries.update(extra or {})
        with tarfile.open(archive,'w:gz') as target:
            for name,content in entries.items():
                entry=tarfile.TarInfo(name);entry.size=len(content);target.addfile(entry,io.BytesIO(content))
        pin=dict(version=number,url='https://github.com/'+stock.REPOSITORY+'/releases/download/v'+number+
                 '/sagetv-server_'+number+'_amd64.tar.gz',archive_sha256=stock.digest(archive))
        stock.extract(archive,base/'server',pin)
        return pin

    def test_official_asset_version_and_digest_selection(self):
        pin=json.loads((ROOT/'stock-release.json').read_text());number=pin['version']
        data=dict(tag_name='v'+number,assets=[dict(name='sagetv-server_'+number+'_amd64.tar.gz',
                  browser_download_url=pin['url'],digest='sha256:'+pin['archive_sha256'])])
        self.assertEqual(stock.release_pin(data,pin),pin)
        self.assertEqual(stock.release_pin(data,pin,'v'+number),pin)
        for field,value in [('draft',True),('prerelease',True),('tag_name','../bad')]:
            with self.subTest(field=field),self.assertRaises(ValueError):stock.release_pin(dict(data,**{field:value}),pin)
        with self.assertRaises(ValueError):stock.release_pin(data,pin,'9.0.0')
        data['assets'][0]['browser_download_url']='http://other.invalid/archive'
        with self.assertRaises(ValueError):stock.release_pin(data,pin)

    def test_old_assets_need_exact_baseline_pin_and_new_assets_need_digest(self):
        pin=json.loads((ROOT/'stock-release.json').read_text());number=pin['version']
        asset=dict(name='sagetv-server_'+number+'_amd64.tar.gz',browser_download_url=pin['url'])
        data=dict(tag_name='v'+number,assets=[asset])
        self.assertEqual(stock.release_pin(data,pin),pin)
        data['tag_name']='v9.2.99';asset['name']='sagetv-server_9.2.99_amd64.tar.gz'
        asset['browser_download_url']='https://github.com/'+stock.REPOSITORY+'/releases/download/v9.2.99/'+asset['name']
        with self.assertRaises(ValueError):stock.release_pin(data,pin)

    def test_backed_up_upgrade_preserves_database_settings_and_plugins(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);self.payload(base/'old','9.2.17',{'old-only.txt':b'old'})
            self.payload(base/'new','9.2.18');root=base/'appdata';root.mkdir()
            stock.apply_release(root,base/'old/server',base/'old/metadata')
            before=stock.verified(root,root/stock.STATE/'release.json')
            for name,data in {'Wiz.bin':b'database','Sage.properties':b'configuration','sagesettings':b'local',
                              'JARs/my-plugin.jar':b'plugin','STVs/MyTheme.xml':b'theme'}.items():
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
            stock.apply_release(root,base/'new/server',base/'new/metadata',before)
            self.assertEqual(stock.verified(root,root/stock.STATE/'release.json')['version'],'9.2.18')
            self.assertEqual((root/'Wiz.bin').read_bytes(),b'database')
            self.assertEqual((root/'Sage.properties').read_bytes(),b'configuration')
            self.assertEqual((root/'sagesettings').read_bytes(),b'local')
            self.assertEqual((root/'JARs/my-plugin.jar').read_bytes(),b'plugin')
            self.assertEqual((root/'STVs/MyTheme.xml').read_bytes(),b'theme')
            self.assertFalse((root/'old-only.txt').exists())
            backup=next((root/'backups').iterdir())
            self.assertEqual((backup/'Sage.jar').read_bytes(),b'official-9.2.17')
            self.assertEqual((backup/'Wiz.bin').read_bytes(),b'database')

    def test_offline_latest_and_exact_cached_version_work_but_different_pin_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);self.payload(base/'baked','9.2.18');root=base/'appdata'
            with patch.object(stock,'resolve',side_effect=stock.OfflineError('offline')):
                stock.install(root,'latest',base/'baked/server',base/'baked/metadata')
                stock.install(root,'v9.2.18',base/'baked/server',base/'baked/metadata')
                with self.assertRaises(stock.OfflineError):stock.install(root,'9.2.17',base/'baked/server',base/'baked/metadata')

    def test_blank_fresh_install_selects_latest(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);pin=self.payload(base/'baked','9.2.18');root=base/'appdata'
            with patch.object(stock,'resolve',return_value=pin) as lookup:
                stock.install(root,'',base/'baked/server',base/'baked/metadata')
                lookup.assert_called_once_with('latest',json.loads((base/'baked/metadata/release.json').read_text()))
            self.assertEqual(stock.verified(root,root/stock.STATE/'release.json')['version'],'9.2.18')

    def test_blank_keeps_older_installed_release_without_network_or_file_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);self.payload(base/'old','9.2.17');self.payload(base/'baked','9.2.18')
            root=base/'appdata';root.mkdir();stock.apply_release(root,base/'old/server',base/'old/metadata')
            (root/'Wiz.bin').write_bytes(b'existing database');before={p.relative_to(root):p.read_bytes() for p in root.rglob('*') if p.is_file()}
            for blank in ('',None,'   '):
                with patch.object(stock,'resolve',side_effect=AssertionError('Must not look up latest')), \
                     patch.object(stock,'apply_release',side_effect=AssertionError('Must not overwrite installed files')):
                    stock.install(root,blank,base/'baked/server',base/'baked/metadata')
                self.assertEqual(before,{p.relative_to(root):p.read_bytes() for p in root.rglob('*') if p.is_file()})

    def test_blank_adopts_existing_official_baked_release_without_latest_lookup(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);self.payload(base/'baked','9.2.18');root=base/'appdata'
            import shutil
            shutil.copytree(base/'baked/server',root);(root/'Wiz.bin').write_bytes(b'existing')
            with patch.object(stock,'resolve',side_effect=AssertionError('No latest lookup')):
                stock.install(root,'',base/'baked/server',base/'baked/metadata')
            self.assertEqual((root/'Wiz.bin').read_bytes(),b'existing')

    def test_verified_official_external_update_refreshes_only_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);self.payload(base/'old','9.2.17');self.payload(base/'baked','9.2.18')
            root=base/'appdata';root.mkdir();stock.apply_release(root,base/'old/server',base/'old/metadata')
            (root/'Sage.jar').write_bytes((base/'baked/server/Sage.jar').read_bytes())
            (root/'Wiz.bin').write_bytes(b'existing');before=(root/'Sage.jar').stat().st_mtime_ns
            with patch.object(stock,'resolve',side_effect=AssertionError('Known official bytes need no lookup')):
                stock.install(root,'',base/'baked/server',base/'baked/metadata')
            self.assertEqual(stock.verified(root,root/stock.STATE/'release.json')['version'],'9.2.18')
            self.assertEqual((root/'Sage.jar').stat().st_mtime_ns,before)
            self.assertEqual((root/'Wiz.bin').read_bytes(),b'existing')

    def test_version_hint_never_authorizes_tampered_jar_or_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);self.payload(base/'baked','9.2.18');root=base/'appdata';root.mkdir()
            stock.apply_release(root,base/'baked/server',base/'baked/metadata')
            (root/'libImageLoader.so').write_bytes(b'not official')
            with self.assertRaises(ValueError):stock.install(root,'',base/'baked/server',base/'baked/metadata')
            import zipfile
            with zipfile.ZipFile(root/'Sage.jar','w') as jar:jar.writestr('sage/Version.class',b'9.2.18.1060')
            self.assertEqual(stock.installed_version(root),'9.2.18')
            with self.assertRaises(ValueError):stock.install(root,'',base/'baked/server',base/'baked/metadata')

    def test_existing_official_appdata_is_adopted_without_reseeding(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);pin=self.payload(base/'baked','9.2.18');root=base/'appdata'
            import shutil
            shutil.copytree(base/'baked/server',root);(root/'Wiz.bin').write_bytes(b'existing')
            with patch.object(stock,'resolve',return_value=pin):stock.install(root,'latest',base/'baked/server',base/'baked/metadata')
            self.assertEqual((root/'Wiz.bin').read_bytes(),b'existing')
            self.assertEqual(stock.verified(root,root/stock.STATE/'release.json')['version'],'9.2.18')

    def test_latest_never_downgrades_or_reinstalls_same_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);old=self.payload(base/'old','9.2.17');new=self.payload(base/'baked','9.2.18')
            root=base/'appdata';root.mkdir();stock.apply_release(root,base/'baked/server',base/'baked/metadata')
            for pin in (old,new):
                with patch.object(stock,'resolve',return_value=pin),patch.object(stock,'apply_release') as apply:
                    stock.install(root,'latest',base/'baked/server',base/'baked/metadata');apply.assert_not_called()

    def test_download_outage_keeps_current_but_invalid_archive_is_not_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);self.payload(base/'baked','9.2.18');future=self.payload(base/'future','9.2.99')
            root=base/'appdata';root.mkdir();stock.apply_release(root,base/'baked/server',base/'baked/metadata')
            with patch.object(stock,'resolve',return_value=future):
                with patch.object(stock,'download',side_effect=stock.OfflineError('outage')):
                    stock.install(root,'latest',base/'baked/server',base/'baked/metadata')
                with patch.object(stock,'download',side_effect=lambda pin,path:path.write_bytes(b'invalid')):
                    with self.assertRaises(ValueError):stock.install(root,'latest',base/'baked/server',base/'baked/metadata')
            self.assertEqual(stock.verified(root,root/stock.STATE/'release.json')['version'],'9.2.18')

    def test_modified_core_refuses_even_offline_without_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);self.payload(base/'baked','9.2.18');root=base/'appdata';root.mkdir()
            stock.apply_release(root,base/'baked/server',base/'baked/metadata')
            (root/'Sage.jar').write_bytes(b'not-stock')
            with patch.object(stock,'resolve',side_effect=stock.OfflineError('offline')):
                with self.assertRaises(ValueError):stock.install(root,'latest',base/'baked/server',base/'baked/metadata')
            self.assertEqual((root/'Sage.jar').read_bytes(),b'not-stock')

    def test_failed_update_restores_previous_files_and_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);self.payload(base/'old','9.2.17');self.payload(base/'new','9.2.18')
            root=base/'appdata';root.mkdir();stock.apply_release(root,base/'old/server',base/'old/metadata')
            before=stock.verified(root,root/stock.STATE/'release.json')
            with patch.object(stock,'write_state',side_effect=OSError('simulated state-write failure')):
                with self.assertRaises(OSError):stock.apply_release(root,base/'new/server',base/'new/metadata',before)
            self.assertEqual(stock.verified(root,root/stock.STATE/'release.json')['version'],'9.2.17')

    def test_symlink_destination_and_nonempty_partial_appdata_refuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);pin=self.payload(base/'baked','9.2.18');root=base/'appdata';root.mkdir()
            (root/'unique.txt').write_bytes(b'preserve')
            with self.assertRaises(ValueError):stock.install(root,'latest',base/'baked/server',base/'baked/metadata')
            self.assertEqual((root/'unique.txt').read_bytes(),b'preserve')
            try:(root/'STVs').symlink_to(base/'baked/server/STVs',target_is_directory=True)
            except OSError:self.skipTest('Host does not permit test symlinks')
            with self.assertRaises(ValueError):stock.apply_release(root,base/'baked/server',base/'baked/metadata')

if __name__=='__main__':unittest.main()
