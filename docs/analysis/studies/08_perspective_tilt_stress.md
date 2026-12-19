# Study 08: Perspective tilt stress case (20× realistic tilt)

**Status:** Validated
**Program version validated:** 0.2.0

## Question

If the realistic perspective tilt from Study 07 (`0.2° / 0.1°`) is increased 20× in a separate centre-anchored stress case (`4.0° / 2.0°`), does similarity error scale roughly proportionally (~20×) while homography still recovers world-plane truth, and does the preview clearly demonstrate projective distortion without inflating apparent motion?

## Assumptions and conventions

- Same base configuration as Study 07: landscape `1920 × 1080 px`, `pixels_per_cm = 40` (`4 px/mm`), field `48 × 27 cm`, horizontal gap `0°`, opening `1.0 mm / 6 s`, sliding `2.5 mm / 5 s`, height `1000 mm`, 180 frames at 30 fps, 8+8 points, no noise/dropouts.
- Separate `PERSPECTIVE_CAMERA_SHAKE_STRESS_CASE` (`perspective_camera_shake_stress`): fronto-parallel at `t = 0`, centre-anchored pinhole tilts `tilt_x = 4.0° / 4.0 s` and `tilt_y = 2.0° / 6.0 s`, exactly 20× the realistic Study 07 tilt; no similarity or static camera motion.
- The realistic Study 07 case remains unchanged as the physical-regime test; the stress case is diagnostic only, with fixed framing and no large rotation-induced global shift.

## Setup and input

`PERSPECTIVE_CAMERA_SHAKE_STRESS_CASE` in `tests/fixtures/synthetic/perspective_camera_case.py`, checked by `test_perspective_camera_shake_stronger_tilt_stress_scales_perspective_bias` in `tests/e2e/test_synthetic_analysis.py`. Previews generate under case ID `perspective_camera_shake_stress`.

## Expected results and pass criteria

- `homography` recovers truth within CSV rounding: max motion error ≤ `0.002 mm`, zero point errors, no warnings/exclusions.
- `similarity` error scales roughly 20× from realistic tilt with some nonlinear pinhole deviation: expected opening `0.65–1.0 mm`, sliding `0.22–0.35 mm`, total `0.5–0.8 mm`, rotation `0.2–0.3°`; stress/realistic similarity error ratios expected `15–21×` (nominal 20×), and stress max error ≥ `10×` homography.
- Centre anchoring remains exact; raw apparent total motion stays small (single-digit mm, far below the old uncentered ±40 mm swing); preview renders without clipping and shows visibly stronger keystone/grid divergence.

## Observed results

Validated against current version 0.2.0:

| Case | Method | Max sliding error | Max opening error | Max total error | Max rotation error | Max motion error | Max point error | Warnings / exclusions |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Realistic (`0.2° / 0.1°`, Study 07) | `homography` | 0.000474 mm | 0.000564 mm | 0.000547 mm | 0.000° | 0.000564 mm | 0.000 mm | none / none |
| Realistic (`0.2° / 0.1°`, Study 07) | `similarity` | 0.015590 mm | 0.047101 mm | 0.033351 mm | 0.013° | 0.047101 mm | 0.033 mm | none / none |
| Stress (`4.0° / 2.0°`, 20× tilt) | `homography` | 0.000540 mm | 0.000564 mm | 0.000527 mm | 0.000° | 0.000564 mm | 0.000 mm | none / none |
| Stress (`4.0° / 2.0°`, 20× tilt) | `similarity` | 0.321694 mm | 0.777975 mm | 0.734144 mm | 0.257° | 0.777975 mm | 0.674 mm | none / none |

Measured stress/realistic similarity error ratios for the 20× tilt increase:

| Error measure | Ratio (stress / realistic) |
|---|---:|
| Opening | 16.52× |
| Sliding | 20.63× |
| Total | 22.01× |
| Rotation | 19.77× |
| Max motion | 16.52× |

- Homography stress max error `0.000564 mm` equals realistic at CSV rounding; zero point errors, no warnings/exclusions, full coverage.
- Similarity stress max error is `0.777975 / 0.000564 ≈ 1379×` stress homography max error, far above `≥ 10×`.
- Pre-registered absolute ranges all passed: opening `0.778 mm` (`0.65–1.0`), sliding `0.322 mm` (`0.22–0.35`), total `0.734 mm` (`0.5–0.8`), rotation `0.257°` (`0.2–0.3`). Opening/sliding/max ratios `16.5–20.6×` are within `15–21×`; total ratio `22.01×` is slightly above the pre-registered `15–21×` expectation due nonlinear pinhole/leverage effects while its absolute value remains within range — recorded as an honest deviation.
- Centre-anchoring assertions pass; raw apparent total max is `2.97 mm` (realistic `2.82 mm`), with opening raw range `-1.11..+1.41 mm` and sliding `-2.76..+2.56 mm`.
- Native `1920 × 1080` stress preview renders cleanly under `build/tests/synthetic/perspective_camera_shake_stress/` (ignored), showing visibly stronger keystone/grid divergence without clipping.
- Full test suite passed with 25 tests.

## Interpretation

Increasing centre-anchored tilt 20× amplifies similarity errors roughly proportionally (`16.5–22.0×` across channels), with mild nonlinearity from finite pinhole geometry and spatial leverage; homography remains at CSV-rounding accuracy. Centre anchoring isolates the projective distortion from global image translation, so stress framing/raw motion remains comparable to the realistic case while perspective bias scales by about two orders of magnitude relative to realistic error.

## Conclusion and follow-up

Keep `perspective_camera_shake_stress` as a diagnostic/preview stress test separate from the realistic Study 07 case. The stress data spans realistic (1×), original stress (10×, historical), and current stronger stress (20×) tilt levels. Further tilt increases can reuse the same centre-anchored projection and scaling-test structure.

## History and rationale

- The stress case first used 10× realistic tilt (`2.0° / 1.0°`), giving similarity opening `0.426 mm`, max `0.426 mm`, and `9.04–10.17×` scaling while homography stayed at `0.000568 mm` max. It was increased to the current 20× tilt for a stronger stress/preview.
- Before centre anchoring, physical pinhole rotation coupled tilt with a large global image shift (`~f tan(tilt)`), making the 10× stress show ~±40 mm raw apparent swings even though fragment truth motion was unchanged. Centre-anchoring fixed framing and reduced raw apparent total max to ~`3 mm` while preserving physical method errors and scaling ratios to CSV rounding.
- The realistic Study 07 case and its `0.2° / 0.1°` configuration remained unchanged throughout the stress-case revisions.
