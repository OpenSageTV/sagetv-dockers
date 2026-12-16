"""Opt-in deployment/source isolation only, not WSL or GPU hardware proof."""
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class WslIsolation(unittest.TestCase):
 def test_native_inputs_do_not_select_wsl(self):
  for name in ('Dockerfile','compose.yaml','compose.nvidia.yaml','compose.dri.yaml','rootfs/usr/local/bin/sagetv-gpu-entrypoint'):
   text=(ROOT/name).read_text()
   for token in ('LIBVA_DRIVER_NAME: d3d12','MESA_D3D12_DEFAULT_ADAPTER_NAME','/usr/lib/wsl'):
    self.assertNotIn(token,text,name)
   if name != 'rootfs/usr/local/bin/sagetv-gpu-entrypoint':
    self.assertNotIn('/dev/dxg',text,name)
  entrypoint=(ROOT/'rootfs/usr/local/bin/sagetv-gpu-entrypoint').read_text()
  self.assertEqual(entrypoint.count('/dev/dxg'),1)
  self.assertIn('[[ -d /dev/dri || -c /dev/nvidia0 || -c /dev/dxg ]] || echo',entrypoint)
 def test_storage_image_and_adapter_are_explicit(self):
  base=(ROOT/'compose.wsl.yaml').read_text();va=(ROOT/'compose.wsl-vaapi.yaml').read_text()
  for key in ('IMAGE','APPDATA','MEDIA','RECORDINGS','GUIDE'):self.assertIn('${SAGETV_WSL_'+key+':?',base)
  self.assertIn('/usr/lib/wsl:/usr/lib/wsl:ro',base);self.assertIn('/var/media:ro',base);self.assertIn('/guide:ro',base)
  self.assertIn('LD_LIBRARY_PATH: /usr/lib/wsl/lib',base)
  self.assertIn('SAGETV_WSL_ADAPTER:?',va);self.assertIn('SAGETV_WSL_VA_DEVICE:?',va)
  self.assertIn('LIBVA_DRIVER_NAME: d3d12',va);self.assertNotIn('NVIDIA_DRIVER_CAPABILITIES',va)
 def test_no_privilege_or_plugin_core_seeding(self):
  text='\n'.join((ROOT/n).read_text() for n in ('compose.wsl.yaml','compose.wsl-vaapi.yaml'))
  for forbidden in ('privileged:','docker.sock','Sage.jar','Sage.properties','JARs/','/dev:/dev','nvidia-driver-'):
   self.assertNotIn(forbidden,text)
if __name__=='__main__':unittest.main()
