# GPU image validation

## Exact committed-image release check, 2026-12-19

The draft-PR source at `c9efcce` built as an isolated production image with
ID `sha256:c964ed0bf03ce35f26f45f4ae28bae5006c3d8ca8f29c213bb064698afc934d0`.
Its eight real no-GPU stock runtime gates, protected-file check, original PNG
negative/positive probe, and non-root synthetic-device open pass. Source tests
ran 26 with one host-specific symlink skip; checker tests passed 18/18. Base,
DRI and NVIDIA Compose syntax passes with an explicit NVIDIA UUID supplied for
the latter. The packaged checker correctly reports NOT_TESTED without a mapped
GPU. This is exact-image runtime/native qualification, not a new physical GPU
or client playback result. The previously recorded Intel, RX5500 and RTX2060
rows retain their exact scopes. Only documentation changed after the last
runtime-source commit (`b58d4be`). Registry publication remains with the
maintainer; no image has been published by this check.

## Publication refresh,2026-12-09

PUBLISH-002 rebuilds the ordinary stock target (no experimental Mesa layer).
Affected source/version/WSL-isolation tests:26 with one platform-specific skip;
checker tests:18 pass. The rebuilt image passes all8 isolated real no-GPU stock
gates: boot, protected/non-root files, stock CPU transcode, discovery, restart
hooks, restart, graceful stop and mismatched-stock refusal. One initial host
controller failed because console redirection locked its own `.log` destination;
the corrected distinct console/report paths pass, not a server retry fix.
Current checker1.1.3 includes bounded partial timeout evidence and sufficient
temporal-filter fixture headroom without relaxing the decoded-frame gate.
The rebuilt image also repeats the isolated PNG negative/positive ABI gate
(exit6 without scoped preload, exit0 with it), byte-verifies protected files,
and proves UID99 retains synthetic device GID65432 with an actual device open.
The test-writable predicate remains false despite successful open; it is not
used as the access oracle. These are native ABI/group tests, not GPU playback.
Native Linux RX5500's independently installed12PASS/1UNSUPPORTED pipeline
result is retained in GPU_TEST_RESULTS.md, not inferred from this CPU rebuild.
WSL examples are explicit opt-in and existing Linux/Unraid defaults unchanged.
User requests updating upstream PR1 only; Ken retains Docker Hub publication.

## Current default — blank VERSION, GPU-UPSTREAM-004

The user refined the earlier review policy: VERSION is blank/unset by default.
Fresh empty appdata selects latest stable; Docker updates/restarts preserve an
existing verified official release without a latest lookup. Explicit latest or
an exact version remains available. The historical GPU-UPSTREAM-003 results
below retain their original latest-by-default policy and test image.
The current README/table and template are authoritative for the new default.

Completed Intel and RTX2060 plugin/client/pipeline/filter/runtime-rate/recovery
and timing evidence is consolidated in [GPU_TEST_RESULTS.md](GPU_TEST_RESULTS.md).
That document separates new-image Intel worker proof, existing-image Intel
plugin/client results and actual new-image NVIDIA end-to-end qualification.
It does not seed plugins or claim later official releases repeat the GPU matrix.

Affected current validation passes:23 Linux container/source/update unit tests
and11 GPU-checker unit tests,8 real stock runtime gates,10 real official-release
adoption/update/offline/locking/staging gates, original PNG negative6/positive0,
and non-root UID99/GID65432 actual device-open checks. Base/DRM/NVIDIA Compose
configurations and source/generated Unraid template parity pass. A transient
official archive outage in one repeat is recorded as a failed attempt, not an
application pass; the complete subsequent ten-row run passes. An incomplete
JAR-only staging stimulus correctly refused mixed old/new official binaries;
staging the matching official protected files passes. No Core guard was relaxed.

Final packaged image index:
`282dfac80dedb7adad6904f1488237e066800857adc0a5e2b0cbaadf406b029c`.
Lifecycle/native/update runs use the same OS/launcher/stock payload before the
final checker-only consolidation; final-image source/unit/package checks cover
that last source-layout change. No production server/image is replaced.

### Standalone plugin-independent GPU checker

The command now lives directly in `gpu-check/` within this Docker target, at
the user's request: no separate project/repository or source-mirror step.
Python orchestrates the checks; an isolated compiled Ubuntu FFmpeg8.0.1 engine
performs actual hardware work. Its libraries/environment never enter SageTV's
playback PATH or replace original FFmpeg. No plugin is installed to run it.

- Actual idle Ubuntu RTX2060 / driver620.73.04 run:9 hardware pipelines pass,
  H264/HEVC encode, MPEG2/H264 decode, GPU scale, YADIF/BWDIF CUDA deinterlace,
  combined hardware decode-scale-encode and decode-deinterlace-encode.
  Each produces30 frames; encoded outputs independently decode30 frames.
- AV1 NVENC is explicitly UNSUPPORTED on this tested device/driver, not PASS.
  The initial command classified that rejection as FAIL; the corrected status
  distinguishes explicit encoder-feature rejection from missing-driver/init
  failures. A second real run exits0 with9PASS/1UNSUPPORTED/no failed pipelines.
- The tested diagnostic image is9c419427. Final282dfac8 changes only docs/test
  packaging/consolidation; checker and private-engine bytes are unchanged.
  Diagnostic process runs non-root UID999 in the isolated throwaway container,
  without server appdata/recording mounts or network. This is not a new plugin/
  client playback matrix or an upgrade of the commissioned9.2.17 server.
- All four finite synthetic fixtures pass on the private engine. No-GPU reports
  NOT_TESTED/exit2; an expected-but-unmapped GPU reports FAIL/exit1. Merely
  listing an encoder or running nvidia-smi is not hardware PASS. NVIDIA's
  optional DRM node does not falsely fail a successful CUDA UUID route.
- Ordinary CLI cannot perform the plugin's in-place bitrate reconfiguration:
  that row stays NOT_TESTED here. The separately measured QSV/NVENC high/low/
  recovery results remain in GPU_TEST_RESULTS.md, not inferred from this test.
- No new Intel checker run while the shared host records; AMD absent. Those
  checker rows remain untested, distinct from earlier Intel pipeline proof.
  `.225` stock20 hashes and original server image/start identity remain equal
  before/after. Guarded owned container/image/staging cleanup passes.

Unraid has expected-path settings/examples for Intel/AMD and UUID/runtime for
NVIDIA. Intel/AMD still require an actual Device mapping or `--device=...` in
Extra Parameters. No empty Device configs are seeded: Unraid's command builder
can emit invalid empty device arguments even for optional fields. Template
variables alone do not expose hardware; the checker detects missing mappings.

## 2026-12-05 — maintainer review / official update policy

Ken/jusjoken's review is addressed without changing any inherited image lane.
The default is now VERSION=latest on container start, with an explicit official
version override. The single baked fallback pin is9.2.18, not a production lock.
The Unraid overview is shorter, appdata reuse is explained, recording storage
uses `/mnt/user/sagemedia/tv`, and generated XML matches its source template.
The README explains the standalone build helper, legacy-launcher differences,
manager-owned add-ons and narrowly scoped original-ImageLoader preload risk.

Affected validation on the new local production image
`7598eb558ce8ea7814e0ef3d2f5f2be5c2fe4c8dfe57358003502bb60e6333cd`:

- 17 Linux unit/source/update tests pass (no skips): official release/tag/digest
  selection; bad archives and unsafe paths; existing-appdata adoption; backup,
  rollback and site-state preservation; offline and exact-version boundaries;
  no automatic downgrade/reinstall; template parity and optional GPU routes.
- 8 actual isolated runtime gates pass on official9.2.18: no-GPU/non-root boot,
  all20 protected files, stock software encode/decode, real TCP/UDP discovery,
  official StageCleaner/hooks/JVM restart, container restart, graceful stop and
  altered throwaway Core refusal without overwrite.
- 7 actual isolated upgrade/lifecycle gates pass: adopt real official9.2.17,
  upgrade to latest9.2.18 with verified bytes and backup, preserve Wiz.bin byte-
  for-byte before JVM start plus settings and unrelated plugin marker, boot
  latest, refuse concurrent GPU-container appdata use, boot verified cache with
  networking disabled, refuse an unavailable explicit version, and boot again
  with preserved stock/site state. The plugin marker is a preservation fixture,
  not a claim of a new plugin-manager install/removal test.
- Actual9.2.18 native PNG negative/positive still reproduces the conflict
  (exit6) and correction (exit0) using the unchanged official ImageLoader.
  A separate existing toolchain compiled the probe; no compiler entered the
  production image. UID99 retains synthetic GID65432 and actually opens the
  mode0660 container-private test node. This is not a hardware GPU claim.
- All owned test containers, volumes and networks are removed. Existing servers,
  host drivers, media and production appdata are untouched; no registry push.

Official9.2.18 archive SHA256:
`563d93fed15bcd26e3c12c7dca4e8e0ac05eccacdc495c08030030ebb8a52edd`;
Sage.jar SHA256:
`5253f6a21259954045d0bf0e5b9ba33049fd19b58ac36ee0667b03e65562e13a`.
The verified installed manifest, rather than a hardcoded image label, is used
after upgrades and plugin staging. Latest checks GitHub only at container start,
not every plugin-requested JVM restart. No unchecked download fallback is used.

Separate subsequent9.2.17 qualification, completed before this review update:
RTX2060/Turing on Ubuntu with driver620.73.04, actual plugin-manager install/
update, Non-Pro playback/seek/captions/audio and Chromium/WebKit hardware
pipelines, deinterlacing/selectable routes, failure/recovery and measured in-
place H264 bitrate changes pass to recorded scope. Intel VAAPI/QSV full pipelines
on Unraid pass the earlier isolated scope below; those used a manager-owned
runtime as a read-only external fixture, not a seeded plugin. This review's
9.2.18 CPU/native/upgrade gates do not relabel those older hardware results as
a repeated9.2.18 GPU/client matrix. The subsequently completed native-Linux
RX5500 result is recorded in GPU_TEST_RESULTS.md and does not certify AMD on
Unraid. Other claimed-but-untested host/vendor combinations remain
pre-registry release gates. Plugin-manager removal was not tested and is not
required for the Beta image release. Ken's
independent Placeshifter connection also does not imply all-format certification.

Reproduce the additional upgrade test (use your own verified prior image):

```sh
python3 sagetv-server-java11-gpu/tests/upgrade.py --image sagetv-gpu-test --old-image YOUR_VERIFIED_9_2_17_GPU_IMAGE --output /tmp/sagetv-gpu-upgrade.json
```

## 2026-12-04 — original qualification (historical exact scope)

Status: implementation available for **draft upstream review**, not a published
container release or universal hardware certification. All existing upstream
files, shared bases, Java8/11/16 and OpenDCT targets remain unchanged.

## Qualified scope

- Production and diagnostic images build on the pinned Ubuntu 26.04 base.
  Production image observed locally: 240,298,649 bytes; OS Java 11.0.33.1.
  Validation image index 353fd9a8 / config 4bc5fb62 records the pre-commit source
  as `def2570b-plus-gpu-worktree`; no registry push or production replacement.
  Final staged Git-tree build also passes all 8 runtime rows: image index 9838f569 /
  config a32af81e. Launcher and OS-package inventory SHA256s exactly match the
  earlier hardware-tested image; the image digest changes with build metadata.
- Official 9.2.17 archive SHA256
  `4b5494ed718c37e18b0ebb41d8e53f9b0ac891d712baf2fea9bb8de35e568095`;
  Sage.jar SHA256
  `d76ded981b9bc51e25b9cec821b6abeb771b46c2996dc45e453349b5e703fcb0`.
  All 20 protected JAR/native/original FFmpeg files verify unchanged.
- Seven unit/source tests pass: exact download/JAR/manifest, hostile archive
  paths/links, absence of add-on/kernel-driver substitutions, group/hook/loader
  contract, optional vendor configurations and deterministic template/default
  production target. These are not hardware tests.
- Eight real isolated Docker runtime rows pass: no-GPU boot; non-root UID 99 and
  stock hashes; actual stock FFmpeg software encode/decode of a generated TS;
  TCP services and STV UDP discovery; official StageCleaner/pre-start hook/JVM
  restart; persistent container restart; graceful stop (exit 0); modified throwaway
  Core refusal (exit 31) without overwriting it. Restart-marker stimuli are synthetic,
  not a claim of installing an actual third-party plugin through the manager.
- Isolated native PNG diagnostic: original ImageLoader fails to decode after
  global system PNG 16 (exit 6), then decodes successfully when the same original
  library is preloaded (exit 0). Original binary hashes remain unchanged.
- Synthetic mapped GID 65432 is retained by the actual UID 99 Java process. This
  models group mapping, not a GPU. The initial `test -w` predicate returned
  false even though that same account successfully opens the mode 0660 device.
  The corrected positive gate requires a real open, not that predicate.
  Actual Unraid GPU pipelines below independently test the real boundary.
- Separate real stock MiniClient GFX connection to the fresh image: 17 completed
  frames, 35,293 GFX events, no disconnect/transport error, then 20 stock hashes verify.
  Existing external client code is a test peer, not installed in the image.
  This proves initial stock STV generation/native startup, not a visual SageMC/
  every-theme or physical playback matrix.
- Actual Unraid test instance is nonprivileged/UID 99, isolated from recordings
  and existing clients. Intel VAAPI and QSV each successfully generate input and
  perform hardware decode → hardware scaling → hardware encode; each resulting
  H.264 320x180 stream has 90 decoded frames. All 20 stock hashes verify before/after. A runtime
  already installed by another stock test server's plugin manager was mounted
  read-only solely as an external FFmpeg test fixture, not installed or seeded
  into this server. Subsequent workers also use the JVM's original ImageLoader
  preload/library path and account-based group handoff.
  Host kernel 6.18.58-Unraid, Intel PCI 8086:46d1. Final full pipelines also pass
  through a container-private alias of the real device with GID 65432/mode 0660;
  actual non-root worker open and supplemental groups verified, without changing
  the host device permissions. This is stronger than inferring access from a
  world-writable host node or a numeric-group printout alone.
- Docker Compose base, explicit DRM override and explicit NVIDIA UUID reservation
  parse successfully. Generated Unraid XML matches its source template. This is
  configuration validation, not a completed Unraid Community Apps import or
  proof of NVIDIA access.

Every created test container/network/volume is uniquely owned and removed.
The temporary Unraid image was removed after its sole test instance finished.
Existing SageTV servers were not restarted or modified; no tuner was assigned,
recording interrupted, appdata migrated or host GPU driver changed.

## Limits before release qualification

- Native Linux RX5500 and the scoped Windows185 WSL RX5500 mixed
  software-MPEG2-decode/hardware-H264-encode pipelines are measured in
  GPU_TEST_RESULTS.md. Full-GPU MPEG2 and in-place VAAPI bitrate remain
  unqualified on that Windows driver. Other untested host/vendor combinations
  remain pending. Subsequent RTX2060 results are scoped above, not all-card
  NVIDIA certification or a rerun on every future official SageTV release.
- Actual normal-manager install/update and physical Non-Pro/browser playback/
  seek inside the new image now pass on Ubuntu/RTX2060. Actual manager removal
  was not tested and is not a Beta image release gate. External Intel worker
  success and StageCleaner tests do
  not substitute for an Intel plugin-manager end-to-end row.
- Full SageMC/theme and physical client playback, unavailable GPU/codec fallback
  through a chosen plugin, and a backed-up existing-appdata migration are not
  promoted to PASS by the clean-start tests. No live migration is supplied.
- No NVIDIA runtime, device or plugin is mandatory for CPU-only boot. Hardware
  availability is bounded by the host kernel/driver, codec and selected plugin.

## Observer corrections retained

### Windows-hosted WSL / checker1.1.1 qualification2026-12-06

The explicit Windows226 profile is qualified separately from native Linux/
Unraid. RTX2060 CUDA/NVENC executes15 pipelines (14PASS/AV1 unsupported);
D3D12 VAAPI executes13 (6PASS/4FAIL/3UNSUPPORTED). Native Windows D3D12VA MPEG2
hardware frames pass separately; WSL MPEG2 profile rejection, GPU VPP crashes
and HEVC timeout remain explicit. Actual normal-manager plugins, Non-Pro and
Chrome/WebKit qualify advertised NVENC routes and safe VAAPI encode-only
fallback, with stock hashes, settings, tuner release and final idle verified.
26 container/update/WSL tests (one host-platform skip) and15 portable/packaged
checker tests pass. Checker-only image111 matches installed source bytes;
legacy Dockerfile/rootfs/Compose/Unraid defaults are unchanged. See repository
`artifacts/results/GPU-CHECK-002/{RESULT.md,QUALIFICATION.json}` and sibling
container `artifacts/results/STOCK-011/{RESULT.md,FINAL_STATE.json}`. This does
not promote earlier interrupted attempts, AMD, other cards or publication.

An initial runtime fixture was created as root and checked stale Docker health
before a new JVM PID. The corrected test creates plugin-owned fixture files as
UID 99, requires a new PID and a live socket; all affected rows then pass.
An initial copied legacy template script contained upstream CRLF and failed in
the Linux test staging. Instead of changing any legacy line endings or script,
the final change adds the independent portable `buildJava11Gpu.py` helper.
Default Docker target now explicitly remains production; diagnostics are opt-in.

Reproduction commands are in README.md. Test output paths must be unique and
private. No production state, credentials, raw media, or downloaded binaries
are included in the source contribution.
