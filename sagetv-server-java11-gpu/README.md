# Stock SageTV Server — Java11 GPU image

An opt-in Ubuntu 26.04 LTS / maintained Java 11 sibling to the existing
`sagetvopen/sagetv-server-java11` image. Existing images and their shared base
are not changed. Container/Unraid name: `sagetvopen-sagetv-server-java11-gpu`.
The source is under review; no new Docker Hub image is published by this PR.
Build locally for qualification until the maintainer publishes a supported tag.

## Stock application, optional plugins

This image runs the unchanged official Linux/amd64 SageTV release. Like the
existing Docker images, it supports explicit **VERSION=latest** and official
version numbers, but the default is now **blank/unset**:

| VERSION | Fresh, empty appdata | Existing installation / Docker update or restart |
| --- | --- | --- |
| Blank/unset (default) | Install latest official stable, with verified baked offline fallback | Keep the installed official release; no latest-release lookup or automatic replacement |
| latest | Install latest official stable | Check for and apply official stable updates at container start |
| Exact release, e.g. v9.2.18 | Install that official release | Select that release explicitly, with backup before a change |

A Docker image update is therefore not a SageTV update unless requested.
A plugin-requested JVM restart does not check latest. The launcher never changes
the administrator's VERSION setting. If an existing Docker/Unraid configuration
already contains latest, clear that field to select keep-installed behavior;
changing the image default does not erase an explicit existing setting.
The OS is digest-pinned; official release archives are SHA256-verified. Sage.jar, stock FFmpeg and native
libraries are checked at build, startup and after plugin staging. Add-ons are
not baked in, and no EPG importer is selected. Use the normal SageTV plugin
manager for an optional hardware-capable FFmpeg plugin or other add-ons.
Stock FFmpeg is not replaced; GPU libraries alone cannot give it new encoders.
No plugin, GPU or NVIDIA runtime is required for ordinary stock server boot.

The image carries a verified fallback release, currently 9.2.18. Its sole
build-time pin is `stock-release.json`; it is not a production version lock.
New stable releases do not require editing the Dockerfile or rebuilding the
image. GitHub's official release-asset SHA256 verifies newer downloads; a
release lacking a digest is refused unless it exactly matches the baked pin.
No third-party binary source or unchecked download fallback is used.

If the release service is unavailable, explicit latest starts the verified installed
release, or the baked release on a fresh install. An unavailable explicit
version is not silently substituted. A bad checksum or modified stock binary
is an error, not an offline fallback. The selected release and protected-file
manifest persist in `server/.sagetv-gpu-stock/`; runtime checks use that manifest,
not an obsolete image-version label. Inspect its `release.json` for the actual
running release. No automatic downgrade occurs with latest; an explicit older
VERSION is administrator-directed and needs a database-compatible backup.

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

For a **first test**, use new, separate appdata. Existing official appdata can
also be reused: back it up, stop the old container, preserve the same container
media paths, and leave VERSION blank to keep the installed release. The
installer independently verifies official binaries before adopting them. A
bounded read of the JAR version supplies only a lookup hint, never proof: all
protected files must match an independently verified official distribution.
First adoption of a release absent from the baked/installed manifest requires
network access to verify that release, not to upgrade it. Once qualified,
set VERSION to latest only if automatic updates are wanted.
Unrecognized or modified Core files are preserved and refused, not patched.
Only one server may use an appdata directory at a time. The GPU lane retains
an advisory lifetime lock; the older image does not honor it, so stopping the
old container remains necessary.

Before an official upgrade, affected distribution files, Wiz.bin and
Sage.properties are backed up under `server/backups/gpu-update-VERSION-*/`.
The live database/settings, local sagesettings and unrelated installed plugin/
theme files are retained. Ordinary stock-distribution files can change with
an official upgrade; the backup preserves their previous versions. A failed
file-copy/state-write operation restores the affected previous files. A host
power loss during installation can require manual restoration from the backup;
do not restart repeatedly or delete it. These backups are not a substitute for
a full offline appdata backup or a promise that every legacy customization is
compatible. No recording, EPG, plugin configuration or media-path migration is
performed automatically.

| Setting | Default / behavior |
| --- | --- |
| PUID / PGID | 99 / 100; SageTV and its encoder children run non-root |
| JAVA_MEM_MB | 1024 |
| VERSION | Blank/unset default: latest for fresh appdata, keep installed on Docker updates/restarts; explicit latest or exact version overrides |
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

The template includes optional **Intel expected device path** and **AMD expected
device path** entries, blank by default, plus **NVIDIA GPU UUID**. The Intel/AMD
variables tell the checker which vendor/node you expect; they do **not** map
hardware. Also add an Unraid Device entry or the shown Extra Parameters for the
actual installed GPU. Do not map the same node twice.

| GPU | Unraid setting / device-path example | Required host setup |
| --- | --- | --- |
| Intel VAAPI/QSV | Expected path `/dev/dri/renderD128`; also add Device `/dev/dri/renderD128` or Extra Parameters `--device=/dev/dri/renderD128` | Supported Intel kernel driver/firmware; actual node may differ |
| AMD VAAPI | Expected path `/dev/dri/renderD129`; also add Device `/dev/dri/renderD129` or Extra Parameters `--device=/dev/dri/renderD129`; node may be renderD128 | Supported AMD kernel driver/firmware; `/dev/kfd` is not needed for this VAAPI path |
| NVIDIA NVENC/NVDEC | No manual Device field: GPU UUID `GPU-your-actual-UUID`, Extra Parameters `--runtime=nvidia`, capabilities `compute,video,utility` | Unraid-supported NVIDIA host driver/runtime injection; nodes such as `/dev/nvidia0`, `/dev/nvidiactl`, `/dev/nvidia-uvm` and matching libraries are supplied by the runtime |

The same examples appear in the template's settings-page Notes/Overview and
field descriptions. Host numbering is not a vendor identifier. Inspect
`/sys/class/drm/renderD*/device/vendor` (`0x8086` Intel, `0x1002` AMD) and
`ls -l /dev/dri` to select the right node. Add other DRM nodes only when your
selected application path actually requires them. An intentionally broader
`/dev/dri` mapping is possible, but exposes every GPU in that directory.
NVIDIA device mappings alone do not inject its video libraries; use the
[NVIDIA runtime selection mechanism](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/docker-specialized.html).
Leave all optional GPU selections blank for CPU-only operation; a nonexistent
Device mapping stops Docker before this image can start.
No blank Device entries are pre-seeded: Unraid's template command generator
can emit `--device=''` for those, even when marked optional. A blank expected-
path variable is harmless; setting one without mapping its device makes the
checker report the missing mapping instead of falsely passing.

## Plugin-independent GPU check

The image includes `sagetv-gpu-check`, maintained directly in this target's
`gpu-check/` folder with its own focused unit tests. No SageTV
plugin is required. It inventories exposed hardware and runs bounded synthetic
decode/filter/encode tests with a **private diagnostic engine**, outside the
stock distribution and outside playback PATH. It does not install/configure a
plugin or make SageTV use hardware automatically.

```sh
docker exec sagetvopen-sagetv-server-java11-gpu sagetv-gpu-check --inventory
docker exec sagetvopen-sagetv-server-java11-gpu sagetv-gpu-check --json
docker exec sagetvopen-sagetv-server-java11-gpu sagetv-gpu-check --device /dev/dri/renderD128
docker exec sagetvopen-sagetv-server-java11-gpu sagetv-gpu-check --vendor nvidia
```

Run on an idle test system: synthetic GPU work can compete with playback.
The checker drops to the actual `sagetv` account, reports UID/GIDs and device
access, tests available VAAPI/QSV/NVDEC/NVENC paths, verifies produced frames,
and distinguishes PASS/FAIL/UNSUPPORTED/NOT_TESTED. CPU-only reports no GPU,
not hardware PASS. Stock FFmpeg remains byte-for-byte official; the diagnostic
engine at `/opt/sagetv-gpu-check/engine/bin/ffmpeg` is never used by the server.
Read [the checker guide](gpu-check/README.md) for exact scope and exit codes.
This smoke test does not replace actual plugin/client qualification or the
separate measured in-place bitrate-change test.

## Lifecycle and compatibility

Tini and a bounded supervisor forward stop signals and reap children. Official
plugin StageCleaner, pre-start hooks and restart/restartsvc requests are kept.
Container launch code lives outside the unchanged SageTV distribution. The
verified original ImageLoader is preloaded for the JVM to avoid the embedded
PNG 1.2 / modern global PNG 16 symbol conflict; no global preload, Core rebuild,
PNG asset normalization or stock binary replacement is performed.

An independently installed/staged official update can be recognized without
reverting it: after StageCleaner/hooks, every protected file must match the
verified official target before its manifest is refreshed. An arbitrary JAR,
mixed or modified natives, or a version string alone is never accepted.
Blank VERSION then keeps that verified installed release on the next Docker
restart. Explicit version selections are still enforced. This does not add a
new in-STV server installer: the stock GitHub option inspected here checks for
new-release notifications. STV/theme and full server updates are distinct.

This loader ordering is intentionally narrow and remains the main native-ABI
maintenance risk. It applies to the verified stock ImageLoader in the SageTV
JVM's environment, not `/etc/ld.so.preload`, host processes or a replacement
library. Existing administrator LD_PRELOAD/LD_LIBRARY_PATH entries are retained.
The PNG negative/positive probe and actual initial STV rendering must be rerun
when the Ubuntu/native/font stack changes. New application releases still need
affected qualification; latest is an update policy, not all-version certification.

## Maintainer build/publish integration

The existing `buildDockers.sh` and `buildTemplates.sh` remain unchanged; they
still build/publish only their original targets. `buildJava11Gpu.py build`
builds this isolated target (no push), and `buildJava11Gpu.py template --date
YYYY-MM-DD` renders only the GPU `.xml.hbs` source into its matching Unraid XML.
There is no new CI/publish workflow or automatic registry publication. The
maintainer can call these two commands from the existing release process, then
review and explicitly push `sagetvopen/sagetv-server-java11-gpu:latest` when ready.
Keeping the OS digest current and rerunning affected gates remains image
maintenance; refreshing `stock-release.json` only refreshes the fresh/offline
fallback, not every production SageTV update.

Unlike the legacy shared base, this lane uses its own small Tini/supervisor/
launcher. It does not auto-install legacy native add-ons or silently import a
Vibe Core. It **does** include official stock FFmpeg; it does **not** bundle a
modern hardware FFmpeg replacement or application plugins. Such add-ons use
SageTV's plugin manager. NVIDIA kernel drivers/toolkit remain host-managed.

Host driver/kernel support, OS userspace and plugin hardware support are
separate layers. No claim is made that every GPU/codec or every Docker Desktop/
VM platform works. Test actual decode/filter/encode and output playback on each
vendor before advertising it as qualified.

Completed Intel and RTX2060 pipeline/filter/client/rate/recovery results and
their exact boundaries are consolidated in [GPU test results](GPU_TEST_RESULTS.md).

References: [NVIDIA host setup](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html),
[NVIDIA library/device selection](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/docker-specialized.html),
[Docker Compose GPU support](https://docs.docker.com/compose/how-tos/gpu-support/),
[Intel media driver](https://github.com/intel/media-driver),
[Unraid GPU routes](https://docs.unraid.net/guides/frigate-on-unraid/).
