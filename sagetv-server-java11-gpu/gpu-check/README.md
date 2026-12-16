# sagetv-gpu-check

Standalone, plugin-independent Linux GPU diagnostics for stock SageTV containers.
No SageTV API, plugin registration, network download, capture tuner or recording
is used. Nothing in `/opt/sagetv` is changed. Tests are opt-in, finite synthetic
workloads; do not run them during performance-sensitive playback/recording.

The container bundles a separately named Ubuntu diagnostic FFmpeg engine under
`/opt/sagetv-gpu-check/engine/`. It is **not** on PATH, never replaces stock
FFmpeg, and is not selected by SageTV/MIM. Its results qualify that engine and
the exposed GPU/driver only, not every plugin build or production feature.

```sh
docker exec CONTAINER sagetv-gpu-check --inventory
docker exec CONTAINER sagetv-gpu-check --json
docker exec CONTAINER sagetv-gpu-check --device /dev/dri/renderD128 --json
docker exec CONTAINER sagetv-gpu-check --vendor nvidia --json
```

Default: test every discovered Intel/AMD render node and visible NVIDIA GPU,
sequentially. The command drops root to the container's `sagetv` account when
available, recording actual UID/GIDs and device open results. `--inventory`
performs no encoding. Text is the default; `--json` is machine-readable. Exit
0 means no failed tests, 1 means an attempted test failed, 2 means no hardware
pipeline passed (including CPU-only or missing diagnostic engine).

Each path records PASS, FAIL, UNSUPPORTED or NOT_TESTED, command arguments,
bounded diagnostics, elapsed time and decoded-frame verification. Results cover
available H.264/HEVC/AV1 encoders, MPEG-2/H.264/HEVC hardware decoding, GPU scaling,
filter-Off round trips, hardware YADIF/BWDIF where available, and explicitly
labelled Software YADIF/BWDIF plus Hardware encode. Interlaced fixtures use
different temporal fields, not only an interlace metadata flag. Encoded output
must pass independent strict decoding (`-xerror -err_detect explode`).
Unsupported engine features are explicit;
an engine advertising a feature that cannot initialize/run is FAIL. No software
fallback is silently counted as hardware. In-place bitrate reconfiguration is
NOT_TESTED by the ordinary command-line engine: use the plugin's measured
high/low/recovery test for that separate capability.

Host examples: Intel/AMD map the actual `/dev/dri/renderD*` node. NVIDIA needs
host driver/toolkit injection (`--gpus device=GPU-...` or configured NVIDIA
runtime), with `compute,video,utility`. Device names/encoder listings alone do
not establish a working pipeline. AMD hardware remains unqualified until a
real AMD run is recorded; no NVIDIA result certifies AMD/Intel.

This utility is maintained directly in the GPU Docker target's `gpu-check/`
folder: one repository, PR and build, with no separate project, mirror or
synchronization step. It can still run independently of SageTV and plugins.

Version1.1.1 also discovers WSL DRM `card*` nodes, but only with a WSL2 Microsoft
kernel, character `/dev/dxg` and explicitly selected `LIBVA_DRIVER_NAME=d3d12`.
The requested Mesa adapter name is reported as a request, never invented PCI
identity. Use `--device /dev/dri/card0` only when that actual node is exposed;
native Linux/Unraid discovery and driver settings remain unchanged. WSL D3D12
H.264 encode tests use the independently qualified zero-B/one-reference guard.
Crashes, missing libraries and corrupt output remain FAIL, not UNSUPPORTED.
Version1.1.2 retains bounded partial progress and driver diagnostics when an
encoder times out. A timeout still exits124 and remains FAIL even when some
frames were emitted; it must never become an output or hardware success.
Native Windows `d3d12va` and WSL Mesa VAAPI are separate APIs; a PASS for one
does not establish MPEG-2 decoding through the other. No driver, Core, plugin,
playback setting or appdata is changed by running this standalone checker.

Version1.1.4 also recognizes FFmpeg's explicit “No usable encoding entrypoint
found for profile” rejection as UNSUPPORTED. UHD770's absent AV1 encoding
entrypoint is the observed example; crashes, missing libraries and timeouts
remain FAIL even if the same text appears. Frame and independent-decode gates
are unchanged. This classification does not qualify a new GPU pipeline.

From the repository root, run:
`python3 -B -m unittest discover -s sagetv-server-java11-gpu/gpu-check/tests -v`.
Docker packaging and real-host results are recorded in the target VALIDATION.md.

Actual1.1.1 RTX2060/Windows226 WSL results execute all15 CUDA and13 VAAPI
recipes:14PASS/1UNSUPPORTED and6PASS/4FAIL/3UNSUPPORTED. Device-access and
ordinary-CLI in-place-rate rows are additional diagnostics, not pipeline counts.
H264's WSL guard strictly decodes; HEVC uses the same simple reference shape
but still times out and remains FAIL. WSL GPU scale/deinterlace crash; MPEG2
decode is not exposed by this driver. These are not fixed by declaring build
flags. Native Windows D3D12VA MPEG2 separately emits90 hardware frames with
nonfatal reference warnings, not a qualified WSL or production MIM route.
See `artifacts/results/GPU-CHECK-002/RESULT.md` and `QUALIFICATION.json` at the
repository root. Native Linux/Unraid defaults remain unchanged.

Actual1.1.2 RX5500/Windows176 WSL results likewise execute all13 VAAPI
recipes:6PASS/4FAIL/3UNSUPPORTED. Actual libva names the RX5500; a requested
adapter name alone is not proof. The corrected timeout report retains2 HEVC
frames plus driver encode I/O failure before teardown hangs. Three separate
VBR/CQP/CBR parameter trials also fail; H264 control decodes30 frames. VPP
crashes remain FAIL and absent MPEG2/AV1 profiles remain UNSUPPORTED. This is
not native-Linux AMD or plugin/client certification. Exact scope is recorded
in `artifacts/results/GPU-CHECK-003/RESULT.md` at the repository root.
