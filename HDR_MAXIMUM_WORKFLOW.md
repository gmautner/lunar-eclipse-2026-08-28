# Maximum-eclipse HDR composite

## Result

The default result is [`output/maximum_hdr_balanced_2026-08-28.png`](output/maximum_hdr_balanced_2026-08-28.png). It is a 16-bit, 1152 × 1152 sRGB PNG made only from recorded CR2 pixels through deterministic RAW development, registration, median stacking, exposure normalization, weighted radiance fusion, and tone mapping. No generative image synthesis, fill, or invented pixel content was used.

Alternative renderings are available because the preferred amount of shadow lift is subjective:

- [`output/maximum_hdr_natural_2026-08-28.png`](output/maximum_hdr_natural_2026-08-28.png) — lower shadow lift and the most restrained global compression.
- [`output/maximum_hdr_balanced_2026-08-28.png`](output/maximum_hdr_balanced_2026-08-28.png) — selected default; balances the bright uneclipsed sliver with visible umbral detail.
- [`output/maximum_hdr_shadow_detail_2026-08-28.png`](output/maximum_hdr_shadow_detail_2026-08-28.png) — strongest shadow lift.
- [`output/maximum_hdr_single_bracket_2026-08-28.png`](output/maximum_hdr_single_bracket_2026-08-28.png) — exact B232 bracket only, without neighboring-bracket temporal stacking.
- [`output/maximum_hdr_tone_comparison_2026-08-28.png`](output/maximum_hdr_tone_comparison_2026-08-28.png) — side-by-side natural, balanced, and shadow-detail renderings for human selection.
- [`output/maximum_hdr_scene_linear_2026-08-28.tiff`](output/maximum_hdr_scene_linear_2026-08-28.tiff) — 32-bit floating-point, linear-sRGB, scene-referred merged master; the reference highlight level is normalized to 1.0 and values above 1.0 are retained.

The seven individual B232 exposures are shown in [`output/maximum_bracket_source_contact_2026-08-28.png`](output/maximum_bracket_source_contact_2026-08-28.png).

## Source moment and camera-clock correction

The formal eclipse maximum in São Paulo was **2026-08-28 01:12:52 BRT**. The nearest bracket is **B232**, files `IMG_5165.CR2`–`IMG_5171.CR2`. Its first metadata timestamp is 01:12:59.00 BRT, seven seconds after formal maximum.

The camera clock was accidentally left on mainland Spain summer time, exactly five hours ahead of São Paulo. Every time below is therefore `DateTimeOriginal − 5 hours`. The CR2 files do not contain an EXIF timezone offset; the correction must continue to be applied manually in later work.

| Position | Source file | Exposure | Camera metadata time | Corrected São Paulo time |
|---:|---|---:|---|---|
| 1 | `IMG_5165.CR2` | 1/25 s | 06:12:59.00 | 01:12:59.00 BRT |
| 2 | `IMG_5166.CR2` | 1/3200 s | 06:12:59.22 | 01:12:59.22 BRT |
| 3 | `IMG_5167.CR2` | 1/640 s | 06:12:59.45 | 01:12:59.45 BRT |
| 4 | `IMG_5168.CR2` | 1/125 s | 06:12:59.68 | 01:12:59.68 BRT |
| 5 | `IMG_5169.CR2` | 1/5 s | 06:12:59.91 | 01:12:59.91 BRT |
| 6 | `IMG_5170.CR2` | 1 s | 06:13:00.33 | 01:13:00.33 BRT |
| 7 | `IMG_5171.CR2` | 5 s | 06:13:01.76 | 01:13:01.76 BRT |

These are metadata timestamps, not calculated exposure midpoints. In particular, a 5-second integration represents a time interval rather than an instantaneous event.

## Exposure choices

The radiance merge uses bracket positions 4, 1, 5, 6, and 7, in ascending exposure order:

| Position | Exposure | Role in the composite |
|---:|---:|---|
| 4 | 1/125 s | Additional highlight protection at the outermost bright limb. |
| 1 | 1/25 s | Primary detailed exposure for the lit crescent; it remains unclipped. |
| 5 | 1/5 s | Transition exposure between the lit crescent and umbral disk. |
| 6 | 1 s | Main fine-detail exposure in the shadowed disk. |
| 7 | 5 s | Lowest-noise base and color information in the deepest shadow. |

Positions 2 and 3 (`IMG_5166.CR2`, 1/3200 s, and `IMG_5167.CR2`, 1/640 s) were tested but omitted from the final merge. They are much noisier and darker than positions 4 and 1 and do not recover any highlight detail that the unclipped 1/25-second source lacks.

The recorded drift between adjacent 30-second brackets is approximately 52 full-resolution pixels, or about 1.73 pixels per second. A 5-second exposure therefore contains roughly nine pixels of unavoidable lunar motion. Its contribution is weighted toward low-noise shadow tone and color; the 1-second and shorter frames contribute sharper spatial detail.

## Neighboring-bracket stack

The default result uses three complete brackets:

- B231: `IMG_5158.CR2`–`IMG_5164.CR2`
- B232: `IMG_5165.CR2`–`IMG_5171.CR2`
- B233: `IMG_5172.CR2`–`IMG_5178.CR2`

Frames are registered separately for each exposure position. Measured target displacement relative to B232 was:

| Bracket | Horizontal displacement | Vertical displacement |
|---|---:|---:|
| B231 | +51.978 px | −0.138 px |
| B232 | 0 px | 0 px |
| B233 | −51.971 px | +7.548 px |

After alignment, each same-exposure triplet is combined by a per-pixel temporal median. With three chronologically ordered samples, a steadily moving shadow boundary normally leaves the central sample as the median instead of averaging the boundary across all three positions. The median also rejects isolated hot pixels and reduces noise, although it does not make the result perfectly instantaneous. The single-bracket output is retained for comparison and for work where exact B232 timing matters more than noise reduction.

Measured within-exposure sharpness placed B232 first or effectively tied for first in the useful 1/5-second, 1-second, and 5-second positions. The complete metrics are stored in `work/maximum_hdr/diagnostics/quality_metrics.csv`.

## Deterministic processing method

1. LibRaw (`dcraw_emu`) develops a 1536 × 1536 crop from every source as linear 16-bit RGB with no automatic brightening, AHD demosaicing, an sRGB output matrix, and one fixed as-shot white balance: `(1.8388671875, 1, 1.7685546875, 1)`.
2. A robust per-channel sky level measured around each crop border is subtracted. Border median absolute deviation supplies a noise estimate.
3. Translation registration uses phase correlation on high-pass, log-compressed linear luminance. Same-exposure frames are aligned to B232 before the temporal median. The exposure ladder is then aligned through adjacent fivefold exposure steps.
4. Linear signal is divided by a calibrated effective exposure time. Reliability weights decrease near the measured noise floor and near channel clipping. Square-root exposure weighting favors longer exposures for noise while preserving shorter-exposure detail.
5. The eclipsed disk is fit from the registered 1-second exposure. A narrow, feathered circular limb mask removes registered sky noise outside the Moon without inventing content.
6. Three explicit logarithmic tone curves produce the natural, balanced, and shadow-detail display versions. A mild bounded unsharp operation acts only on merged source luminance.

## Reproduction and audit data

Run from the workspace root:

```bash
python3 scripts/build_maximum_hdr.py
```

The script reads the CR2 files directly from `/media/gmautner/3239-6131/DCIM/100CANON` and never writes to the SD card. Existing linear TIFF developments are reused unless `--force-develop` is supplied.

Implementation: [`scripts/build_maximum_hdr.py`](scripts/build_maximum_hdr.py)

Machine-readable diagnostics:

- `work/maximum_hdr/diagnostics/processing_report.json` — fitted disk, registration shifts, exposure-overlap calibration, merge weights, and quality records.
- `work/maximum_hdr/diagnostics/quality_metrics.csv` — within-exposure sharpness comparisons for B231–B233.
- `work/maximum_hdr/diagnostics/dominant_exposure_median3.png` — color-coded source-position selection across the default composite.

## Remaining judgment call

The exposure fusion itself is scene-referred and reproducible, but mapping its dynamic range to a display is interpretive. The balanced version is the current default. The natural and shadow-detail versions deliberately bracket it so a human can choose whether visual fidelity should favor the darkness perceived at the scene or maximum visibility of the umbral surface.
