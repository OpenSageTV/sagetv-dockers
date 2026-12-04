# GPU image validation — 2026-12-04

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

- AMD and NVIDIA actual hardware pipelines are **not yet tested**. Their
  userspace/configuration routes are supplied, not certified across all cards.
- A full normal-manager install/update/remove of the optional hardware plugin
  **inside this new image**, followed by actual client playback/seek, remains
  a separate integration gate. External hardware-worker success and real
  StageCleaner tests do not substitute for that end-to-end row.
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
