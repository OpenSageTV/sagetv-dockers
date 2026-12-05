# GPU image validation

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

-17 Linux unit/source/update tests pass (no skips): official release/tag/digest
  selection; bad archives and unsafe paths; existing-appdata adoption; backup,
  rollback and site-state preservation; offline and exact-version boundaries;
  no automatic downgrade/reinstall; template parity and optional GPU routes.
-8 actual isolated runtime gates pass on official9.2.18: no-GPU/non-root boot,
  all20 protected files, stock software encode/decode, real TCP/UDP discovery,
  official StageCleaner/hooks/JVM restart, container restart, graceful stop and
  altered throwaway Core refusal without overwrite.
-7 actual isolated upgrade/lifecycle gates pass: adopt real official9.2.17,
  upgrade to latest9.2.18 with verified bytes and backup, preserve Wiz.bin byte-
  for-byte before JVM start plus settings and unrelated plugin marker, boot
  latest, refuse concurrent GPU-container appdata use, boot verified cache with
  networking disabled, refuse an unavailable explicit version, and boot again
  with preserved stock/site state. The plugin marker is a preservation fixture,
  not a claim of a new plugin-manager install/removal test.
-Actual9.2.18 native PNG negative/positive still reproduces the conflict
  (exit6) and correction (exit0) using the unchanged official ImageLoader.
  A separate existing toolchain compiled the probe; no compiler entered the
  production image. UID99 retains synthetic GID65432 and actually opens the
  mode0660 container-private test node. This is not a hardware GPU claim.
-All owned test containers, volumes and networks are removed. Existing servers,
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
a repeated9.2.18 GPU/client matrix. AMD, other untested host/vendor combinations
and actual plugin-manager removal remain pre-registry release gates. Ken's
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

- AMD actual hardware pipelines and other untested host/vendor combinations
  remain pending. Subsequent RTX2060 results are scoped above, not all-card
  NVIDIA certification or a rerun on every future official SageTV release.
- Actual normal-manager install/update and physical Non-Pro/browser playback/
  seek inside the new image now pass on Ubuntu/RTX2060. Actual manager removal
  remains separate. External Intel worker success and StageCleaner tests do
  not substitute for an Intel plugin-manager end-to-end row.
- Full SageMC/theme and physical client playback, unavailable GPU/codec fallback
  through a chosen plugin, and a backed-up existing-appdata migration are not
  promoted to PASS by the clean-start tests. No live migration is supplied.
- No NVIDIA runtime, device or plugin is mandatory for CPU-only boot. Hardware
  availability is bounded by the host kernel/driver, codec and selected plugin.

## Observer corrections retained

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
