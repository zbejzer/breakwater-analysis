# Study 07: Perspective camera shake with fronto-parallel reference frame

**Status:** Validated
**Program version validated:** 0.2.0

## Question

When the reference frame is fronto-parallel (`H₀ = I`) and later frames undergo projective camera tilt/shake, does `homography` recover world-plane fragment motion while `similarity` shows a measurable bias from the unmodeled inter-frame perspective change?

## Assumptions and conventions

- Synthetic truth is world-plane rigid fragment motion in millimetres; camera projection is an observation transform only.
- Base configuration follows `../real_world_assumptions.md`: landscape `1920 × 1080 px`, `pixels_per_cm = 40` (`4 px/mm`), field `48 × 27 cm`, horizontal gap `0°`, opening `1.0 mm / 6 s`, sliding `2.5 mm / 5 s`, 8 `ref_*` + 8 `mov_*` points, 180 frames at 30 fps, no noise/dropouts.
- Reference frame `t = 0` is fronto-parallel (camera projection identity on the gap-rotated base layout).
- Dynamic pinhole tilt is centre-anchored so the plane/image centre stays fixed: `tilt_x = 0.2° / 4.0 s`, `tilt_y = 0.1° / 6.0 s`, `height_mm = 1000`; no similarity/static camera motion. Centre anchoring isolates projective/keystone distortion from rotation-induced global image translation.
- This tilt is close to the projective residual measured on real clip 1; because the reference view is fronto-parallel, static-view perspective bias from Study 03 is absent.

## Setup and input

`PERSPECTIVE_CAMERA_SHAKE_CASE` in `tests/fixtures/synthetic/perspective_camera_case.py`, evaluated through the analysis CLI for both `homography` and `similarity` by `test_perspective_camera_shake_recovers_world_truth_and_exposes_similarity_bias` in `tests/e2e/test_synthetic_analysis.py`. Preview helpers also verify the centre stays fixed; previews are generated through `--generate-previews` under case ID `perspective_camera_shake`.

## Expected results and pass criteria

- `homography` recovers known sliding/opening/total/rotation truth within CSV rounding: max motion error ≤ `0.002 mm`, point errors ≤ `0.002 mm`, no warnings, no automatic exclusions.
- `similarity` shows a measurable perspective bias: opening error > `0.01 mm`, rotation bias above rounding, and max similarity error ≥ `10×` homography error.
- Both methods read the same raw observation but correct it differently; centre-anchored tilt keeps raw apparent motion comparable to the fragment truth scale rather than adding large global shift.
- Summary warning behavior is recorded honestly; lack of an explicit perspective warning is a documented analyzer limitation, not a test failure.

## Observed results

Validated against current version 0.2.0:

| Method | Max sliding error | Max opening error | Max total error | Max rotation error | Max motion error | Max point error | Warnings / exclusions |
|---|---:|---:|---:|---:|---:|---:|---|
| `homography` | 0.000474 mm | 0.000564 mm | 0.000547 mm | 0.000° | 0.000564 mm | 0.000 mm | none / none |
| `similarity` | 0.015590 mm | 0.047101 mm | 0.033351 mm | 0.013° | 0.047101 mm | 0.033 mm | none / none |

- Frame-1 reference projection is fronto-parallel/identity; centre-anchoring assertions hold to `< 1e-7 px` at representative times.
- Both methods use 180/180 frames over 6.0 s; homography has zero point errors and 100% coverage; no automatic exclusions or warnings in either method.
- Similarity max error is `0.047101 / 0.000564 ≈ 84×` homography max error (`≥ 10×` criterion); opening error `0.047101 mm > 0.01 mm`.
- Centre-anchored raw apparent total max is `2.82 mm` (truth-scale motion plus small projective deformation).
- Native `1920 × 1080` preview renders cleanly under `build/tests/synthetic/perspective_camera_shake/` (ignored); inspection shows fixed framing and subtle projective/grid divergence appropriate to realistic tilt.
- Full test suite passed with 25 tests.

## Interpretation

Homography removes center-anchored projective tilt to CSV rounding while similarity cannot model the keystone/projective change and shows a modest realistic opening/sliding/rotation bias. Centre anchoring separates this effect from the large rigid image shift produced by unanchored pinhole rotation; physical method errors are preserved because common translation is absorbed by both fits. The analyzer still lacks an explicit homography/similarity perspective-disagreement diagnostic.

## Conclusion and follow-up

Keep this realistic case as the physical-regime perspective test, separate from the stronger-tilt stress case in Study 08. Follow-ups in `ROADMAP.md`: explicit perspective-disagreement warning/diagnostic, rotated-gap/noise variants, and tilted-reference-view tests after plane rectification.

## History and rationale

- The initial pre-registered case used strong `5° / 3°` tilts on the old `1000 × 800 px`, `10 px/cm` geometry; that produced a `6.73 mm` similarity opening error and raw apparent swings around ±100 mm, clearly too large/fast for realistic hand shake.
- After measuring real clip-1 reference tracks, the base scene was recalibrated to real proportions with rounded sliding-dominant motion and simplified to horizontal gap. Resolution/zoom experiments settled on native `1920 × 1080` at `4 px/mm` (`48 × 27 cm` field), which keeps the template readable without an inflated canvas.
- Realistic tilt was set to `0.2° / 0.1°` and the projection changed to centre-anchored after preview review showed that unanchored physical rotation coupled tilt with a large global image shift (`~f tan(tilt)`). This reduced stress raw apparent motion from roughly ±40 mm to ~`3 mm` without changing similarity/homography errors beyond CSV rounding.
- Companion Study 08 records a separate 20× stronger-tilt stress case for error-scaling data and a visibly stronger perspective preview.
