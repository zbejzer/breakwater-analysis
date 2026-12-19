# Study 08: Perspective tilt stress case (20× realistic tilt)

**Status:** Validated (20× stress amendment is current; original 10× observations retained below as history)
**Program version validated:** 0.2.0 for current 20× amendment; prior observations retained below

## Question

If the realistic perspective camera-shake tilt from Study 07 (`0.2° / 0.1°`) is increased 10× in a separate stress case (`2.0° / 1.0°`) on the same real-scale base scene, does the similarity-method error scale roughly linearly (~10×) while homography still recovers world-plane truth, and does the stronger-tilt preview visibly demonstrate perspective distortion?

## Assumptions and conventions

- Same physical base configuration as Study 07 Amendment 6: landscape `1920 × 1080 px`, `pixels_per_cm = 40` (`4 px/mm`), field `48 × 27 cm`, horizontal base gap `0°`, opening `1.0 mm / 6 s`, sliding `2.5 mm / 5 s`, height `1000 mm`.
- Separate case `PERSPECTIVE_CAMERA_SHAKE_STRESS_CASE` (case ID `perspective_camera_shake_stress`): fronto-parallel reference frame at `t = 0`, dynamic pinhole tilts `tilt_x = 2.0° / 4.0 s` and `tilt_y = 1.0° / 6.0 s`, exactly 10× the realistic Study 07 tilt amplitudes; no similarity or static camera motion.
- The original realistic `PERSPECTIVE_CAMERA_SHAKE_CASE` remains unchanged as the physical-regime test; the stress case exists separately for error scaling data and a clearer preview.

## Setup and input

`PERSPECTIVE_CAMERA_SHAKE_STRESS_CASE` in `tests/fixtures/synthetic/perspective_camera_case.py`, driven through the analysis CLI for both methods by `test_perspective_camera_shake_stronger_tilt_stress_scales_perspective_bias` in `tests/e2e/test_synthetic_analysis.py`; previews generated via `--generate-previews` under case ID `perspective_camera_shake_stress`.

## Expected results and pass criteria

Pre-registered expectation before implementation:

- `homography` still recovers world-plane sliding/opening/total/rotation truth to CSV rounding in the stress case: max motion error ≤ `0.002 mm`, point errors ≤ `0.002 mm`, no warnings, no automatic exclusions.
- Because perspective distortion is approximately linear at these small angles, `similarity` errors in the 10× stress case should be approximately 10× the realistic Study 07 errors: expected opening error around `0.3–0.6 mm` (realistic `0.0471 mm`), sliding around `0.1–0.2 mm`, total around `0.25–0.45 mm`, rotation bias around `0.1°`, with stress/realistic error ratio within `8–12×` for opening/sliding/total/max motion error.
- Stress similarity max motion error must remain ≥ `10×` stress homography max error.
- Stronger-tilt preview should render cleanly without clipping, with visibly larger perspective/tilt/grid divergence than the realistic preview, while the realistic Study 07 result remains unchanged.
- Any warning emitted by the summary should be recorded honestly; it does not change the pre-registered error-scaling expectation unless it reveals a calculation problem.

## Observed results — original 10× stress (historical)

Validated against current version 0.2.0 for the original 10× stress (`2.0° / 1.0°`):

| Case | Method | Max sliding error | Max opening error | Max total error | Max rotation error | Max motion error | Max point error | Warnings / exclusions |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Realistic (`0.2° / 0.1°`, Study 07) | `homography` | 0.000474 mm | 0.000564 mm | 0.000547 mm | 0.000° | 0.000564 mm | 0.000 mm | none / none |
| Realistic (`0.2° / 0.1°`, Study 07) | `similarity` | 0.015595 mm | 0.047101 mm | 0.033351 mm | 0.013° | 0.047101 mm | 0.033 mm | none / none |
| Stress (`2.0° / 1.0°`, 10× tilt) | `homography` | 0.000527 mm | 0.000545 mm | 0.000568 mm | 0.000° | 0.000568 mm | 0.000 mm | none / none |
| Stress (`2.0° / 1.0°`, 10× tilt) | `similarity` | 0.143911 mm | 0.426000 mm | 0.339144 mm | 0.128° | 0.426000 mm | 0.335 mm | none / none |

Measured stress/realistic similarity error ratios for the 10× tilt increase:

| Error measure | Ratio (stress / realistic) |
|---|---:|
| Opening | 9.04× |
| Sliding | 9.23× |
| Total | 10.17× |
| Rotation | 9.85× |
| Max motion | 9.04× |

- Homography stress ratio vs realistic max error is `1.01×` (`0.000568` vs `0.000564 mm`), both at CSV-rounding level and both well under `0.002 mm`; all 16 stress point errors are `0.000 mm`, coverage 100%, no exclusions/warnings.
- Similarity stress max error is `0.426000 / 0.000568 ≈ 750×` homography stress max error, far above the `≥ 10×` criterion.
- Pre-registered ranges all passed: opening `0.3–0.6 mm` (`0.426`), sliding `0.1–0.2 mm` (`0.144`), total `0.25–0.45 mm` (`0.339`), error ratios within `8–12×` (`9.04–10.17×`).
- No warnings or automatic exclusions occurred for either method in either case.
- Stress preview rendered cleanly at `1920 × 1080`: `build/tests/synthetic/perspective_camera_shake_stress/preview.{png,gif}` (ignored); after centre-anchoring, raw apparent total max is `2.88 mm` (vs `2.82 mm` realistic, not the previous `±40 mm` swing), framing stays fixed, and inspection shows visibly stronger keystone/grid divergence with no clipping.
- Full test suite passed with 25 tests.

## Interpretation

The 10× stronger tilt produced roughly linear error amplification in similarity (`9.0–10.2×` across channels, slightly above/below 10 because of nonlinear pinhole geometry at `2°/1°`, spatial leverage, and CSV rounding) while homography remained at CSV-rounding accuracy. This confirms that the simple linear perspective tendency holds over an order-of-magnitude tilt increase and gives practical stress-test error data: at realistic `0.2°/0.1°` the similarity opening error is `0.047 mm`; at `2°/1°` it is `0.426 mm` and clearly visible in the preview.

## Conclusion and follow-up

Keep the realistic Study 07 case as the physical-regime test and the separate `perspective_camera_shake_stress` case as a diagnostic stress/preview test with recorded ~10× error-scaling data. No changes were made to the realistic case; the stress case is selected separately by pytest node/case ID and generated under its own ignored preview directory.


## Model clarification (2026-12-18): centre-anchored tilt observed

Study 07 Amendment 7 centre-anchored dynamic perspective tilt. On rerun, similarity errors and all `9.04–10.17×` scaling ratios were unchanged exactly; homography stress values changed only by CSV-rounding (`0.000568 mm` max, `1.01×` realistic); raw apparent total max dropped to `2.88 mm` stress / `2.82 mm` realistic; centre-fixed test assertions passed; preview showed stronger keystone/grid divergence at fixed framing. Full suite passed with 25 tests.


## Amendment (2026-12-18): stress tilt increased to 20× realistic

The separate stress case is made stronger than the original 10× stress (`2.0° / 1.0°`): it now uses `tilt_x = 4.0° / 4.0 s` and `tilt_y = 2.0° / 6.0 s` (20× the realistic Study 07 tilt `0.2° / 0.1°`) on the same centre-anchored landscape base. The realistic Study 07 case and the historical 10× observations remain unchanged above.

Amendment expectation and pass criteria pre-registered before rerunning:

- `homography` still recovers truth to CSV rounding: max motion error ≤ `0.002 mm`, zero point errors, no warnings/exclusions.
- `similarity` error roughly doubles from the 10× stress data, with slight nonlinear deviation expected from the larger pinhole tilt: expected opening `0.65–1.0 mm`, sliding `0.22–0.35 mm`, total `0.5–0.8 mm`, rotation `0.2–0.3°`; stress/realistic similarity error ratios expected `15–21×` (nominal 20×), and stress max error must remain ≥ `10×` homography.
- Centre anchoring must remain exact; raw apparent total motion should stay small (single-digit mm, expected well below the old uncentered ±40 mm swing), preview should render without clipping and show visibly stronger keystone/grid divergence than the original 10× stress preview.

## Amendment observed results

Validated against current version 0.2.0 with centre-anchored stress tilt `4.0° / 2.0°` (20× realistic):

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

- Homography stress max error is `0.000564 mm` (equal to realistic at CSV rounding); zero point errors, no warnings/exclusions, coverage 100%.
- Similarity stress max error `/` homography stress max error is `0.777975 / 0.000564 ≈ 1379×`, far above `≥ 10×`.
- Pre-registered absolute ranges all passed: opening `0.65–1.0 mm` (`0.778`), sliding `0.22–0.35 mm` (`0.322`), total `0.5–0.8 mm` (`0.734`), rotation `0.2–0.3°` (`0.257`). Ratios for opening/sliding/max are `16.5–20.6×` (within `15–21×`); total ratio `22.01×` is slightly above the pre-registered `15–21×` expectation due nonlinear pinhole/leverage interaction, while its absolute value remains inside the pre-registered `0.5–0.8 mm` range. This deviation is recorded rather than editing the pre-registration.
- Centre anchoring remains exact via test assertions; raw apparent total max is `2.97 mm` (realistic `2.82 mm`), with opening raw range `-1.11..+1.41 mm` and sliding `-2.76..+2.56 mm` — small framing/motion despite 20× tilt.
- Stress preview renders cleanly at native `1920 × 1080` (`build/tests/synthetic/perspective_camera_shake_stress/preview.{png,gif}`, ignored), showing visibly stronger keystone/grid divergence than the realistic and 10× previews without clipping.
- Full test suite passed with 25 tests.

## Amendment interpretation

Doubling the centre-anchored stress tilt from `2°/1°` to `4°/2°` roughly doubles similarity errors again (opening `0.426→0.778 mm`, total error `0.339→0.734 mm`), while homography remains at CSV-rounding accuracy and fixed framing/raw motion remains small. Nonlinearity grows modestly with tilt (channel ratios `16.5–22.0×` for nominal 20×), as expected from finite pinhole geometry and spatial leverage; the stress data now span realistic (1×), original stress (10×), and stronger stress (20×) tilt levels.

## Amendment conclusion and follow-up

The stress case now uses `tilt_x=4.0°`, `tilt_y=2.0°` (20× realistic) and remains a separate diagnostic/preview test; Study 07 realistic case is unchanged. Original 10× measurements remain recorded above as history; further tilt increases can reuse the same centred projection and scaling-test structure if needed.
