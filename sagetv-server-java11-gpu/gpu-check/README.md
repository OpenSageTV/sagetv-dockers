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
available H.264/HEVC/AV1 encoders, MPEG-2/H.264 hardware decoding, GPU scaling,
and available hardware deinterlacing. Unsupported engine features are explicit;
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

From the repository root, run:
`python3 -B -m unittest discover -s sagetv-server-java11-gpu/gpu-check/tests -v`.
Docker packaging and real-host results are recorded in the target VALIDATION.md.
