# Study 01: Ideal synthetic baseline and gap-angle variants

**Status:** Validated
**Program version validated:** 0.1.0

## Question

Do both analysis methods recover known world-plane motion under an ideal stationary/fronto-parallel setup, and are gap-axis/sign conventions consistent across gap rotations?

## Assumptions and conventions

- Synthetic truth is world-plane rigid motion in millimetres.
- `pixels_per_cm = 10` gives 1 px = 1 mm at the reference scale.
- Camera is stationary and fronto-parallel; there is no perspective tilt, noise, dropout, or tracker slip.
- 8 `ref_*` + 8 `mov_*` points; 180 frames at 30 fps; opening 10 mm amplitude / 2 s period; sliding 5 mm amplitude / 3 s period; zero rotation.

## Setup and input

`SIMPLE_CASE` (gap angle 0°) and `ANGLE_CASES` (`30`, `45`, `60`, `90`, `-30`, `-45`, `-60` degrees) from `tests/fixtures/synthetic/`. Both `homography` and `similarity` are run through the real analysis CLI (`python -m breakwater_analysis.analysis`) by `tests/e2e/test_synthetic_analysis.py`.

## Expectation

Both methods should recover the known sliding, opening, total, and zero rotation within CSV rounding, with zero point residuals, no warnings, and no automatic exclusions. Gap rotation should not change the recovered coordinates because truth is expressed in gap-plane axes.

## Observed results

Validated against current version 0.1.0:

| Group | Method | Max motion error | Max point error | Warnings |
|---|---|---:|---:|---:|
| Simple + 7 angle variants | `homography` | 0.000545 mm | 0.000000 mm | 0 |
| Simple + 7 angle variants | `similarity` | 0.000523 mm | 0.000000 mm | 0 |

- All 8 cases recover frame/time rows, sliding, opening, total distance, and zero rotation within the `2e-3` test tolerance; errors around `5e-4 mm` are the 3-decimal CSV rounding limit.
- No automatic exclusions and no warnings occurred in any case.
- The angle-variant e2e tests pass for both methods.

## Interpretation

The ideal planar geometry, gap-angle rotation, axis signs, mean-centering convention, and report outputs are internally consistent. The test does not validate perspective, noise, or real-world calibration.

## Conclusion and follow-up

Use this as the baseline sanity check before adding observation complexity. Perspective and camera-shake studies are recorded separately.
