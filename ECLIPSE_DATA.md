# Partial lunar eclipse in São Paulo — 2026-08-27/28

- **Location:** São Paulo, SP, Brazil
- **Local time zone:** `America/Sao_Paulo` — BRT (`UTC−03:00`)
- **Event:** Deep partial lunar eclipse, Saros 138
- **Researched:** 2026-08-28
- **Selected prediction model:** Fred Espenak's EclipseWise JPL DE430 calculation with the Herald–Sinnott elliptical atmospheric-shadow model
- **Camera clock correction:** The eclipse CR2 files use mainland Spain summer clock time, five hours ahead of São Paulo. Use `São Paulo BRT = EXIF DateTimeOriginal − 5 hours`. The files contain no EXIF timezone-offset tag. See [PHOTO_FILE_MAP.md](PHOTO_FILE_MAP.md).

The full event was visible from São Paulo. Eclipse contacts are effectively simultaneous for every observer who can see the Moon; the location determines the local clock time and whether the Moon is above the horizon.

## Main eclipse contacts

“Shadow begins/ends” can mean either the faint outer **penumbra** or the dark central **umbra**, so both are recorded here. P1/P4 delimit the whole penumbral event; U1/U4 delimit the photographically obvious partial phase.

| Event | Contact | São Paulo local time (BRT) | Source time, UT1 (≈ UTC) |
|---|---:|---:|---:|
| Penumbral shadow begins | P1 | **2026-08-27 22:23:29.0 −03:00** | 2026-08-28 01:23:29.0 |
| Dark umbral shadow begins / partial phase begins | U1 | **2026-08-27 23:33:21.4 −03:00** | 2026-08-28 02:33:21.4 |
| Greatest eclipse / maximum | — | **2026-08-28 01:12:52.0 −03:00** | 2026-08-28 04:12:52.0 |
| Dark umbral shadow ends / partial phase ends | U4 | **2026-08-28 02:52:09.3 −03:00** | 2026-08-28 05:52:09.3 |
| Penumbral shadow ends | P4 | **2026-08-28 04:01:59.8 −03:00** | 2026-08-28 07:01:59.8 |

At greatest eclipse:

- **Umbral magnitude:** 0.93187 — about 93.19% of the Moon's *diameter* was immersed in the umbra.
- **Calculated umbral obscuration:** 96.374% — the fraction of the Moon's *disk area* inside the umbra; NASA publishes this as 96.3%.
- **Penumbral magnitude:** 1.96645.
- **Partial-phase duration:** 3 h 18 min 47.9 s.
- **Whole penumbral-event duration:** 5 h 38 min 30.8 s.

## Requested umbral-coverage thresholds

Here, **coverage means umbral obscuration: the percentage of the Moon's visible disk area inside Earth's dark umbra**, not eclipse magnitude. Each threshold was crossed twice: once while coverage was increasing and once while it was decreasing.

| Disk-area coverage | Increasing (ingress), São Paulo BRT | Decreasing (egress), São Paulo BRT | Ingress UTC | Egress UTC |
|---:|---:|---:|---:|---:|
| 20% | **2026-08-27 23:53:39** | **2026-08-28 02:31:50** | 2026-08-28 02:53:39 | 2026-08-28 05:31:50 |
| 40% | **2026-08-28 00:07:24** | **2026-08-28 02:18:02** | 2026-08-28 03:07:24 | 2026-08-28 05:18:02 |
| 60% | **2026-08-28 00:21:07** | **2026-08-28 02:04:16** | 2026-08-28 03:21:07 | 2026-08-28 05:04:16 |
| 70% | **2026-08-28 00:28:43** | **2026-08-28 01:56:38** | 2026-08-28 03:28:43 | 2026-08-28 04:56:38 |
| 80% | **2026-08-28 00:37:36** | **2026-08-28 01:47:43** | 2026-08-28 03:37:36 | 2026-08-28 04:47:43 |
| 85% | **2026-08-28 00:43:03** | **2026-08-28 01:42:15** | 2026-08-28 03:43:03 | 2026-08-28 04:42:15 |
| 90% | **2026-08-28 00:49:59** | **2026-08-28 01:35:17** | 2026-08-28 03:49:59 | 2026-08-28 04:35:17 |

## Method and precision

The formal contacts and polynomial Besselian elements come from EclipseWise. The threshold times were calculated from those elements by integrating the overlap of the lunar disk and the Herald–Sinnott elliptical umbra, then solving for each requested area percentage on ingress and egress. The result reproduces NASA's independently published 96.3% maximum obscuration.

The calculation was performed in Terrestrial Dynamical Time and converted with EclipseWise's stated `ΔT = 72.3 s` to UT1, then to BRT by subtracting three hours. UT1 and civil UTC differ by less than one second, below the useful precision here.

Threshold timestamps are model-derived estimates rounded to the nearest second, not independently published contacts. For selecting photographs, allow approximately **±1 minute**: the atmosphere makes Earth's visible shadow edge diffuse, and reputable prediction models differ by several to a few tens of seconds.

## Sources

1. [NASA Scientific Visualization Studio — August 27–28, 2026 Deep Partial Lunar Eclipse](https://svs.gsfc.nasa.gov/5672/) — current event overview; visibility; 04:13 UTC maximum; 96.3% obscuration; distinction between area obscuration and diameter magnitude.
2. [EclipseWise — Partial Lunar Eclipse of 2026 Aug 28](https://eclipsewise.com/lunar/LEprime/2001-2100/LE2026Aug28Pprime.html) — detailed contacts, characteristics, JPL DE430 ephemerides, Besselian elements, `ΔT`, and shadow model. Eclipse predictions by Fred Espenak, EclipseWise.com.
3. [EclipseWise — Enlargement of Earth's Shadows and Lunar Eclipses](https://eclipsewise.com/lunar/LEhelp/LEshadow2.html) and [Herald–Sinnott elliptical-shadow equations (PDF)](https://eclipsewise.com/pubs/images/21CCLE-Shadows.pdf) — atmospheric enlargement and elliptical-umbra method used for the threshold calculation.
4. [NASA Science — Eclipses and the Moon](https://science.nasa.gov/moon/eclipses/) — classification and regional visibility of the 2026-08-28 partial lunar eclipse.
5. [timeanddate — São Paulo local circumstances](https://www.timeanddate.com/eclipse/in/brazil/sao-paulo?iso=20260828) — independent local-time and full-visibility cross-check.
