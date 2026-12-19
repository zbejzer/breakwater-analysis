# Real-world assumptions for analysis and synthetic tests

This document records the measured scene, motion, and camera assumptions used to keep synthetic tests closer to the real breakwater recordings. Measurements are taken from real clip 1 using the raw track export (`raw-track-export` branch) and the current analysis outputs. They are a single-clip reference, not universal constants; synthetic tests may amplify motions slightly to keep errors visible while preserving the observed tendencies.

## 1. Measured reference clip 1 (raw export)

### Field and geometry

- Video: portrait `1080 × 1920 px`, `30 fps`, 778 unmuted frames (`0..777`, 25.9 s); pixels_per_cm = `42.55` (`4.255 px/mm`, `0.235 mm/px`).
- Imaged plane field of view: `25.38 × 45.12 cm` = `0.1145 m²` (compared with the previous synthetic `100 × 80 cm` = `0.80 m²` landscape field).
- Gap angle from config: `-87.67°` (near-vertical gap; `ref` on left, `mov` on right).
- Reference tracks: `x = 2.0–5.5 cm`, `y = 2.9–32.3 cm`; narrow vertical strip width `3.5 cm`, vertical span `29.3 cm`; nearest-neighbour spacing median `3.6 cm` (range `1.3–6.7 cm`).
- Moving tracks: `x = 13.8–21.8 cm`, `y = 3.4–40.5 cm`; spans `8.0 × 37.1 cm`; nearest-neighbour spacing median `4.2 cm` (range `1.0–12.1 cm`).
- Fragment centroids: `15.3 cm` apart (`dx = 13.8 cm`, `dy = 6.6 cm`); inner x-edge gap between point sets `8.3 cm`.
- Track coverage: 16 tracks (`ref_1..8`, `mov_1..8`), full frame coverage after filtering muted duplicate endpoints. Tracker jitter estimate (second-difference robust σ): `0.032 px` = `0.008 mm`.

### Relative fragment motion (after current analysis)

The moving fragment moves much more along the gap than across it: measured motion is predominantly **sliding**, not gap opening/closing.

| Channel | Method | RMS | Peak-to-peak | Peak absolute | Dominant period |
|---|---|---:|---:|---:|---:|
| `sliding_mm` | homography | 0.381 mm | 2.23 mm | 1.29 mm | 5.1 s |
| `opening_mm` | homography | 0.134 mm | 0.68 mm | 0.35 mm | 8.3 s |
| `sliding_mm` | similarity | 0.414 mm | 2.17 mm | 1.35 mm | 5.1 s |
| `opening_mm` | similarity | 0.161 mm | 0.79 mm | 0.50 mm | 4.8 s |
| `rotation_deg` | homography | 0.009° | 0.062° | 0.031° | diagnostic only |
| `rotation_deg` | similarity | 0.040° | 0.201° | 0.113° | diagnostic only |

- Real sliding/opening ratios: peak-to-peak `3.26` (homography) and `2.76` (similarity); RMS `2.85` and `2.57` → sliding dominates by roughly `2.6–3.3×`.
- Real opening/closing is nearly balanced in sign (`~45%` positive, `~55%` negative frames), so “closing” is not a static bias; it is simply smaller than sliding.
- Real motion periods are roughly `5–8 s` for opening and `~5 s` for sliding; a 6 s clip is a short segment and cannot resolve full multi-period signals in its spectrum.

### Camera/reference-plane motion

- Full 26 s reference motion: raw centroid peak-to-peak `75 × 88 px` (`17.7 × 20.6 mm`); similarity-fit camera translation `83 × 100 px` peak-to-peak; rotation `2.33°` peak-to-peak; zoom `3.0%` peak-to-peak; speed mean `5.55 mm/s`, max `27 mm/s`.
- Typical 6 s window (median over 20 windows): raw centroid peak-to-peak `23 × 29 px` (`5.5 × 6.8 mm`); translation RMS `2.35 mm`; speed mean `5.15 mm/s`, max `15.7 mm/s`; rotation `0.53°` peak-to-peak; zoom `1.16%` peak-to-peak.
- Motion is irregular/multi-frequency: dominant periods around `7.5 s`, `4.5 s`, and `2.3 s` (slow drift plus faster wobble), not a single sinusoid.
- Non-similarity/projective residual across `ref_*` tracks: full clip mean per-frame max `0.155 mm` (`0.66 px`), overall max `0.555 mm` (`2.36 px`); typical 6 s window median mean-max `0.066 mm` (`0.28 px`), max `0.132 mm` (`0.56 px`). It is small but well above tracker jitter.

## 2. Synthetic test configuration assumptions

These targets keep exact synthetic world-plane truth, 180 frames at 30 fps (6 s short segment), 8 `ref_*` + 8 `mov_*` tracks, and no noise/dropouts unless a test is specifically about noise. The measured values above remain the reference; synthetic tests use rounded/zoomed values with the same proportions for simplicity and clearer pixel observations.

### Base scene (`SIMPLE_CASE` and angle variants)

- Image: standard landscape 16:9 `1920 × 1080 px`, `pixels_per_cm = 40.0` (`4 px/mm`, `0.25 mm/px`), field `48.0 × 27.0 cm`; this restores the preferred earlier `1920 × 1080` 16:9 zoom level directly on a standard canvas (no inflated-resolution intermediate); base `gap_angle_deg = 0°` (horizontal gap for simplicity; rotated-gap behavior is covered by the angle variants).
- Point template: clean integer pixel coordinates `x = 660, 860, 1060, 1260`; rows `ref y = 750, 900`, `mov y = 180, 330` (centred on the `1920 × 1080` image, horizontal gap through image centre; physical template unchanged across zoom/resolution changes).
- Template physical geometry at `4 px/mm`: point spacing `5.0 cm` along-gap and `3.75 cm` across rows; fragment centroids `14.25 cm` apart (inner row gap `10.5 cm`); point cluster extent about `15 × 18 cm` in the `48 × 27 cm` field. This preserves the measured spacing/centroid scale and proportions while remaining compact for all gap-angle rotations (template radius ~`11.7 cm` vs `13.5 cm` half-height); previews render natively at `1920 × 1080` with no downscaling.
- Relative motion: rounded slightly amplified values with the real sliding-dominant tendency: `opening_amplitude_mm = 1.0` with period `6.0 s`; `sliding_amplitude_mm = 2.5` with period `5.0 s` (sliding/opening amplitude ratio `2.5`, close to real RMS ratio `2.6–2.8`).
- Amplification: peak-to-peak opening `2.0 mm` vs real `0.68–0.79 mm` (~2.5–2.9×); peak-to-peak sliding `5.0 mm` vs real `2.17–2.23 mm` (~2.2×). This keeps errors visible above CSV rounding/test tolerances.

### Similarity camera shake

- Rounded realistic similarity shake, zero/identity at `t = 0`: `translation_x_mm = 3.0` / `3.0 s`; `translation_y_mm = 3.0` / `4.0 s`; `rotation_deg = 0.3` / `5.0 s`; `zoom = 0.01` (`1%`) / `6.0 s`.
- Rationale: matches real typical 6 s translation p2p (~6 mm), slightly amplifies real roll/zoom (`0.53°` / `1.16%` p2p → `0.6°` / `2.0%` p2p), and mixes slower periods within the measured `~2–8 s` range. Both methods must remove this completely.

### Static tilted camera stress baseline

- Keep the static tilted-camera stress case at `tilt_deg = 20°`, `height_mm = 1000` to demonstrate perspective bias clearly; it is a stress condition, not typical handshake.
- Uses the new horizontal-gap base geometry/scale; both methods remain identical because the reference correction is identity, and both show world-plane bias above test tolerance (opening bias larger than sliding on the horizontal gap, matching the original expectation).

### Perspective camera shake

- Fronto-parallel reference frame (`H₀ = I`, points equal the gap-rotated base layout; with base gap `0°` this is the ideal template), centre-anchored dynamic pinhole tilt `tilt_x = 0.2°` / `4.0 s`, `tilt_y = 0.1°` / `6.0 s`, `height_mm = 1000` (plane/image centre kept fixed to isolate projective keystone from rotation-induced global image translation).
- Rationale: typical real 6 s projective residual is ~`0.28 px` mean-max (`0.066 mm`); at this resolution/tilt the similarity bias is small (`order 0.02–0.05 mm`) but measurable, while homography remains at CSV rounding. The perspective test criterion is opening error `> 0.01 mm` and max error `≥ 10× homography`.

## 3. Test-review consequences

- Synthetic base, gap-angle, similarity-camera-shake, static-tilt, and perspective-camera-shake cases must be updated to the assumptions above; tracked clip-1 fixture tests already use real clip-1 data/config and need no config change.
- Generator must convert camera translation from millimetres to pixels using `pixels_per_cm` and scale static/perspective projections by physical pixel scale; previews must preserve the case aspect ratio and render scaled previews.
- Existing studies validated on the old `100 × 80 cm`, `10 px/cm`, opening-dominant synthetic geometry are revalidated under the new version; historical observations remain in their files as history where required.


## 4. Validation against current tests (version 0.2.0)

- Ideal + gap-angle cases (8 configs): max motion error `0.000503 mm` for both methods, zero point errors, no warnings/exclusions.
- Similarity camera shake (base and 45°): max motion error `0.000564 mm` homography, `0.000503 mm` similarity, zero point errors, no warnings/exclusions.
- Static 20° tilt stress baseline (horizontal gap): both methods identical, max errors `0.102 mm` opening, `0.061 mm` sliding, `0.005°` rotation, point max `0.026 mm`, no warnings/exclusions.
- Realistic centre-anchored perspective camera shake (`tilt_x=0.2°`, `tilt_y=0.1°`, native `1920 × 1080` 16:9 horizontal-gap base): homography max error `0.000564 mm`; similarity max error `0.047101 mm` (opening `0.047101 mm`, sliding `0.015595 mm`, rotation `0.013°`), max point `0.033 mm`, no warnings/exclusions.
- Tracked clip-1 regression fixture already uses real clip-1 `1080 × 1920 px`, `pixels_per_cm = 42.55`, `gap_angle_deg = -87.67` data/config and needed no configuration change.
- 20× stronger-tilt stress case (`tilt_x=4.0°`, `tilt_y=2.0°`, separate centre-anchored case; originally 10× and increased): homography max error `0.000564 mm`; similarity max error `0.777975 mm` (opening `0.777975 mm`, sliding `0.321694 mm`, total `0.734144 mm`, rotation `0.257°`), max point `0.674 mm`, no warnings/exclusions; similarity errors scale `16.52–22.01×` for the 20× tilt increase and raw apparent total max remains `2.97 mm` vs `2.82 mm` realistic (Study 08).
- Full test suite passed with 25 tests; detailed observations are recorded in `docs/analysis/studies/`.
