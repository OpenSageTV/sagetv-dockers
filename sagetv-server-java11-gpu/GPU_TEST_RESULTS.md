# Completed scoped Intel / NVIDIA / AMD qualification

## Publication update,2026-12-09

Subsequent stock-server/plugin commissioning expands the measured scope below;
it does not qualify every advertised driver entrypoint. Plugins remain normal
SageTV manager add-ons, not bundled image replacements.

| Additional scope | Recorded result and limits |
| --- | --- |
| Native Linux RX5500 | Dedicated Ubuntu GPU image, Mesa26.2.4/radeonsi: packaged checker1.1.3 passes12 pipelines; AV1 encode unsupported. Actual source decode/filter/encode, measured in-place high/low/recovery and Non-Pro/Chromium/WebKit consumers pass supported rows. |
| Native Windows Intel | UHD770/ArcA750 stock SageTV plus plugins: supported QSV output/filter/audio/caption/seek and Non-Pro/browser rows qualified. HEVC reset, VAOn12 and production in-place QSV limitations remain explicit. This is plugin compatibility evidence, not a Linux Docker test. |
| Native Windows NVIDIA/AMD | RTX2060 NVENC and RX5500 AMF supported native output, measured rate and consumer rows qualified through stock plugins. Not a claim of universal D3D12, GPU-only filtering or all driver support. |
| Windows WSL2 NVIDIA | Explicit opt-in WSL profile: NVDEC/NVENC checker14PASS/1UNSUPPORTED and supported plugin/Non-Pro/browser recorded/growing consumers. D3D12 VAAPI is separately6PASS/4FAIL/3UNSUPPORTED, not an NVENC alias. |
| Windows WSL2 RX5500 | Explicit opt-in D3D12 VAAPI profile with supported H264 encode/consumer and measured profile-specific rate follow-up. Checker retains6PASS/4FAIL/3UNSUPPORTED; HEVC, MPEG2 decode and GPU VPP failures are not passed by software fallback. |
| Windows185 WSL2 RX5500, 2026-12-16 | Separate stock Docker lab with Mesa26.2.4 and MIM0.4.44: hardware H264 VAAPI encode plus software MPEG2 decode passes Fire TV Non-Pro Fixed, Direct HLS, responsive HLS and Transcoded Push startup/ordered seek/EOF; Chromium/WebKit HLS startup/seek/caption/EOF. Packaged checker confirms H264/HEVC decode/encode and standalone VPP on this exact image/driver. MPEG2 VAAPI decode remains unsupported on both tested Mesa builds; no full-GPU MPEG2 or in-place VAAPI rate claim. |

Owning scoped records: GPU-CHECK-003/004, STOCK-011/012/013/015,
MIM-INTEL-WIN-001, MIM-AMD-WIN-001/002, MIM-AMD-WSL-001/002,
MIM-AMD-LINUX-001 and MIM-WIN-004, plus their corresponding Android/Web tasks.
The Windows test host has unresolved hypervisor crashes, including an OS-only
failure without a running guest. STOCK-016/017 experimental Mesa/MPEG2 work is
ON HOLD; its candidate is not included or production-qualified by this update.
Native Linux/Unraid image defaults remain unchanged. The earlier exact-version
matrices below retain their original scope and are not silently reassigned.

Consolidated2026-12-05 for the upstream GPU-image review. These are measured
development qualifications, not promises that every card, host, release,
codec or plugin version works. Nothing here seeds plugins into the image or
changes the other Docker targets. The latest container version-policy tests
are separate in [VALIDATION.md](VALIDATION.md).

## Environments and provenance

| Scope | Actual environment and boundary |
| --- | --- |
| New GPU image, Intel | Stock SageTV9.2.17 / Ubuntu26.04 / Java11; isolated nonprivileged Unraid6.18.58 instance; Intel8086:46d1; actual VAAPI and QSV hardware decode/scale/encode. A separately manager-installed FFmpeg runtime was mounted read-only as an external fixture, not installed/seeded into this instance. |
| Existing stock Linux, Intel plugin/client follow-ups | Same Intel device on the existing stock Linux server, with normal-manager optional FFmpeg/MIM and Web plugins; exact earlier image/configuration, not the new-image Intel manager end-to-end row. Runtime-control, crash mitigation, low-rate, Android/browser and transport timing results below belong to these runs. |
| New GPU image, NVIDIA | Stock SageTV9.2.17 / Ubuntu26.04.1 / kernel7.0.0-44-generic / Java11; RTX2060/Turing6GiB; NVIDIA620.73.04; host driver/runtime injection, non-root/nonprivileged. Actual manager-installed plugins and physical Fire TV Non-Pro AFTMM, Chromium and WebKit. |
| NVIDIA runtime-rate follow-up | MIM0.4.25 / FFmpeg plugin0.1.36.20261205.083701; Web3.3.0.20261205.094606; Android1244 behavior matrix followed by compatibility-only1245 and repeated affected HLS gates. Four qualified FFmpeg/ffprobe engines unchanged. |
| New official-version policy | Separate clean/upgrade9.2.17-to9.2.18 CPU/native/lifecycle tests in VALIDATION.md. They do not turn earlier9.2.17 hardware evidence into a repeated9.2.18 GPU/client matrix. |

Owning records: GPU-UPSTREAM-002, STOCK-008/009, MIM-RATE-001,
MIM-QSV-001/002, MIM-NVENC-001/002/003, MIM-DEINT-001,
Android TRANSPORT-031/032/033/034 and Web WEB-155/156/157/158.
These identifiers preserve scope across the owning projects' validation
ledgers. Development plugin builds are not automatically registry releases.

## Hardware pipelines, filters and real consumers

- New-image Intel VAAPI and QSV each produce90 decoded H264320x180 frames
  through real hardware decode/scale/encode. Account-based group handoff and
  the JVM-equivalent ImageLoader/library environment pass. A container-private
  alias of the real render device with GID65432/mode0660 also works, without
  changing host permissions; actual non-root open is checked.
- RTX2060 H264/HEVC provider output and real NVDEC/CUDA/filter/NVENC paths pass.
  Web:54 starts/54 ordered replacement seeks across3 deliveries, Auto/On/Off
  deinterlacing and Auto/YADIF/BWDIF, in Chromium and WebKit.
- Android: responsive HLS, continuous HTTP TS and WebSocket TS each pass all3
  deinterlace policies (9 starts/27 seeks); legacy Direct HLS adds3 starts/
  9 seeks. Transcoded Push and corrected classic Fixed pass ordered seeks,
  pause/resume and actual A/V/captions; original-field local GPU/GSY checks
  have physical HDMI evidence. Appropriate delegate/fallback boundaries remain.
- Auto uses hardware deinterlacing where qualified; explicit YADIF/BWDIF are
  CPU filters between hardware decode/encode, not full-GPU filtering. Off
  deliberately preserves woven input. Progressive Auto bypass is tested.
  Classic Fixed uses CPU decode/YADIF plus NVENC; do not label it full GPU.
- Recorded/live source changes, selected audio, captions/clearing, seek/skip,
  EOF, software fallback and Hardware Only refusal pass their scoped rows.
  Live Android HLS uses NVDEC/NVENC. Live Transcoded Push's caption-safe
  software-decode/NVENC and fixed-rate boundary remain explicit.
- Installed clients and plugin engines/INIs, protected stock files, saved
  settings/power state and owned process/session cleanup are independently
  checked. GPU presence or an encoder listing alone never counts as a pass.

## Active encoder bitrate changes: measured output, not just acknowledgements

Geometry and codec stay fixed. Exact encoder PID/start identity, continuing
timestamps and clean complete decode are required before a row passes.

| Experiment | Measured video kbps: high / low / recovery | Scope |
| --- | --- | --- |
| Intel H264 QSV external720p60 |5999.394 /1978.695 /5923.077|Same process and render descriptor,3600 frames/60s, max DTS gap16.667ms; pattern generation/upload plus hardware encode, not decode/deinterlace proof|
| NVIDIA H264 NVENC external720p60 |5989.138 /1996.206 /6018.206|Same process/device descriptors,3600 packets/60s and clean decode|
| NVIDIA genuinely growing input |5984.928 /2010.999 /5979.041|63,700,992 input bytes added, activeFile=true; CPU decode/filter plus NVENC; not a broadcast-tuner session|
| Four simultaneous independent H264 NVENC workers |About5989 /1503,1995,2505,3001 /5985–5994|Independent unchanged identities and clean output; sample GPU32%, encoder29%,453MiB; not a universal capacity limit|
| NVIDIA HEVC external feasibility |6009.871 /1991.892 /5992.523|Same encoder identity and clean decode; production adaptive HEVC is not advertised from this experiment|

Intel's installed settings diagnostic and both actual browsers plus supported
Non-Pro HLS delegates also pass down/up and seek/recovery gates. Owned QSV
low-rate steady samples for250/550/1000/4000 targets are288.8/566.8/997.3/
4055.3kbps; overshoot, startup burst and low-rate picture-quality limits remain.
NVIDIA's installed settings diagnostic plus actual Chromium/WebKit HLS and
Non-Pro HLS/Transcoded Push pass rate changes with continuing A/V/captions/seek.
These do not qualify other rate modes, every codec/card or physical WAN.

## Concurrent load and recovery

- Four external encoders plus Chromium/WebKit actual HLS producers run
  concurrently. Independent rate changes leave the other owned producer's
  bitrate/clock/encoder identity intact. Native HLS and Transcoded Push are
  each separately checked alongside both browsers.
- Real40s media-delivery outages and10s browser offline/reconnect recover
  without producer replacement after the bounded client fixes. Final Non-Pro
 1245 repeats both Media3 and legacy Exo HLS40s outage/seek/restoration gates.
- Four opaque Push reservations succeed and the next is refused409, with
  precise owned cleanup. This is administrative admission, not GPU exhaustion.
- Loaded browser first-picture observations are3.643s Chromium/2.476s WebKit;
  public180s seeks1.025s/1.250s. They include control/observer work under load,
  not replacements for the original timing samples below.

## Representative Android timing observations (seconds)

| Actual delivery | Retained Intel startup / seek | NVIDIA startup / seek |
| --- | --- | --- |
| Transcoded Push, encoded TS over stock socket |1.24–1.53 /0.65–0.83|1.282 /0.656–0.732|
| Responsive HLS |2.60 /0.31 buffered;2.72–3.05 replacement|1.831 /0.287 buffered;1.441–1.674 replacement|
| Continuous HTTP TS |2.91–2.99 /1.42–2.66 replacement|1.020 /1.086–1.470 replacement|
| WebSocket TS |2.95–3.00 /1.42–2.27 replacement|0.995 /1.119–2.033 replacement|

These retain original builds/settings and different observation boundaries;
Intel continuous starts used earlier Watch/observation, NVIDIA uses OPENURL/
FLUSH-to-rendered-frame callbacks. This is not a matched vendor performance
ranking, physical scanout or latency guarantee. Browser control timings are
different again. The54-row NVIDIA Web filter matrix retains Chromium seek
outliers up to11.190s; encoder causation is unproven. Do not hide those behind
the fast native callback values or the more consistent WebKit rows.

## Corrected issues and ownership

- Image: original ImageLoader/libpng symbol order, supplementary device groups
  and stock lifecycle handling. No patched Core or rebuilt stock native.
- Optional Intel MIM: bounded async-depth1 mitigation of the observed Intel
  caption/system-memory worker crash; qualified CBR/BitrateLimit policy makes
  requested low rates effective. These are not general Intel driver repairs.
- Optional NVIDIA providers: valid320x180 NVENC probe instead of unsupported
  64x64; primary-video PTS backpressure rather than an ahead-running caption
  copy clock; preserving stock deinterlace requests on affected mapped paths.
- Web: real loopback alias/caption-Off recognition and bounded HLS loader/
  initial-manifest recovery while retaining a healthy encoder.
- Android: finite current-owned transient HLS I/O retries for Media3/legacy
  delegates; safe stale-owner/permission/parser/source-change boundaries.

Those plugin/client corrections belong to their optional projects, not copied
JARs or native seeds in this Docker contribution. Existing default settings and
stock binaries were preserved. New GPUs must repeat measured high/low/recovery
and every advertised client route before in-place control is marked qualified.

## Remaining boundaries

Unraid AMD, P400/other cards, untested host/vendor combinations,
NVIDIA physical iPhone/Windows/Unraid certification, production adaptive HEVC
and live Transcoded Push in-place control are not closed by these results.
Actual plugin-manager removal was not tested and is not a Beta Docker image
release requirement.
Desktop WebKit is not physical Safari. A generated growing file is not a new
live-tuner qualification. Earlier live broadcast tests remain distinct. The
template stays Beta; maintainer registry/distribution approval is separate.
