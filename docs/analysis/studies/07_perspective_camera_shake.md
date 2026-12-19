# Study 07: Perspective camera shake with fronto-parallel reference frame

**Status:** Validated (seventh amendment is current centre-anchored perspective model; sixth amendment and earlier retained below)
**Program version validated:** 0.2.0 for seventh amendment; prior amendments retained below
**Registration:** Original expectation pre-registered before implementation and unchanged; amendments below were pre-registered before their respective runs.

## Question

When the reference frame is fronto-parallel (`H₀ = I`) and later frames undergo projective camera tilt/shake, does `homography` recover world-plane fragment motion while `similarity` shows a measurable bias from the unmodeled inter-frame perspective change?

## Assumptions and conventions

- Synthetic truth is world-plane rigid fragment motion in millimetres; camera projection is an observation transform only.
- The reference frame is `t = 0` with a fronto-parallel pinhole camera (identity projection at nominal central scale 1 px = 1 mm, camera height 1000 mm).
- Planned camera motion is purely projective/tilt shake, zero at `t = 0`: planned amplitudes are tilt_x = 5° with 2 s period and tilt_y = 3° with 3 s period; no similarity translation/roll/zoom motion and no static tilt of the reference view.
- Scene/case settings otherwise match the simple synthetic case: gap angle 0°, 180 frames at 30 fps, 8 `ref_*` + 8 `mov_*` points, opening 10 mm amplitude / 2 s period, sliding 5 mm amplitude / 3 s period, no noise/dropouts.
- Because the reference view is fronto-parallel, the static-view perspective bias measured in Study 03 should be absent; any large similarity error should be attributable specifically to inter-frame perspective motion.

## Setup and input

Planned `PERSPECTIVE_CAMERA_SHAKE_CASE` under `tests/fixtures/synthetic/`, evaluated for both `homography` and `similarity` via the analysis CLI and synthetic e2e tests, with previews generated through `--generate-previews`. Exact model implementation will be added after this pre-registration.

## Expected results and pass criteria

Pre-registered expectation before implementation:

- `homography` recovers the known world-plane sliding/opening/total/rotation truth to CSV rounding: max motion error ≤ 0.002 mm, point errors ≤ 0.002 mm, no warnings, no automatic exclusions.
- `similarity` shows a substantial, measurable bias because it cannot represent the projective change between frames: expected opening error > 0.1 mm (and/or a rotation bias clearly above the numerical rounding floor), with similarity error at least 10× larger than homography error.
- Both methods should show the same raw camera-shake observation before correction; after correction, homography output should match truth while similarity output should deviate in opening and rotation.
- No static-view baseline bias should be needed to explain the homography/similarity difference; if homography does not recover truth within tolerance, that falsifies the camera-projection implementation or reveals a conditioning issue.
- Current summary output may not automatically warn about similarity perspective bias; if so, that is an observation to record and a potential follow-up rather than a reason to alter the pre-registered expectation.

## Amendment 1 (2026-12-18, superseded): reduced camera motion

Preview review found the original tilt motion far too fast and too large: `tilt_x = 5° / 2 s` and `tilt_y = 3° / 3 s` produced raw apparent swings around ±100 mm. This amendment reduced the perspective camera motion to `tilt_x = 1.0° / 4.0 s`, `tilt_y = 0.5° / 6.0 s`, `height_mm = 1000`, with no similarity/static tilt, while keeping the old `1000 × 800 px` / `10 px/cm` base geometry. It was superseded by Amendment 2 below after real clip-1 reference-track analysis.

Revised expectation and pass criteria pre-registered before rerunning:

- `homography` still recovers world-plane motion to CSV rounding: max motion error ≤ 0.002 mm, point errors ≤ 0.002 mm, no warnings, no automatic exclusions.
- `similarity` still shows a measurable perspective bias, but at realistic scale: expected opening error > 0.1 mm and rotation bias above the numerical rounding floor, with maximum similarity error ≥ 10× homography error.
- Raw apparent camera motion should be roughly an order of magnitude slower and smaller than the original ±100 mm swings while remaining visibly projective; preview grid divergence should still be visible.
- Summary behavior should remain documented honestly: any warning is checked against whether it identifies perspective failure or only movement-vs-uncertainty.

## Observed results — original pre-registered case (version 0.1.1, historical)

Validated against current version 0.1.1 with the original `tilt_x = 5° / 2 s`, `tilt_y = 3° / 3 s`:

| Method | Max sliding error | Max opening error | Max total error | Max rotation error | Max motion error | Warnings | Auto exclusions |
|---|---:|---:|---:|---:|---:|---|---|
| `homography` | 0.000609 mm | 0.000746 mm | 0.000642 mm | 0.000° | 0.000746 mm | none | none |
| `similarity` | 4.448 mm | 6.731 mm | 6.731 mm | 0.984° | 6.731 mm | sliding movement RMS 1.62 mm within 2× measurement uncertainty 2.04 mm | none |

- Reference frame check: frame 1 (`t = 0`) points match the ideal plane coordinates exactly, confirming the fronto-parallel identity projection.
- Both methods used 180 of 180 frames (100%), duration 6.0 s, longest gap 0.00 s.
- `homography` point report: all 16 points had error 0.000 mm, coverage 100%, and weights near 0.12; held-out reference uncertainty was reported as 0.00 mm opening/sliding RMS at the CSV rounding floor.
- `similarity` point report: maximum point error 7.527 mm; reference errors 1.29–2.92 mm and moving errors 2.80–7.53 mm; no points were automatically excluded despite the large residuals.
- `similarity` summary: measurement uncertainty 1.23 mm opening / 2.04 mm sliding RMS (95% below 3.87 mm); opening peak-to-peak 31.61 mm / RMS 11.06 mm (dominant period 2.0 s); sliding peak-to-peak 6.79 mm / RMS 1.62 mm (2.8 s); rotation peak-to-peak 1.97° / RMS 0.68°.
- The similarity summary emitted a warning that sliding movement is within 2× measurement uncertainty; this is an indirect unreliability warning, not an explicit perspective-model warning or homography/similarity comparison.
- Generated preview artifacts were verified by inspection (`build/tests/synthetic/perspective_camera_shake/preview.png` and `preview.gif`, ignored by git): they show the fronto-parallel reference, dynamic tilt, projected world-grid vs camera-grid divergence, and raw apparent motion.
- Full suite: 24 tests pass.

## Interpretation

All pre-registered pass criteria were met. Homography recovers world-plane motion to CSV rounding under purely projective dynamic camera tilt, while similarity cannot represent the inter-frame projective change and produces large opening, sliding, and rotation biases (maximum error about 9000× larger). Because the reference frame is fronto-parallel, this confirms that the discrepancy comes from inter-frame perspective handling rather than static reference-view bias.

The current analyzer does not explicitly detect perspective-model failure by comparing methods. The similarity warning came from its movement-versus-uncertainty rule, while none of the similarity tracks were auto-excluded despite large residuals, consistent with the reliability-diagnostic limitations recorded in Studies 04–05 and `ROADMAP.md`.

## Conclusion and follow-up

The fronto-parallel reference perspective camera-shake case is validated and kept as a synthetic e2e test with preview support. Follow-ups belong in `ROADMAP.md`: add an explicit perspective/homography-vs-similarity disagreement diagnostic or warning, extend to rotated gap/noise variants, and add tilted-reference-view perspective tests only after reference-plane rectification is implemented.


### Amendment 1 observed run (old geometry, superseded)

On the old `1000 × 800 px`, `10 px/cm` geometry the `1.0° / 0.5°` run gave homography max motion error `0.000806 mm` (no warnings/exclusions, point errors `0.000 mm`), similarity max opening error `1.368 mm`, sliding `0.481 mm`, rotation `0.168°`, max point error `1.477 mm`, no warnings or exclusions, and opening/sliding RMS `7.13 / 3.57 mm`. The run was not committed to the study record before Amendment 2 because the entire test base geometry was recalibrated to the real-world assumptions.

## Amendment 2 (2026-12-18): real-world assumptions and scale

Real clip-1 raw `ref_*` analysis and the synthetic-configuration policy are documented in `../real_world_assumptions.md` (portrait `1080 × 1920 px`, `42.55 px/cm`, `gap_angle = -87.67°`, sliding-dominant motion, slightly amplified base movement, real-scale camera translation). The perspective case is revised to `tilt_x = 0.2° / 4.0 s`, `tilt_y = 0.1° / 6.0 s`, `height_mm = 1000`, still fronto-parallel at `t = 0` and without similarity/static tilt, using the new base scene/geometry and motion.

Second-amendment expectation and pass criteria pre-registered before rerunning:

- `homography` recovers world-plane motion to CSV rounding: max motion error ≤ 0.002 mm, point errors ≤ 0.002 mm, no warnings, no automatic exclusions.
- `similarity` shows a measurable but modest perspective bias at realistic tilt: expected opening error order `~0.02 mm` and above `0.01 mm`, rotation bias above the numerical rounding floor, and maximum similarity error ≥ 10× homography error.
- Raw apparent camera motion is comparable in scale/speed to real hand shake over a 6 s window, and projective grid distortion is small but visible in previews.
- Summary warnings are documented honestly: if a warning appears, record whether it identifies perspective failure or only movement-vs-uncertainty.

## Amendment 2 observed results

Validated against current version 0.2.0 with real-scale `1080 × 1920 px`, `42.55 px/cm`, `gap_angle = -87.67°`, opening 0.8 mm / 6 s, sliding 2.4 mm / 5 s, and perspective tilt `0.2° / 4 s` plus `0.1° / 6 s`:

| Method | Max sliding error | Max opening error | Max total error | Max rotation error | Max motion error | Warnings | Auto exclusions |
|---|---:|---:|---:|---:|---:|---|---|
| `homography` | 0.000513 mm | 0.000538 mm | 0.000526 mm | 0.000° | 0.000538 mm | none | none |
| `similarity` | 0.034741 mm | 0.018154 mm | 0.034741 mm | 0.029° | 0.034741 mm | none | none |

- Reference frame check: frame 1 (`t = 0`) points equal the gap-rotated ideal base layout exactly, confirming fronto-parallel camera projection identity.
- Both methods used 180 of 180 frames (100%), duration 6.0 s, longest gap 0.00 s.
- `homography` point report: all 16 points error `0.000 mm`, coverage 100%, no automatic exclusions; held-out reference uncertainty reported `0.00 mm` RMS at the CSV rounding floor.
- `similarity` point report: maximum point error `0.017 mm`, no automatic exclusions; held-out reference uncertainty `0.00 mm` opening / `0.01 mm` sliding RMS; opening RMS `0.58 mm`, sliding RMS `1.66 mm`, rotation peak-to-peak `0.05°` / RMS `0.02°`.
- Raw apparent motion from the perspective-only camera: reference centroid peak-to-peak `3.5 × 7.0 mm`, max centroid displacement `3.8 mm`; moving-relative centroid peak-to-peak `1.75 × 4.74 mm` — comparable in scale/period to a real 6 s hand-shake window.
- No warnings were emitted for either method; the summary still does not contain an explicit homography/similarity perspective-disagreement diagnostic.
- Full test suite passed with 24 tests.

All second-amendment pass criteria were met: homography error `0.000538 mm ≤ 0.002 mm`; similarity opening error `0.018154 mm > 0.01 mm`; similarity max error `0.034741 mm` is `~65×` homography error (`≥10×`).

## Amendment 2 interpretation

At realistic tilt scale, homography still removes pure inter-frame projective motion to CSV rounding, while similarity shows a small but clearly measurable perspective bias (`0.018 mm` opening, `0.035 mm` sliding, `0.029°` rotation) that is roughly in the same order as the real clip-1 homography-vs-similarity opening difference. The experiment confirms the geometric tendency without exaggerating camera motion; absolute bias is smaller than the earlier amplified cases because both tilt and fragment motion amplitudes are now near real-world scale. The analyzer still does not explicitly report the method disagreement as a perspective warning.

## Amendment 2 conclusion and follow-up

The fronto-parallel perspective camera-shake test is validated under the real-world assumptions in `../real_world_assumptions.md` and remains in the synthetic e2e suite with preview generation. Historical 0.1.1 and Amendment 1 observations are retained above. Follow-ups in `ROADMAP.md` remain: explicit homography/similarity disagreement or perspective warning, rotated-gap/noise variants, and tilted-reference-view tests after rectification.


## Amendment 3 (2026-12-18): horizontal gap, rounded values, and zoomed resolution

To simplify synthetic tests while preserving proportions, the base test configuration is changed to a horizontal gap (`gap_angle_deg = 0`; angle cases continue to cover rotated gaps), rounded motions (`opening = 1.0 mm / 6 s`, `sliding = 2.5 mm / 5 s`), and a uniform resolution zoom: `2160 × 3840 px` at `pixels_per_cm = 80` (`8 px/mm`, 2× pixel sampling of the previous template) with doubled point pixel coordinates. Physical proportions remain ~real-scale (`27 × 48 cm` field), while pixel observations are larger/easier to inspect. The perspective tilt stays `tilt_x = 0.2° / 4 s`, `tilt_y = 0.1° / 6 s`, `height_mm = 1000`, fronto-parallel at `t = 0`, without similarity/static tilt.

Third-amendment expectation and pass criteria pre-registered before rerunning:

- `homography` recovers world-plane motion to CSV rounding: max motion error ≤ 0.002 mm, point errors ≤ 0.002 mm, no warnings, no automatic exclusions.
- `similarity` still shows measurable realistic perspective bias: expected opening error order `~0.02 mm` and above `0.01 mm`, rotation bias above rounding floor, and max similarity error ≥ 10× homography error.
- Raw apparent motion scale/proportions match the Amendment 2 regime apart from the 2× pixel sampling; previews show horizontal-gap layout, projected grid divergence, and no distortion/overlap regressions.
- Observations from Amendment 2 (0.2.0 pre-simplification) remain recorded above as history; Amendment 3 validation will supersede them as the current test result.

## Amendment 3 observed results

Validated against current version 0.2.0 with horizontal gap `0°`, zoomed `2160 × 3840 px` at `80 px/cm` (`8 px/mm`), opening `1.0 mm / 6 s`, sliding `2.5 mm / 5 s`, and perspective tilt `0.2° / 4 s` plus `0.1° / 6 s`:

| Method | Max sliding error | Max opening error | Max total error | Max rotation error | Max motion error | Warnings | Auto exclusions |
|---|---:|---:|---:|---:|---:|---|---|
| `homography` | 0.000474 mm | 0.000528 mm | 0.000503 mm | 0.000° | 0.000528 mm | none | none |
| `similarity` | 0.015595 mm | 0.047101 mm | 0.033351 mm | 0.013° | 0.047101 mm | none | none |

- Reference frame check: frame 1 (`t = 0`) points equal the ideal horizontal-gap template, confirming fronto-parallel camera projection identity.
- Both methods used 180 of 180 frames (100%), duration 6.0 s, longest gap 0.00 s.
- `homography` point report: all 16 points error `0.000 mm`, coverage 100%, no automatic exclusions.
- `similarity` point report: maximum point error `0.033 mm`, no automatic exclusions.
- Raw apparent motion retained the same physical scale/proportions as Amendment 2 with 2× pixel sampling; previews show horizontal-gap layout and grid divergence.
- No warnings were emitted for either method; the analyzer still lacks an explicit homography/similarity perspective-disagreement warning.
- Full test suite passed with 24 tests.

All third-amendment pass criteria were met: homography `0.000528 mm ≤ 0.002 mm`; similarity opening error `0.047101 mm > 0.01 mm`; similarity max error `0.047101 mm` is `~89×` homography error (`≥10×`). The observed similarity opening error was larger than the pre-registered rough `~0.02 mm` expectation (about `0.05 mm`), still same order and well within the pre-registered criterion; the expectation was not edited.

## Amendment 3 interpretation

The simplified horizontal-gap, rounded-motion, zoomed-resolution configuration preserves the intended tendency: homography recovers world-plane motion to CSV rounding while similarity shows a modest realistic perspective bias (`~0.047 mm` opening, `~0.016 mm` sliding, `0.013°` rotation). The larger opening error relative to Amendment 2 follows the rounded-up opening amplitude (1.0 vs 0.8 mm) and zoomed observation scale; no static-view bias is involved because the reference frame is fronto-parallel.

## Amendment 3 conclusion and follow-up

This configuration/result was superseded by Amendment 4 below (landscape aspect and further pixel zoom). Historical 0.1.1 and Amendment 1 observations remain above for traceability. Follow-ups in `ROADMAP.md` remain: explicit homography/similarity disagreement or perspective warning, rotated-gap/noise variants, and tilted-reference-view tests after rectification.


## Amendment 4 (2026-12-18): observation-only landscape aspect and further pixel zoom

To make previews/observations easier without changing physical results, the synthetic base canvas is switched to a horizontal 16:9 landscape format with higher pixel sampling while preserving the physical point template, physical field proportions, movement amplitudes, camera physics, and truth: `image_size_px = (7680, 4320)` (was `2160 × 3840`), `pixels_per_cm = 160` (`16 px/mm`, 2× the previous pixel sampling), field `48 × 27 cm` (transposed landscape equivalent of the previous `27 × 48 cm` field), with the same physical template offsets resulting in new pixel grid `xs = 2640, 3440, 4240, 5040`, `ref y = 3000, 3600`, `mov y = 720, 1320`. Base gap remains horizontal `0°`; motion remains opening `1.0 mm / 6 s`, sliding `2.5 mm / 5 s`; perspective tilt remains `0.2° / 4 s`, `0.1° / 6 s`, height `1000 mm`. Preview output becomes landscape `1920 × 1080`.

Fourth-amendment expectation and pass criteria pre-registered before rerunning:

- Because only pixel sampling/aspect canvas change and physical geometry is preserved, all analysis outputs in millimetres/degrees should match Amendment 3 within CSV-rounding/test tolerances: homography max motion error ≤ 0.002 mm with no warnings/exclusions/point errors, and similarity opening error remains > 0.01 mm with max error ≥ 10× homography.
- No new physical bias should appear; static/perspective/ideal results should retain the Amendment 3 physical values/tendencies.
- Previews render in landscape without clipping any angle-rotated template points or titles.

## Amendment 4 observed results

Validated against current version 0.2.0 on landscape `7680 × 4320 px`, `pixels_per_cm = 160` (`16 px/mm`), horizontal gap `0°`, opening `1.0 mm / 6 s`, sliding `2.5 mm / 5 s`, perspective tilt `0.2° / 4 s` plus `0.1° / 6 s`:

| Method | Max sliding error | Max opening error | Max total error | Max rotation error | Max motion error | Warnings | Auto exclusions |
|---|---:|---:|---:|---:|---:|---|---|
| `homography` | 0.000474 mm | 0.000478 mm | 0.000503 mm | 0.000° | 0.000503 mm | none | none |
| `similarity` | 0.015595 mm | 0.047101 mm | 0.033351 mm | 0.013° | 0.047101 mm | none | none |

- Results match Amendment 3 in physical units within CSV-rounding precision: similarity errors are unchanged to 6 decimals; homography differences are only at the `~1e-4 mm` rounding level (max `0.000503 mm` vs `0.000528 mm`).
- Reference frame check passes (frame 1 equals ideal horizontal-gap template); both methods use 180/180 frames over 6.0 s.
- `homography`: zero point errors, no warnings, no automatic exclusions. `similarity`: max point error `0.033 mm`, no warnings, no automatic exclusions.
- Full test suite passed with 24 tests; landscape preview output is `1920 × 1080`.

All fourth-amendment criteria were met: homography `0.000503 mm ≤ 0.002 mm`; similarity opening `0.047101 mm > 0.01 mm`; max error ratio `0.047101 / 0.000503 ≈ 94× ≥ 10×`.

## Amendment 4 interpretation

Changing canvas aspect ratio to landscape and increasing pixel sampling to `16 px/mm` while preserving physical template geometry and camera physics left the analysis results in mm/degrees unchanged to the expected CSV-rounding level, confirming those settings affect observation convenience/resolution rather than physical test outcomes.

## Amendment 4 conclusion and follow-up

The current validated perspective-shake configuration uses the landscape zoomed base (`7680 × 4320`, `160 px/cm`, horizontal gap) and produces landscape `1920 × 1080` previews. Earlier amendment observations remain above for history.


## Amendment 5 (2026-12-18): zoom the field/observations instead of adding resolution

Increasing the canvas resolution was not the desired solution: the preview still looked small because the physical field stayed large relative to the template. This amendment keeps a modest landscape 4:3 canvas (`2000 × 1500 px`, ~3 MP, down from `7680 × 4320`) and performs an optical-style zoom by using `pixels_per_cm = 60` (`6 px/mm`) with the same physical template/camera geometry, giving a `33.3 × 25.0 cm` field instead of `48 × 27 cm`. The physical template offsets are unchanged, giving clean point pixel coordinates `xs = 550, 850, 1150, 1450`, `ref y = 1065, 1290`, `mov y = 210, 435`. Preview output becomes landscape `1920 × 1440` at effective `5.76 px/mm` (previously effective `4 px/mm` in `1920 × 1080`), making template, motion, and errors ~44% larger in the displayed preview without increasing resolution. Base gap remains horizontal `0°`; motion/tilt/config remain opening `1.0 mm / 6 s`, sliding `2.5 mm / 5 s`, perspective `0.2° / 4 s` + `0.1° / 6 s`, height `1000 mm`.

Fifth-amendment expectation and pass criteria pre-registered before rerunning:

- Physical results in mm/degrees should remain identical to Amendment 4 within CSV-rounding tolerances: homography ≤ `0.002 mm` with no warnings/exclusions/point errors; similarity opening error remains > `0.01 mm` with max error ≥ `10×` homography.
- Angle-rotated template points and camera-shaken/perspective/static cases must remain inside the `2000 × 1500` frame; preview renders landscape `1920 × 1440` at the larger effective px/mm without clipping/overlap.
- Static tilt bias and ideal/similarity-shake tendencies must be preserved.

## Amendment 5 observed results

Validated against current version 0.2.0 on modest landscape `2000 × 1500 px`, `pixels_per_cm = 60` (`6 px/mm`), field `33.3 × 25.0 cm`, horizontal gap `0°`, opening `1.0 mm / 6 s`, sliding `2.5 mm / 5 s`, perspective tilt `0.2° / 4 s` plus `0.1° / 6 s`:

| Method | Max sliding error | Max opening error | Max total error | Max rotation error | Max motion error | Warnings | Auto exclusions |
|---|---:|---:|---:|---:|---:|---|---|
| `homography` | 0.000474 mm | 0.000528 mm | 0.000507 mm | 0.000° | 0.000528 mm | none | none |
| `similarity` | 0.015590 mm | 0.047101 mm | 0.033351 mm | 0.013° | 0.047101 mm | none | none |

- Physical results match Amendments 3–4 within CSV-rounding precision: similarity errors unchanged to 6 decimals (`0.047101 mm` opening); homography differs by `~1e-4 mm` rounding.
- All 8 angle-rotated base cases stay inside the `2000 × 1500` frame after checking generated point bounds; static/camera/perspective cases also fit.
- `homography`: zero point errors, no warnings, no automatic exclusions. `similarity`: max point error `0.033 mm`, no warnings, no automatic exclusions.
- Preview output is landscape `1920 × 1440` at effective `5.76 px/mm` (vs `1920 × 1080` at effective `4 px/mm` in Amendment 4); selected preview generation passed and inspection showed larger template/motion/grid features without clipping.
- Full test suite passed with 24 tests.

All fifth-amendment pass criteria were met: homography `0.000528 mm ≤ 0.002 mm`; similarity opening `0.047101 mm > 0.01 mm`; max error ratio `0.047101 / 0.000528 ≈ 89× ≥ 10×`.

## Amendment 5 interpretation

The observation improvement comes from optically zooming the field (smaller physical field on a modest 4:3 canvas, higher effective preview px/mm), not from inflating image resolution. Physical results in mm/degrees are unchanged to CSV rounding, and the zoom stays within the margin required for full rotated angle variants.

## Amendment 5 conclusion and follow-up

This is the current validated observation-oriented test configuration. Earlier 0.1.1 and Amendment 1–4 observations remain above for traceability. Further optical zoom would require splitting the angle-test template/field from the main horizontal-gap case so rotated points keep enough frame margin; that is not needed for current tests.


## Amendment 6 (2026-12-18): restore the previous 1920 × 1080 16:9 zoom level without inflated canvas resolution

The previous 16:9 landscape observation zoom (effective `4 px/mm` in a `1920 × 1080` preview, field `48 × 27 cm`) was preferred, but it had been produced on an inflated `7680 × 4320` canvas at `16 px/mm`. This amendment reproduces that same field/zoom level directly on a standard `1920 × 1080` canvas with `pixels_per_cm = 40` (`4 px/mm`, field `48 × 27 cm`), giving clean point pixel coordinates `xs = 660, 860, 1060, 1260`, `ref y = 750, 900`, `mov y = 180, 330` at the same physical template offsets as the current real-world assumptions. Base gap remains horizontal `0°`; motion remains opening `1.0 mm / 6 s`, sliding `2.5 mm / 5 s`; camera and perspective scales remain the current rounded real-world values; preview output is native `1920 × 1080` at `4 px/mm`.

Sixth-amendment expectation and pass criteria pre-registered before rerunning:

- Physical results should match Amendments 4–5 within CSV-rounding tolerances: homography ≤ `0.002 mm`, zero point errors/warnings/exclusions; similarity opening error `> 0.01 mm` with max error ≥ `10×` homography; static tilt bias/tendencies unchanged.
- All angle-rotated template points and camera/static/perspective cases remain inside the `1920 × 1080` frame.
- Preview renders at native `1920 × 1080` matching the previous 16:9 zoom level without resolution bloat.

## Amendment 6 observed results

Validated against current version 0.2.0 on native landscape `1920 × 1080 px`, `pixels_per_cm = 40` (`4 px/mm`), field `48.0 × 27.0 cm`, horizontal gap `0°`, opening `1.0 mm / 6 s`, sliding `2.5 mm / 5 s`, perspective tilt `0.2° / 4 s` plus `0.1° / 6 s`:

| Method | Max sliding error | Max opening error | Max total error | Max rotation error | Max motion error | Warnings | Auto exclusions |
|---|---:|---:|---:|---:|---:|---|---|
| `homography` | 0.000474 mm | 0.000564 mm | 0.000519 mm | 0.000° | 0.000564 mm | none | none |
| `similarity` | 0.015595 mm | 0.047101 mm | 0.033351 mm | 0.013° | 0.047101 mm | none | none |

- Results match the physical amendments within CSV-rounding precision: similarity errors unchanged to 6 decimals (`0.047101 mm` opening); homography differs at `~1e-4 mm` rounding from the higher-resolution run.
- Bounds check passed for all angle variants, camera-shake, static-tilt, and perspective cases inside `1920 × 1080`.
- `homography`: zero point errors, no warnings, no automatic exclusions. `similarity`: max point error `0.033 mm`, no warnings, no automatic exclusions.
- Preview renders natively at `1920 × 1080` (`4 px/mm`) with no downscaling/inflated canvas; selected preview generation passed and inspected cleanly.
- Full test suite passed with 24 tests.

All sixth-amendment criteria were met: homography `0.000564 mm ≤ 0.002 mm`; similarity opening `0.047101 mm > 0.01 mm`; max error ratio `0.047101 / 0.000564 ≈ 84× ≥ 10×`.

## Amendment 6 interpretation

This restores the preferred `1920 × 1080` 16:9 observation zoom/field on a standard canvas, without the inflated `7680 × 4320` intermediate resolution, while keeping the current real-world-derived proportions, rounded motions, camera scales, and sliding/opening tendencies. Physical results remain unchanged within CSV rounding.

## Amendment 6 conclusion and follow-up

This is the current validated test configuration: standard `1920 × 1080` canvas at `40 px/cm`, horizontal gap, real-scale physical template and motions, native `1920 × 1080` previews. Earlier amendment observations remain above for traceability. The separate stronger-tilt stress case (currently 20× realistic after a 10× original) and its error-scaling data are recorded in Study 08 (`08_perspective_tilt_stress.md`).


## Amendment 7 (2026-12-18): centre-anchored dynamic perspective tilt

The previous dynamic perspective model used a physical pinhole camera rotation about its optical centre, which coupled the intended perspective/keystone change with a large global image shift (`~f tan(tilt)`: about `10 px` at `0.2°`, `~100 px` at `2°`). That made the stronger-tilt stress preview look like much bigger camera movement even though world fragment truth motion was unchanged. This amendment post-translates each tilted projection so the plane/image centre stays fixed, isolating the projective distortion from rotation-induced global image translation (equivalent to camera orbit/target tracking; consistent with the centre-fixed static tilt model).

Seventh-amendment expectation and pass criteria pre-registered before rerunning:

- Because a common image-plane translation is absorbed exactly by both similarity and homography reference fits, all analysis outputs/errors in mm/degrees should remain unchanged to CSV rounding from Amendment 6 and Study 08 (realistic: homography max `~0.00056 mm`, similarity opening `~0.0471 mm`; stress: homography max `~0.00061 mm`, similarity max `~0.426 mm`, scaling `~9–10×`).
- The generated perspective projection must keep the image centre fixed at all times; raw apparent global camera drift in both realistic and stress cases should drop dramatically relative to the earlier model, while keystone/projective grid divergence increases with tilt and remains visible in the stress preview.
- Tests should explicitly verify centre anchoring, and both realistic/stress previews must still render cleanly without clipping.

## Amendment 7 observed results

Validated against current version 0.2.0 after centre-anchoring `perspective_projection_matrix`:

- The new test helper confirms the image/plane centre remains fixed to `< 1e-7 px` at representative times for both realistic and stress perspective cases.
- All analysis outputs/errors remained unchanged to CSV rounding:
  - Realistic: homography max sliding `0.000474 mm`, opening `0.000564 mm`, total `0.000547 mm`, rotation `0°`, max `0.000564 mm`, zero point errors/warnings/exclusions; similarity max sliding `0.015595 mm`, opening `0.047101 mm`, total `0.033351 mm`, rotation `0.013°`, max `0.047101 mm`, max point `0.033 mm`, no warnings/exclusions.
  - Stress: homography max sliding `0.000527 mm`, opening `0.000545 mm`, total `0.000568 mm`, rotation `0°`, max `0.000568 mm`, zero point errors/warnings/exclusions; similarity errors unchanged (`0.143911 / 0.426000 / 0.339144 mm`, rotation `0.128°`, max `0.426000 mm`, max point `0.335 mm`, no warnings/exclusions), still scaling `9.04–10.17×` over realistic.
- Raw apparent motion no longer contains the large rotation-induced global translation: preview raw apparent total max is `2.82 mm` (realistic) and `2.88 mm` (stress), versus the previous stress swing near `±40 mm`; opening/sliding raw ranges stay near the world truth signals plus small perspective distortion.
- Stress preview renders at native `1920 × 1080` with fixed framing and visible keystone/grid divergence between projected world grid and nominal camera grid; realistic preview also renders cleanly.
- Full test suite passed with 25 tests (including explicit centre-anchor assertions).

## Amendment 7 interpretation

The previous large stress-case raw motion was indeed the `f tan(tilt)` global image translation of unanchored pinhole rotation, not increased world fragment motion. Centre-anchoring isolates the projective/keystone component: framing and raw apparent motion stay comparable between realistic and stress cases while the projective bias still increases ~10×. Because common image-plane translation is absorbed identically by similarity and homography reference fits, all method errors and scaling ratios are preserved to CSV rounding.

## Amendment 7 conclusion and follow-up

This centre-anchored dynamic perspective model is the current implementation for both realistic Study 07 and stress Study 08 cases. Earlier unanchored observations remain above as history.
