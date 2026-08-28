# SD-card photo date and eclipse file map

- **Analyzed:** 2026-08-28
- **Card path:** `/media/gmautner/3239-6131/DCIM/100CANON`
- **Inventory:** 2,968 Canon CR2 files, `IMG_3159.CR2` through `IMG_6126.CR2`
- **Eclipse sequence:** **2,586 files, `IMG_3541.CR2` through `IMG_6126.CR2` inclusive**
- **Standard exposure-bracket series:** **367 complete seven-file brackets, `IMG_3548.CR2` through `IMG_6116.CR2`**
- **Source fields:** EXIF `DateTimeOriginal`, `SubSecTimeOriginal`, and `ExposureTime`

The SD card was read only. No image or metadata was changed.

## Camera-clock correction

The São Paulo eclipse photos retain mainland Spain summer clock time (CEST, `UTC+02:00`). São Paulo used BRT (`UTC−03:00`), so the camera clock was exactly five hours ahead:

```text
São Paulo BRT = EXIF DateTimeOriginal − 05:00:00
EXIF camera clock = São Paulo BRT + 05:00:00
```

All 2,968 CR2 files contain `DateTimeOriginal` and `SubSecTimeOriginal`; none contains `OffsetTimeOriginal`. The five-hour correction therefore must be applied manually. Use EXIF capture time—not the exFAT filesystem modification time—for astronomical matching.

The correction above is applied to the São Paulo lunar-eclipse sequence. Earlier card sessions are listed by their raw camera dates; their correct civil-time interpretation depends on where they were photographed.

## Card inventory by raw camera date

| EXIF camera date | File range | Count | Raw camera-time span | Classification |
|---|---:|---:|---:|---|
| 2025-10-02 | `IMG_3159.CR2`–`IMG_3195.CR2` | 37 | 11:20:58–22:43:26 | Other occasion; an 11-hour gap separates `IMG_3160` and `IMG_3161` |
| 2025-10-04 | `IMG_3196.CR2`–`IMG_3218.CR2` | 23 | 20:59:30–21:01:57 | Other occasion |
| 2025-10-12 | `IMG_3219.CR2`–`IMG_3232.CR2` | 14 | 19:25:38–19:25:50 | Other occasion |
| 2026-08-12 | `IMG_3233.CR2`–`IMG_3429.CR2` | 197 | 17:37:51–20:55:31 | Other occasion |
| 2026-08-15 | `IMG_3430.CR2`–`IMG_3435.CR2` | 6 | 18:10:08–18:48:18 | Other occasion |
| 2026-08-27 | `IMG_3436.CR2`–`IMG_3540.CR2` | 105 | 02:54:00–03:46:25 | Preceding occasion; if photographed in São Paulo, corrected span is Aug 26, 21:54:00–22:46:25 BRT |
| 2026-08-28 | `IMG_3541.CR2`–`IMG_6126.CR2` | 2,586 | 04:11:23–07:27:15 | **São Paulo partial lunar-eclipse sequence; corrected span is Aug 27, 23:11:23 through Aug 28, 02:27:15 BRT** |

There is a 24 h 24 min 57 s camera-time gap between `IMG_3540.CR2` and `IMG_3541.CR2` (rounded to the nearest second). Together with the corrected eclipse timing, this establishes `IMG_3541.CR2` as the clean start of the eclipse sequence.

## Seven-file exposure brackets

The automated main series consists of **367 complete brackets of seven consecutive files**. Every complete bracket has exactly the same exposure-time order; all 2,569 files in the series were checked and there were **zero sequence mismatches**.

- **Series range:** `IMG_3548.CR2`–`IMG_6116.CR2` inclusive
- **First bracket:** B001 = `IMG_3548.CR2`–`IMG_3554.CR2`
- **Last bracket:** B367 = `IMG_6110.CR2`–`IMG_6116.CR2`
- **First bracket start:** EXIF 2026-08-28 04:14:10.00; corrected BRT 2026-08-27 23:14:10.00
- **Last bracket start:** EXIF 2026-08-28 07:20:28.98; corrected BRT 2026-08-28 02:20:28.98
- **Other fixed settings across the standard series:** ISO 400 and f/6.3

### Exposure order inside every bracket

| Position | File offset from bracket start | Example from B001 | EXIF exposure time | Decimal seconds |
|---:|---:|---:|---:|---:|
| 1 | +0 | `IMG_3548.CR2` | **1/25 s** | 0.0400000 s |
| 2 | +1 | `IMG_3549.CR2` | **1/3200 s** | 0.0003125 s |
| 3 | +2 | `IMG_3550.CR2` | **1/640 s** | 0.0015625 s |
| 4 | +3 | `IMG_3551.CR2` | **1/125 s** | 0.0080000 s |
| 5 | +4 | `IMG_3552.CR2` | **1/5 s** | 0.2000000 s |
| 6 | +5 | `IMG_3553.CR2` | **1 s** | 1.0000000 s |
| 7 | +6 | `IMG_3554.CR2` | **5 s** | 5.0000000 s |

The recorded order is significant: the 1/25 s exposure comes first, followed by the shortest exposure and then progressively longer exposures.

### Bracket/file mapping rule

For an image number `N` from 3548 through 6116:

```text
bracket number = floor((N − 3548) / 7) + 1
position       = ((N − 3548) mod 7) + 1
bracket start  = 3548 + 7 × (bracket number − 1)
bracket end    = bracket start + 6
```

For example, `IMG_5165.CR2` is B232 position 1, so its exposure time is 1/25 s.

### Cadence

Use the first file's EXIF time as the bracket start time. Across the 366 intervals between standard-bracket starts:

- Median interval: **30.00 s**.
- 362 intervals are within 29.00–31.00 s.
- Four discontinuities/resynchronizations occur: B002→B003 = 216.00 s, B023→B024 = 37.00 s, B050→B051 = 39.00 s, and B077→B078 = 27.48 s.
- Within a typical bracket, exposure starts span about 2.8 s; because position 7 is a 5 s exposure, the full bracket finishes about 7.8 s after its start.

Thus “roughly 30 seconds apart” describes bracket **start times**, not the spacing between the seven individual exposures.

### Non-series edge shots

These files belong to the eclipse file range but are not members of the verified repeating bracket series:

| Segment | Files | Exposure-time sequence |
|---|---:|---|
| Initial edge set | `IMG_3541.CR2`–`IMG_3547.CR2` | 1/4000, 1/4000, 1/4000, 1/4000, 1/800, 1/160, 1/30 s |
| Final edge set | `IMG_6117.CR2`–`IMG_6123.CR2` | 1/4000, 1/4000, 1/4000, 1/4000, 1/800, 1/160, 1/30 s |
| Final individual shots | `IMG_6124.CR2`–`IMG_6126.CR2` | 1/4000, 1/4000, 5 s |

The two seven-file edge sets match each other, but they do **not** match the standard bracket sequence and must not be assigned standard bracket numbers. All non-series edge shots are excluded from the coverage ranges below.

## Bracket-only eclipse coverage-band file ranges

Coverage here means **the fraction of the Moon's disk area inside Earth's dark umbra**, using the modeled threshold times in [ECLIPSE_DATA.md](ECLIPSE_DATA.md). The table is clipped to the verified standard bracket series, `IMG_3548.CR2`–`IMG_6116.CR2`; standalone files before and after it are excluded. Each row contains the first and last bracket-member exposure whose corrected timestamp falls within that band. All camera-clock timestamps below are on 2026-08-28.

| Coverage band and direction | File range | Files | EXIF camera-clock span | Corrected São Paulo span (BRT) |
|---|---:|---:|---:|---:|
| Penumbral, before U1; 0% umbral | `IMG_3548.CR2`–`IMG_3771.CR2` | 224 | 04:14:10–04:32:55 | Aug 27 23:14:10–23:32:55 |
| 0% → 20% ingress | `IMG_3772.CR2`–`IMG_4058.CR2` | 287 | 04:33:23–04:53:34 | Aug 27 23:33:23–23:53:34 |
| 20% → 40% ingress | `IMG_4059.CR2`–`IMG_4247.CR2` | 189 | 04:54:02–05:07:02 | Aug 27 23:54:02–Aug 28 00:07:02 |
| 40% → 60% ingress | `IMG_4248.CR2`–`IMG_4443.CR2` | 196 | 05:07:30–05:21:02 | Aug 28 00:07:30–00:21:02 |
| 60% → 70% ingress | `IMG_4444.CR2`–`IMG_4548.CR2` | 105 | 05:21:29–05:28:32 | Aug 28 00:21:29–00:28:32 |
| 70% → 80% ingress | `IMG_4549.CR2`–`IMG_4674.CR2` | 126 | 05:29:00–05:37:32 | Aug 28 00:29:00–00:37:32 |
| 80% → 85% ingress | `IMG_4675.CR2`–`IMG_4751.CR2` | 77 | 05:38:00–05:43:02 | Aug 28 00:38:00–00:43:02 |
| 85% → 90% ingress | `IMG_4752.CR2`–`IMG_4842.CR2` | 91 | 05:43:30–05:49:32 | Aug 28 00:43:30–00:49:32 |
| 90% → maximum ingress | `IMG_4843.CR2`–`IMG_5164.CR2` | 322 | 05:50:00–06:12:31 | Aug 28 00:50:00–01:12:31 |
| Maximum → 90% egress | `IMG_5165.CR2`–`IMG_5479.CR2` | 315 | 06:12:59–06:35:01 | Aug 28 01:12:59–01:35:01 |
| 90% → 85% egress | `IMG_5480.CR2`–`IMG_5577.CR2` | 98 | 06:35:29–06:42:01 | Aug 28 01:35:29–01:42:01 |
| 85% → 80% egress | `IMG_5578.CR2`–`IMG_5654.CR2` | 77 | 06:42:29–06:47:31 | Aug 28 01:42:29–01:47:31 |
| 80% → 70% egress | `IMG_5655.CR2`–`IMG_5780.CR2` | 126 | 06:47:59–06:56:31 | Aug 28 01:47:59–01:56:31 |
| 70% → 60% egress | `IMG_5781.CR2`–`IMG_5885.CR2` | 105 | 06:56:59–07:04:01 | Aug 28 01:56:59–02:04:01 |
| 60% → 40% egress | `IMG_5886.CR2`–`IMG_6081.CR2` | 196 | 07:04:29–07:18:01 | Aug 28 02:04:29–02:18:01 |
| 40% → 36.3% egress; bracket series ends | `IMG_6082.CR2`–`IMG_6116.CR2` | 35 | 07:18:28–07:20:31 | Aug 28 02:18:28–02:20:31 |

The standard bracket series stops 11 min 17.66 s before the modeled 20% egress threshold and 31 min 37.46 s before U4, the end of the partial phase. Its last member, `IMG_6116.CR2`, was captured at 02:20:31.84 BRT with approximately 36.3% modeled umbral coverage. The later standalone files remain documented in the non-series table but are deliberately absent here.

## Bracket files nearest to contacts and thresholds

Only members of `IMG_3548.CR2`–`IMG_6116.CR2` were considered. The offset is the corrected capture time minus the modeled event time. A negative value means the exposure was taken before the threshold.

| Event | Modeled BRT time | Nearest file | Corrected file time | Offset |
|---|---:|---:|---:|---:|
| U1 / partial phase begins | Aug 27 23:33:21.40 | `IMG_3772.CR2` | Aug 27 23:33:23.00 | +1.60 s |
| 20% ingress | Aug 27 23:53:38.90 | `IMG_4058.CR2` | Aug 27 23:53:34.76 | −4.14 s |
| 40% ingress | Aug 28 00:07:24.20 | `IMG_4248.CR2` | Aug 28 00:07:30.00 | +5.80 s |
| 60% ingress | Aug 28 00:21:07.30 | `IMG_4443.CR2` | Aug 28 00:21:02.84 | −4.46 s |
| 70% ingress | Aug 28 00:28:43.10 | `IMG_4548.CR2` | Aug 28 00:28:32.76 | −10.34 s |
| 80% ingress | Aug 28 00:37:36.40 | `IMG_4674.CR2` | Aug 28 00:37:32.76 | −3.64 s |
| 85% ingress | Aug 28 00:43:02.90 | `IMG_4751.CR2` | Aug 28 00:43:02.76 | −0.14 s |
| 90% ingress | Aug 28 00:49:58.60 | `IMG_4843.CR2` | Aug 28 00:50:00.00 | +1.40 s |
| Greatest eclipse | Aug 28 01:12:52.00 | `IMG_5165.CR2` | Aug 28 01:12:59.00 | +7.00 s |
| 90% egress | Aug 28 01:35:17.20 | `IMG_5480.CR2` | Aug 28 01:35:29.00 | +11.80 s |
| 85% egress | Aug 28 01:42:14.80 | `IMG_5577.CR2` | Aug 28 01:42:01.76 | −13.04 s |
| 80% egress | Aug 28 01:47:42.70 | `IMG_5654.CR2` | Aug 28 01:47:31.76 | −10.94 s |
| 70% egress | Aug 28 01:56:38.40 | `IMG_5780.CR2` | Aug 28 01:56:31.76 | −6.64 s |
| 60% egress | Aug 28 02:04:16.00 | `IMG_5886.CR2` | Aug 28 02:04:29.00 | +13.00 s |
| 40% egress | Aug 28 02:18:02.00 | `IMG_6081.CR2` | Aug 28 02:18:01.85 | −0.15 s |
| 20% egress | Aug 28 02:31:49.50 | Not captured in bracket series | Last bracket file is `IMG_6116.CR2` at 02:20:31.84 | −11 min 17.66 s |

## Interpretation limits

- File bands are timestamp-derived; they are not estimates made from image brightness or color.
- EXIF `SubSecTimeOriginal` values are recorded to hundredths of a second and were included when assigning files to bands. The coverage-band spans omit fractions for readability; the nearest-file table preserves them.
- The astronomical threshold model is intended for grouping photographs. Allow about ±1 minute for differences in atmospheric shadow edge and prediction methods.
- The first standard bracket starts inside the penumbral phase. P1 was not captured.
- The standard bracket series ends during the 40%–20% egress band. Ten later standalone files exist through 02:27:15.26 BRT but are excluded from bracket-only ranges. The later 20% threshold, U4, and P4 were not captured.
