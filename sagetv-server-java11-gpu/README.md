# Stock SageTV Server — Java11 GPU image

An opt-in Ubuntu 26.04 LTS / maintained Java 11 sibling to the existing
`sagetvopen/sagetv-server-java11` image. Existing images and their shared base
are not changed. Container/Unraid name: `sagetvopen-sagetv-server-java11-gpu`.
The source is under review; no new Docker Hub image is published by this PR.
Build locally for qualification until the maintainer publishes a supported tag.

## Stock application, optional plugins

This image contains the unchanged official Linux/amd64 **SageTV 9.2.17** release.
The OS and release download are hash-pinned. Sage.jar, stock FFmpeg and native
libraries are checked at build, startup and after plugin staging. Add-ons are
not baked in, and no EPG importer is selected. Use the normal SageTV plugin
manager for an optional hardware-capable FFmpeg plugin or other add-ons.
Stock FFmpeg is not replaced; GPU libraries alone cannot give it new encoders.
No plugin, GPU or NVIDIA runtime is required for ordinary stock server boot.

`VERSION`, if supplied, must be 9.2.17 or v9.2.17. This image does not download a
different Core into persistent appdata on startup. Future official releases
need an updated pin, matching image and affected qualification. Existing
non-GPU images retain their original version-selection behavior.

## Build / validate

From the repository root:

```sh
python3 buildJava11Gpu.py build
python3 -m unittest discover -s sagetv-server-java11-gpu/tests -v
python3 sagetv-server-java11-gpu/tests/runtime.py --image sagetvopen/sagetv-server-java11-gpu:latest --output /tmp/sagetv-gpu-runtime.json
python3 buildJava11Gpu.py template
```

Or build directly: `docker build -t sagetvopen/sagetv-server-java11-gpu sagetv-server-java11-gpu`.
The optional `--target debug` image includes GPU/native diagnostic tools and
a compiler for the isolated PNG probe; it is not the normal runtime target.
Unit tests need Python 3.12+; the build image supplies Python itself. When the
runtime test runs inside a reusable Docker development container, pass
`--runner-container NAME` so it can attach only its owned test network.
The runtime test uses only its uniquely labelled disposable container/volume,
never a production server or recording. It does not certify actual GPUs.
See [validation results/limits](VALIDATION.md).

## Configuration and first boot

Use **new, separate appdata**, initially empty. `/opt/sagetv/server` is seeded
only when empty. Mismatching existing Core files are preserved and refused,
not overwritten or silently downgraded. Back up any existing server before a
separately planned migration; never run two instances against the same appdata.

| Setting | Default / behavior |
| --- | --- |
| PUID / PGID | 99 / 100; SageTV and its encoder children run non-root |
| JAVA_MEM_MB | 1024 |
| TZ | UTC; set the site's timezone explicitly |
| OPT_SETPERMS | Y; set N to retain already-managed appdata ownership |
| JAVAOPTS | Optional whitespace-separated Java arguments; not shell-evaluated |
| sagesettings | Existing administrator script read as the non-root account; supports JAVAMEM, JAVAOPTS, HEADLESS |
| `/opt/sagetv` | Persistent application/configuration/plugin state |
| `/var/media`, `/var/mediaext` | Existing media path conventions |
| `/var/tv` | Dedicated recording location if configured in SageTV |

Use host networking or a correctly configured custom LAN IP for discovery.
**Do not start a second host-network SageTV against ports already used by the
existing server.** Use a separate test host/IP and dedicated recording writes.
No Docker socket, privileged mode or blanket host-device/share mount is needed.
Protect credentials/configuration and schedule host driver/daemon changes with
other users. TLS verification stays enabled; a private Java trust store may be
configured explicitly with JAVAOPTS if the administrator requires one.

## Intel / AMD

The **host** must have a kernel/firmware supporting the actual GPU. Expose the
required `/dev/dri` render device(s). The image provides iHD/libva/VPL userspace
for supported Intel VAAPI/QSV and Mesa VAAPI for supported AMD devices. Startup
adds the mapped devices' numeric groups to the actual non-root process; host
and container video/render group numbers need not match.

Example Compose configurations:

```sh
# Inspect configuration first; do not launch alongside conflicting host ports.
docker compose -f compose.yaml config
docker compose -f compose.yaml -f compose.dri.yaml config
# When ready on an isolated host/IP:
docker compose -f compose.yaml -f compose.dri.yaml up -d
```

Select the correct node with `DRI_DEVICE=/dev/dri/renderD129` if needed. Do not
force Intel's iHD driver on AMD. Older Intel/AMD generations and codec profiles
may need other supported stacks or lack the required hardware features.

## NVIDIA

Install the compatible GPU driver and NVIDIA Container Toolkit/integration on
the **host**, not inside this image. Select an explicit GPU UUID and enable
`compute,video,utility` library capabilities. Do not enable NVIDIA runtime on
CPU-only or Intel/AMD hosts. `nvidia-smi` alone is not an NVENC/NVDEC test.

```sh
export NVIDIA_GPU_UUID=GPU-REPLACE_WITH_YOUR_UUID
docker compose -f compose.yaml -f compose.nvidia.yaml config
docker compose -f compose.yaml -f compose.nvidia.yaml up -d
```

Older cards require a driver branch still supporting them; a newer container
cannot fix an unsupported host driver or a GPU bound to a VM. NVIDIA device
access/library injection must also work for the non-root encoder process.

## Unraid

Generate/use `unRAID/sagetvopen-sagetv/sagetv-server-java11-gpu.xml`. Keep the
old template and appdata untouched. Default privileged mode is OFF. For Intel/
AMD, add the available render device mapping in the template editor; it is not
unconditionally mapped so no-GPU installations remain possible. For NVIDIA,
use Unraid's supported host NVIDIA integration, enable its runtime and set the
GPU UUID plus `NVIDIA_DRIVER_CAPABILITIES=compute,video,utility`.
Choose a unique LAN IP for simultaneous test/production servers. Do not assign
their capture tuners to both servers. Optional Web UI exists only after the
user installs a web-server plugin through the normal manager.

## Lifecycle and compatibility

Tini and a bounded supervisor forward stop signals and reap children. Official
plugin StageCleaner, pre-start hooks and restart/restartsvc requests are kept.
Container launch code lives outside the unchanged SageTV distribution. The
verified original ImageLoader is preloaded for the JVM to avoid the embedded
PNG 1.2 / modern global PNG 16 symbol conflict; no global preload, Core rebuild,
PNG asset normalization or stock binary replacement is performed.

Host driver/kernel support, OS userspace and plugin hardware support are
separate layers. No claim is made that every GPU/codec or every Docker Desktop/
VM platform works. Test actual decode/filter/encode and output playback on each
vendor before advertising it as qualified.

References: [NVIDIA host setup](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html),
[NVIDIA library/device selection](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/docker-specialized.html),
[Docker Compose GPU support](https://docs.docker.com/compose/how-tos/gpu-support/),
[Intel media driver](https://github.com/intel/media-driver),
[Unraid GPU routes](https://docs.unraid.net/guides/frigate-on-unraid/).
