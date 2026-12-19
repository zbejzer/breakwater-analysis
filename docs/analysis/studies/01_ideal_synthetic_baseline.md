# Study 01: Ideal synthetic baseline and gap-angle variants

**Status:** Validated
**Program version validated:** 0.2.0

## Question

Do both analysis methods recover known world-plane motion under an ideal stationary/fronto-parallel setup, and are gap-axis/sign conventions consistent across gap rotations?

## Assumptions and conventions

- Synthetic truth is world-plane rigid motion in millimetres; test configuration follows `../real_world_assumptions.md`.
- Image is standard landscape 16:9 `1920 × 1080 px`, `pixels_per_cm = 40` (`4 px/mm`, `0.25 mm/px`), field `48.0 × 27.0 cm` preserving real proportions; previews render natively at `1920 × 1080`; base gap angle `0°` (horizontal; angle cases cover rotated gaps).
- Camera is stationary and fronto-parallel; there is no perspective tilt, noise, dropout, or tracker slip.
- 8 `ref_*` + 8 `mov_*` points on the compact real-scale landscape template; 180 frames at 30 fps; opening 1.0 mm amplitude / 6 s period; sliding 2.5 mm amplitude / 5 s period (sliding-dominant, ratio 2.5, slightly amplified over real clip 1); zero rotation.

## Setup and input

`SIMPLE_CASE` (base gap angle `0°`) and `ANGLE_CASES` (`30`, `45`, `60`, `90`, `-30`, `-45`, `-60` degrees) from `tests/fixtures/synthetic/`. Both `homography` and `similarity` are run through the real analysis CLI (`python -m breakwater_analysis.analysis`) by `tests/e2e/test_synthetic_analysis.py`.

## Expectation

Both methods should recover the known sliding, opening, total, and zero rotation within CSV rounding, with zero point residuals, no warnings, and no automatic exclusions. Gap rotation should not change the recovered coordinates because truth is expressed in gap-plane axes.

## Observed results

Validated against current version 0.2.0:

| Group | Method | Max motion error | Max point error | Warnings |
|---|---|---:|---:|---:|
| Simple + 7 angle variants | `homography` | 0.000503 mm | 0.000000 mm | 0 |
| Simple + 7 angle variants | `similarity` | 0.000503 mm | 0.000000 mm | 0 |

- All 8 cases recover frame/time rows, sliding, opening, total distance, and zero rotation within the `2e-3` test tolerance; errors around `5e-4 mm` are the 3-decimal CSV rounding limit.
- No automatic exclusions and no warnings occurred in any case.
- The angle-variant e2e tests pass for both methods.

## Interpretation

The ideal planar geometry, gap-angle rotation, axis signs, mean-centering convention, and report outputs are internally consistent. The test does not validate perspective, noise, or real-world calibration.

## Conclusion and follow-up

Use this as the baseline sanity check before adding observation complexity. Perspective and camera-shake studies are recorded separately.

## History and rationale

- Version `0.2.0` replaced the earlier `1000 × 800 px`, `10 px/cm`, opening-dominant geometry (opening `10 mm / 2 s`, sliding `5 mm / 3 s`) with the current real-proportion landscape scene and rounded sliding-dominant motion, then revalidated this baseline. The older independent synthetic conventions were intentionally retired because they did not match measured clip-1 geometry or the finding that sliding dominates opening.
