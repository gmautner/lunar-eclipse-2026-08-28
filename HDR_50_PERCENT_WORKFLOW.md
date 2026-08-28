# 50%-umbral-area HDR composite

## Result

The default result is [`output/half_shadow_50pct_ingress_balanced_2026-08-28.png`](output/half_shadow_50pct_ingress_balanced_2026-08-28.png). It is a 16-bit, 1152 × 1152 sRGB PNG built only from recorded CR2 pixels through deterministic RAW development, registration, temporal median stacking, radiance fusion, detail transfer, and tone mapping. No generative image synthesis, generative fill, or invented image content was used.

The 50% work is separate from the maximum-eclipse work and does not modify its script or outputs.

Available renderings and masters:

- [`output/half_shadow_50pct_ingress_balanced_2026-08-28.png`](output/half_shadow_50pct_ingress_balanced_2026-08-28.png) — selected default; locally compresses the broad illumination difference while preserving small-scale detail in both halves.
- [`output/half_shadow_50pct_ingress_natural_2026-08-28.png`](output/half_shadow_50pct_ingress_natural_2026-08-28.png) — restrained global rendering that retains a more natural brightness difference.
- [`output/half_shadow_50pct_ingress_shadow_detail_2026-08-28.png`](output/half_shadow_50pct_ingress_shadow_detail_2026-08-28.png) — stronger local compression and shadow visibility.
- [`output/half_shadow_50pct_ingress_single_bracket_2026-08-28.png`](output/half_shadow_50pct_ingress_single_bracket_2026-08-28.png) — B114 only, without the neighboring-bracket temporal median.
- [`output/half_shadow_50pct_ingress_tone_comparison_2026-08-28.png`](output/half_shadow_50pct_ingress_tone_comparison_2026-08-28.png) — side-by-side comparison for human selection.
- [`output/half_shadow_50pct_ingress_scene_linear_2026-08-28.tiff`](output/half_shadow_50pct_ingress_scene_linear_2026-08-28.tiff) — 32-bit floating-point linear-sRGB merged master, normalized to a 99.5th-percentile reference level while retaining values above 1.0.
- [`output/half_shadow_50pct_ingress_source_contact_2026-08-28.png`](output/half_shadow_50pct_ingress_source_contact_2026-08-28.png) — all seven central-bracket source exposures.

## 50% epoch and source selection

Coverage means the fraction of the visible lunar disk area inside the dark umbra, not eclipse magnitude. Interpolating between the modeled 40% and 60% area thresholds in [ECLIPSE_DATA.md](ECLIPSE_DATA.md) places the two 50% crossings at approximately:

- Ingress: **2026-08-28 00:14:16 BRT**
- Egress: **2026-08-28 02:11:09 BRT**

These are photo-selection estimates, not independently published contacts; retain the existing approximately ±1 minute model/atmospheric precision.

The two nearest central candidates were B114 on ingress (`IMG_4339.CR2`–`IMG_4345.CR2`) and B348 on egress (`IMG_5977.CR2`–`IMG_5983.CR2`). Ingress was selected because B113–B115 have continuous framing and the screening sharpness score for their useful one-second shadow exposures was roughly 20% better than the corresponding egress group. B114 starts about 16 seconds before the interpolated crossing; this is substantially inside the selection precision and represents approximately 50% area coverage.

The camera remained set to mainland Spain summer time, exactly five hours ahead of São Paulo. Every source time uses:

```text
São Paulo BRT = EXIF DateTimeOriginal − 05:00:00
```

The central B114 metadata times are:

| Position | Source | Exposure | Spain-set camera time | Corrected São Paulo time |
|---:|---|---:|---:|---:|
| 1 | `IMG_4339.CR2` | 1/25 s | 05:14:00.00 | 00:14:00.00 BRT |
| 2 | `IMG_4340.CR2` | 1/3200 s | 05:14:00.22 | 00:14:00.22 BRT |
| 3 | `IMG_4341.CR2` | 1/640 s | 05:14:00.45 | 00:14:00.45 BRT |
| 4 | `IMG_4342.CR2` | 1/125 s | 05:14:00.68 | 00:14:00.68 BRT |
| 5 | `IMG_4343.CR2` | 1/5 s | 05:14:00.91 | 00:14:00.91 BRT |
| 6 | `IMG_4344.CR2` | 1 s | 05:14:01.33 | 00:14:01.33 BRT |
| 7 | `IMG_4345.CR2` | 5 s | 05:14:02.76 | 00:14:02.76 BRT |

The timestamps identify exposure starts. The five-second frame integrates over an interval and is not an instantaneous measurement.

## Neighboring-bracket stack

The default result uses three complete, same-sequence brackets:

- B113: `IMG_4332.CR2`–`IMG_4338.CR2`, corrected starts 00:13:30.00–00:13:32.76 BRT
- B114: `IMG_4339.CR2`–`IMG_4345.CR2`, corrected starts 00:14:00.00–00:14:02.76 BRT
- B115: `IMG_4346.CR2`–`IMG_4352.CR2`, corrected starts 00:14:30.00–00:14:32.76 BRT

Each exposure position is aligned independently to B114 before a per-pixel temporal median. Measured displacements relative to B114 are (+54.22, +3.85) px for B113 and (−54.21, −4.30) px for B115. With three chronologically ordered samples, the median generally retains the middle shadow position instead of averaging the boundary across the full minute. It also rejects isolated pixels and reduces noise. The single-bracket rendering remains available when exact B114 timing is more important than noise reduction.

## Exposure roles

At this phase the illuminated half needs a shorter source than it did near maximum:

| Position | Exposure | Use |
|---:|---:|---|
| 2 | 1/3200 s | Tested and excluded: the 1/640 s frame already protects the highlights with much higher signal-to-noise ratio. |
| 3 | 1/640 s | Primary detailed exposure for the illuminated surface and cross-exposure registration reference. |
| 4 | 1/125 s | Transition exposure where it remains below clipping. |
| 1 | 1/25 s | Additional bridge exposure; rejected locally wherever the illuminated surface clips. |
| 5 | 1/5 s | Penumbral/umbral transition and brighter shadow detail. |
| 6 | 1 s | Main fine-detail source in the shadowed half. |
| 7 | 5 s | Low-noise shadow color and broad tone; its motion-softened fine detail is replaced where a reliable one-second-or-shorter estimate exists. |

The measured inter-bracket drift is 1.812 px/s, so a five-second frame contains roughly nine pixels of unavoidable motion. The merge therefore builds a low-noise base including position 7, separately merges positions 3, 4, 1, 5, and 6, and transfers only bounded high-frequency log-luminance detail from the sharper merge.

## Deterministic processing

1. LibRaw (`dcraw_emu`) develops fixed 1536 × 1536 crops as linear 16-bit RGB with no automatic brightening, AHD demosaicing, an sRGB matrix, and fixed white balance `(1.8388671875, 1, 1.7685546875, 1)`.
2. A robust per-channel sky estimate is subtracted and its dispersion supplies a noise estimate.
3. Same-exposure neighboring frames are translation-registered before temporal medians. Cross-exposure registration uses SIFT/RANSAC where both frames contain reliable surface features and phase translation for the remaining adjacent exposure pairs.
4. Linear signals are exposure-normalized and fused with smooth noise-floor, clipping, motion, and lunar-support weights. Saturated regions and a duration-scaled neighborhood around them are rejected.
5. A Hough-fitted lunar disk supplies a narrow feathered support mask. No replacement pixels are generated outside or inside the source-supported disk.
6. The balanced display rendering uses an edge-aware guided filter to split source log-luminance into a broad layer (58 px radius, 0.16 regularization) and recorded small-scale detail. It compresses the broad layer to 0.34 of its original log contrast and retains the detail at gain 1.10. Preserving the strong limb and eclipse-transition edges in the base estimate prevents black-sky bleed and local-tone halos.

## Reproduction and diagnostics

Run from the workspace root:

```bash
python3 scripts/build_half_shadow_hdr.py
```

Implementation: [`scripts/build_half_shadow_hdr.py`](scripts/build_half_shadow_hdr.py)

The script reads the CR2 files from `/media/gmautner/3239-6131/DCIM/100CANON` and never writes to the SD card. Existing linear developments are reused unless `--force-develop` is supplied.

Audit data are in `work/half_shadow_hdr/diagnostics/`:

- `processing_report.json` — registrations, exposure calibrations, fusion weights, fitted disk, tone parameters, and quality records.
- `quality_metrics.csv` — sharpness measurements for B113–B115 by bracket position.
- `dominant_exposure.png` — color-coded exposure-position dominance across the merged disk.

The balanced PNG is the selected result. The natural and shadow-detail variants deliberately preserve the subjective choice between realistic illumination contrast and maximum surface visibility; the linear TIFF is the neutral source for any later rendering decision.
