# Illuminated-surface eclipse time lapse

## Result

The completed video is [`output/eclipse_lit_timelapse_2026-08-27_28.mp4`](output/eclipse_lit_timelapse_2026-08-27_28.mp4).

- 1152 × 1152 H.264 High Profile, 24 fps, BT.709, no audio
- 367 unique photographed frames and 748 encoded frames
- 31.17 seconds of video representing 3 h 06 min 19.03 s of capture time
- Approximately 360× real-time acceleration
- One CR2 exposure per unique frame: **no HDR merge, exposure blend, stack, generated pixels, or interpolated image frame**

A representative source-frame overview is available at [`output/eclipse_lit_timelapse_contact_2026-08-27_28.png`](output/eclipse_lit_timelapse_contact_2026-08-27_28.png).

## Source duration

The movie covers the entire verified standard seven-file bracket series:

- First bracket: B001, series files `IMG_3548.CR2`–`IMG_3554.CR2`
- Last bracket: B367, series files `IMG_6110.CR2`–`IMG_6116.CR2`
- First selected exposure: `IMG_3550.CR2`, 2026-08-27 23:14:10.45 BRT
- Last selected exposure: `IMG_6112.CR2`, 2026-08-28 02:20:29.48 BRT

The initial and final non-series/standalone photographs remain excluded, following the earlier bracket-only instruction. “Whole available duration” therefore means the whole uniform, verified B001–B367 time-lapse series rather than the irregular edge shots.

The CR2 metadata retain mainland Spain summer time. All source timestamps use the registered correction:

```text
São Paulo BRT = EXIF DateTimeOriginal − 05:00:00
```

## Single-exposure schedule

The illuminated surface becomes much dimmer near maximum because it is also increasingly affected by the penumbra. One exposure cannot give optimal RAW signal throughout the sequence. Representative frames around every coverage threshold were measured for clipping, signal-to-noise ratio, and visible surface detail.

The fixed schedule chooses the longest exposure that retains essentially all useful bright-surface highlights:

| Brackets | Selected files | Corrected BRT span | Position and exposure | Role |
|---:|---:|---:|---:|---|
| B001–B144 | `IMG_3550.CR2`–`IMG_4551.CR2` | Aug 27 23:14:10.45–Aug 28 00:29:00.45 | Position 3, **1/640 s** | From the opening penumbral Moon through approximately 70% umbral-area coverage. |
| B145–B199 | `IMG_4559.CR2`–`IMG_4937.CR2` | 00:29:30.68–00:56:30.68 | Position 4, **1/125 s** | Approximately 70% through the lower part of the 90%–maximum band. |
| B200–B259 | `IMG_4941.CR2`–`IMG_5354.CR2` | 00:57:00.00–01:26:29.00 | Position 1, **1/25 s** | Deepest phase around maximum, where it supplies materially better lit-crescent signal without significant clipping. |
| B260–B316 | `IMG_5364.CR2`–`IMG_5756.CR2` | 01:26:59.68–01:54:59.68 | Position 4, **1/125 s** | Reverse transition from the deepest phase back to approximately 70%. |
| B317–B367 | `IMG_5762.CR2`–`IMG_6112.CR2` | 01:55:29.45–02:20:29.48 | Position 3, **1/640 s** | Approximately 70% down through the series endpoint near 36.3% coverage. |

In terms of the requested coverage ranges:

| Umbral-area range | Detail exposure used |
|---:|---|
| 0%–20%, 20%–40%, 40%–60%, and most of 60%–70% | 1/640 s |
| Approximately 70%–80%, 80%–85%, 85%–90%, and the lower part of 90%–maximum | 1/125 s |
| Deepest part of the 90%–maximum–90% interval | 1/25 s |
| Egress below approximately 70% through the 36.3% endpoint | 1/640 s |

Changing exactly at every named percentage was rejected: the useful illuminated-surface brightness varies continuously and does not have physical steps at those thresholds. Four audited switch points retain more detail and avoid repeated source changes. The schedule is fixed rather than chosen independently per frame, preventing atmospheric variation from making the exposure selection oscillate.

## Continuity without HDR

Each output frame contains pixels from exactly one selected CR2. Other bracket positions were used only during the exposure audit; they are never fused into the movie frames.

Exposure discontinuities are controlled by a single-frame display normalization:

1. A robust sky level is subtracted from the selected linear RAW crop.
2. The 99.5th percentile of the fitted lunar disk establishes that frame's illuminated-surface white reference.
3. A fixed black toe at 0.012 deliberately leaves the deep umbra black instead of recovering shadow detail.
4. A fixed highlight shoulder and mild bounded luminance sharpening preserve bright-surface texture.

Because the same percentile and tone curve are applied to every single-exposure frame, the four exposure switches retain consistent display brightness without blending the two exposures. Full-resolution inspection of the adjacent switch frames found no visible brightness seam. The largest retained RAW clipping fraction is approximately 0.15% of the disk in the earliest, brightest frames; the longer-exposure switch points remain below that level.

## Stabilization and timing

The embedded camera JPEG is read only to locate the Moon efficiently. All final image pixels come from the explicitly selected CR2 developed by LibRaw with:

- Linear 16-bit output with no automatic brightening
- AHD demosaicing and linear-sRGB matrix
- Fixed white balance `(1.8388671875, 1, 1.7685546875, 1)`
- A dynamically positioned 1280 × 1280 RAW crop

The lunar limb is refined from the linear crop and translated to the center of a 1152 × 1152 frame. There is no per-frame scaling or rotation, so apparent lunar size and orientation are not artificially locked. A narrow fitted-disk mask suppresses sky noise without generating replacement content.

Video-frame durations follow the corrected EXIF timestamps at 360× compression. Normal 30-second bracket intervals occupy about 1/12 second. The 216-second B002→B003 acquisition gap and the smaller recorded cadence discontinuities receive proportionally longer holds of the preceding real frame. No optical-flow or synthetic in-between frames are introduced.

## Reproduction and diagnostics

FFmpeg 6.1.1 was installed for encoding and validation. Run from the workspace root:

```bash
python3 scripts/build_eclipse_timelapse.py
```

Implementation: [`scripts/build_eclipse_timelapse.py`](scripts/build_eclipse_timelapse.py)

The script reads the SD-card CR2 files and writes only under this workspace. Existing developments and frames are reused by default; `--force-locate`, `--force-develop`, and `--force-render` explicitly rebuild those stages.

Audit data are stored in `work/eclipse_timelapse/diagnostics/`:

- `source_locations.json` — selected files, corrected times, preview limb measurements, and RAW crop positions.
- `frame_metrics.csv` — exposure, refined limb, white reference, background/noise, and clipping metrics for all 367 frames.
- `processing_report.json` — complete machine-readable settings and per-frame records.
- `frames.ffconcat` — timestamp-derived video durations passed to FFmpeg.

The intermediate 16-bit PNG sequence remains in `work/eclipse_timelapse/frames/`; the delivered MP4 is the compatible 8-bit YUV 4:2:0 encode.
