# Windows-hosted Linux Docker (opt-in, qualified paths)

Publication update2026-12-09: supported RTX2060 NVENC/NVDEC and RX5500 H264
VAAPI plugin/client rows now have scoped commissioning evidence in
[GPU_TEST_RESULTS.md](GPU_TEST_RESULTS.md). Failed/unsupported D3D12 profiles
remain explicit. The test host's hypervisor instability and separate Mesa/MPEG2
driver work remain outside this image. The measured mixed-decode/VAAPI-encode
and NVENC paths below are qualified for their stated hardware and versions,
not experimental features. These examples remain opt-in because WSL device
and network mappings are host-specific; native Linux/Unraid defaults are
unaffected.

These overrides reuse the stock Java11 GPU Linux image. They are **not** a
Windows-container image and do not modify the existing Linux/Unraid defaults.
STOCK-011 / GPU-WSL-001 / MIM-WSL-001 own commissioning and hardware evidence.
The scoped passes below come from installed plugins and actual clients, not
from merely adding Compose examples.

## Prerequisites and isolation

- WSL2 with firmware virtualization/SLAT enabled, maintained WSL/WSLg, systemd,
  and Docker Engine inside a dedicated Ubuntu WSL distribution.
- A Windows GPU driver supporting the chosen WSL video interface. Do not install
  a Linux NVIDIA kernel driver in WSL or in the container.
- Prefer WSL mirrored networking for this deployment's host-networked SageTV.
  Verify actual LAN access and bounded Windows/Hyper-V firewall rules; Docker's
  `network_mode: host` alone does not publish a NAT WSL VM to Windows/LAN.
- Stop and disable the old native Windows SageTV service at guarded cutover,
  after checking recordings and unrelated viewers. Preserve its stock files,
  installation, mappings and appdata for rollback. Do not run both on the same
  Windows address/ports or share their appdata/Wiz.bin.
- Keep new container appdata on the WSL Linux filesystem. Mount SMB media and
  XMLTV explicitly, with media/guide read-only and a distinct recording folder.
  Windows desktop drive letters are not Linux service-account mounts. Refuse
  startup if a required share is absent rather than writing behind a mount.
- Build/verify the same source/image used on native Linux. Set
  `SAGETV_WSL_IMAGE` to that exact local tag/digest; no registry image is
  published by these files. Install add-ons through the SageTV plugin manager.

## NVIDIA NVENC / NVDEC

Configure NVIDIA Container Toolkit for Docker **inside the WSL distribution**.
Set the inherited `NVIDIA_GPU_UUID` to the verified RTX UUID. This composes the
unchanged native NVIDIA override with the WSL-only device/library/storage
mapping:

```sh
docker compose -p sagetv-wsl -f compose.yaml -f compose.wsl.yaml \
  -f compose.nvidia.yaml config
```

This example requests `compute,video,utility`, not only CUDA compute. An
`nvidia-smi` success does not prove NVENC or NVDEC. Verify actual source decode,
hardware encode, filters, decoded output and supported runtime rate control
before enabling those capabilities in the plugin/client matrix.

The WSL override explicitly adds `/usr/lib/wsl/lib` to `LD_LIBRARY_PATH`.
On the RTX2060/610.88 host, inventory worked without it but the private
diagnostic engine could not load `libcuda.so.1`. With the scoped path, actual
H264/HEVC encode, MPEG2/H264 decode, CUDA scaling and YADIF/BWDIF pipelines
pass non-root output verification; AV1 is correctly unsupported. This qualifies
that diagnostic engine only, not MIM playback or in-place bitrate control.
No image/global loader-cache/native-Linux change is required.

## Mesa D3D12 VAAPI

Use this alternative, not the NVIDIA override. Set `SAGETV_WSL_VA_DEVICE` to an
existing qualified DRM node (for example `/dev/dri/card0`, only when present),
and `SAGETV_WSL_ADAPTER` to the intended actual adapter substring such as
`NVIDIA`. Never assume native Linux's `renderD128` exists under WSL.

```sh
docker compose -p sagetv-wsl -f compose.yaml -f compose.wsl.yaml \
  -f compose.wsl-vaapi.yaml config
```

Only this explicit override selects `LIBVA_DRIVER_NAME=d3d12`, WSL's library
path and Mesa adapter. Base Compose, native NVIDIA/DRI examples and Unraid
templates retain their original settings. The image already supplies Mesa VA
userspace; check that its installed build actually contains the D3D12 driver.
Use the plugin's separate runtime, not stock FFmpeg or the private diagnostic
engine, for production playback.

Hardware H264 encoding is not full GPU transcoding. Query real VA entrypoints,
then test MPEG2/1080i source decoding, H264/HEVC encode, scaling, deinterlacing,
timestamps, captions and audio separately. If MPEG2 decoding or a VA filter is
unsupported, report software decode/filter fallback accurately; Hardware Only
must not pretend it passed. Runtime bitrate control needs independent output
measurement on this backend, not an inherited NVENC/QSV or switching result.

### RX5500 on Windows185 (2026-12-16)

The stock Docker lab with RX5500 driver 32.0.12019.7004, WSL kernel 6.18.58.1,
Mesa 26.2.4 and manager-installed FFmpeg/MIM 0.1.42/0.4.44 passes actual
H.264 VAAPI encoding with software MPEG-2 decoding on the Fire TV Non-Pro:
Fixed, Direct HLS, responsive HLS and Transcoded Push each start and recover
after an ordered seek. All four transports also pass
authored EOF; Chromium and WebKit HLS pass startup, seeks, captions and EOF.
Stock SageTV files verify 20/20 unchanged. This mixed pipeline is a supported
scoped route, not an experimental full-GPU claim.

On this AMD adapter, both retained Mesa 26.2.4 and candidate 26.3.2 reject
MPEG-2 VAAPI decode, even with the MPEG-2 opt-in enabled. Configure the
optional FFmpeg plugin's `hardware.hardware_decode=false` and
`hardware.direct_hardware_decode=false` for MPEG-2 sources on this profile;
the selected `h264_vaapi` encoder remains hardware accelerated. H.264/HEVC
decode and encode and standalone VAAPI scaling/deinterlacing pass the packaged
GPU checker, but those are separate capabilities, not a full MPEG-2 pipeline.
In-place VAAPI bitrate adjustment is not qualified on this driver; keep the
fixed/switching fallback. Do not generalize this profile to other AMD cards,
drivers, live sources or native Linux.

## Qualified Windows226 scope (2026-12-06)

RTX2060/driver610.88, dedicated Ubuntu24.04.5 WSL3.0.5, Docker29.10.1 and
Toolkit1.20.2 run the stock9.2.17 image plus checker1.1.1. Normal-manager
FFmpeg/MIM, Non-Pro and actual Chrome/WebKit cover qualified CUDA/NVENC
delivery, rate changes, growing input, captions and seeks. D3D12 VAAPI is
separately encode-only for MPEG2: H264 guarded output works, while MPEG2 decode
is unavailable and GPU VPP/HEVC encoding fail on this driver. Native Windows
D3D12VA's MPEG2 hardware frames do not qualify WSL VAAPI. No other vendor,
physical iPhone or registry release is implied. See repository-root
`artifacts/results/GPU-CHECK-002/RESULT.md` and sibling container
`artifacts/results/STOCK-011/RESULT.md` for exact builds, failures and timing.

## Required environment values

`SAGETV_WSL_IMAGE`, `SAGETV_WSL_APPDATA`, `SAGETV_WSL_MEDIA`,
`SAGETV_WSL_RECORDINGS`, `SAGETV_WSL_GUIDE` are deliberately required so a typo
does not silently select native Linux paths. VAAPI additionally requires
`SAGETV_WSL_VA_DEVICE` and `SAGETV_WSL_ADAPTER`; NVIDIA additionally requires
the existing `NVIDIA_GPU_UUID`. Keep credentials in protected host files, not
Compose, Git, shell logs or image layers. Start only after the host and stock
activity/storage guards pass.

References: [Microsoft WSLg container GPU instructions](https://github.com/microsoft/wslg/blob/main/samples/container/Containers.md),
[Microsoft D3D12 VAAPI architecture and entrypoints](https://devblogs.microsoft.com/commandline/d3d12-gpu-video-acceleration-in-the-windows-subsystem-for-linux-now-available/),
[NVIDIA FFmpeg/WSL support](https://docs.nvidia.com/video-technologies/video-codec-sdk/13.1/ffmpeg-with-nvidia-gpu/index.html),
[Docker Desktop GPU scope](https://docs.docker.com/desktop/features/gpu/).
