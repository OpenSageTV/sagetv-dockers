import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('checker',ROOT/'checker.py')
checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)

class CheckerTest(unittest.TestCase):
    def test_feature_parsing_does_not_match_headers(self):
        self.assertEqual(checker.feature_names(' V....D h264_nvenc NVIDIA\n V..... rawvideo raw\n ------\n'),{'h264_nvenc','rawvideo'})
        self.assertEqual(checker.filter_names(' TSC scale_cuda V->V\n ... hwupload V->V\n'),{'scale_cuda','hwupload'})
        self.assertEqual(checker.filter_names(' TS scale_cuda V->V\n .. hwupload V->V\n'),{'scale_cuda','hwupload'})

    def test_vendor_recipes_force_hardware_and_no_stock_engine(self):
        for vendor,node,expected in (('intel','/dev/dri/renderD128',18),('amd','/dev/dri/renderD129',9),('nvidia','GPU-1234',10)):
            recipes=checker.operations(dict(vendor=vendor,id=node),set(),set())
            self.assertEqual(len(recipes),expected)
            for item in recipes:
                self.assertTrue(item['missing']);self.assertIn('-init_hw_device',item['init'])
                self.assertNotIn('libx264',item['encoder'])
                if '-decode-' in item['name']:self.assertIn('-hwaccel_output_format',item['input_options'])
        self.assertNotIn('/opt/sagetv/server',str(checker.ENGINE))

    def test_unknown_vendor_not_guessed_as_intel(self):
        self.assertEqual(checker.operations(dict(vendor='unknown',id='/dev/dri/renderD128'),set(),set()),[])

    def test_device_discovery_readonly_no_vendor_guess(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'dev/dri').mkdir(parents=True)
            (root/'dev/dri/renderD128').write_bytes(b'not a real device')
            path=root/'sys/class/drm/renderD128/device';path.mkdir(parents=True)
            (path/'vendor').write_text('0x1002')
            with patch.object(checker.shutil,'which',return_value=None):
                result=checker.discover(root/'dev',root/'sys')
            self.assertEqual(result[0]['vendor'],'amd');self.assertEqual(result[0]['access'],'FAIL')
            self.assertIn('Not a character device',result[0]['accessError'])

    def test_inventory_nvidia_query_not_gpu_pass(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(checker.shutil,'which',return_value='/usr/bin/nvidia-smi'):
            def fake(*a,**k):return dict(code=0,out='GPU-abcd-0123, RTX Test, 620.1\n',err='')
            result=checker.discover(Path(tmp),Path(tmp),fake)
            self.assertEqual(result[0]['id'],'GPU-abcd-0123');self.assertEqual(result[0]['access'],'NOT_TESTED')

    def test_no_gpu_or_missing_paths_are_not_pass(self):
        self.assertEqual(checker.exit_code(dict(tests=[dict(status='NOT_TESTED')])),2)
        self.assertEqual(checker.exit_code(dict(tests=[dict(status='PASS',name='access')])),2)
        self.assertEqual(checker.exit_code(dict(tests=[dict(status='PASS',pipeline=True)])),0)
        self.assertEqual(checker.exit_code(dict(tests=[dict(status='PASS',pipeline=True),dict(status='FAIL')])),1)

    def test_pipeline_missing_engine_feature_unsupported(self):
        recipe=dict(name='vaapi-encode-h264',missing=['h264_vaapi'])
        with patch.object(checker,'run',side_effect=AssertionError('No execution')):
            row=checker.run_pipeline(Path('/diagnostic'),{},recipe,{},Path('/tmp'))
        self.assertEqual(row['status'],'UNSUPPORTED')

    def test_pipeline_requires_frames_output_and_independent_decode(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp);source=directory/'source';source.write_bytes(b'fixture')
            recipe=dict(name='test',missing=[],input='progressive',init=[],input_options=[],vf='format=nv12',encoder='h264_nvenc')
            calls=[]
            def fake(argv,**kw):
                calls.append(argv)
                if len(calls)==1:Path(argv[-1]).write_bytes(b'output')
                return dict(code=0,seconds=.1,out='frame=30\n',err='')
            row=checker.run_pipeline(Path('/private/ffmpeg'),{},recipe,dict(progressive=source),directory,fake)
            self.assertEqual(row['status'],'PASS');self.assertEqual(len(calls),2);self.assertEqual(row['decodedFrames'],30)
            def broken(argv,**kw):return dict(code=0,seconds=.1,out='frame=0\n',err='')
            row=checker.run_pipeline(Path('/private/ffmpeg'),{},recipe,dict(progressive=source),directory,broken)
            self.assertEqual(row['status'],'FAIL')

    def test_command_failure_and_timeout_bounded(self):
        self.assertEqual(checker.run(['/nonexistent-sagetv-gpu-check'])['code'],127)
        with patch.object(checker.subprocess,'run',side_effect=checker.subprocess.TimeoutExpired('test',.1)):
            self.assertEqual(checker.run(['test'])['code'],124)

    def test_explicit_unsupported_codec_is_not_missing_driver(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp);source=directory/'input';source.write_bytes(b'fixture')
            recipe=dict(name='test',missing=[],input='progressive',init=[],input_options=[],vf='hwupload',encoder='av1_nvenc')
            def fake(message):
                return lambda *a,**k:dict(code=1,seconds=.1,out='',err=message)
            row=checker.run_pipeline(Path('/private/ffmpeg'),{},recipe,dict(progressive=source),directory,fake('Codec not supported'))
            self.assertEqual(row['status'],'UNSUPPORTED')
            row=checker.run_pipeline(Path('/private/ffmpeg'),{},recipe,dict(progressive=source),directory,fake("Provided device doesn't support required NVENC features"))
            self.assertEqual(row['status'],'UNSUPPORTED')
            row=checker.run_pipeline(Path('/private/ffmpeg'),{},recipe,dict(progressive=source),directory,fake('Cannot load libnvidia-encode.so.1'))
            self.assertEqual(row['status'],'FAIL')

    def test_private_library_scope_does_not_mutate_parent(self):
        with patch.dict(checker.os.environ,{'LD_PRELOAD':'/stock/ImageLoader.so'},clear=False):
            env=checker.engine_env(Path('/explicit/ffmpeg'))
            self.assertNotIn('LD_PRELOAD',env);self.assertIn('LD_PRELOAD',checker.os.environ)

if __name__=='__main__':unittest.main()
