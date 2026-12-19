# Study 02: Similarity camera shake

**Status:** Validated
**Program version validated:** 0.2.0

## Question

Do both methods recover world-plane fragment motion when the camera undergoes translation, roll rotation, and uniform zoom between frames?

## Assumptions and conventions

- Camera motion is a similarity transform; therefore a fronto-parallel plane observation is mathematically consistent with the similarity camera model.
- Camera motion follows `../real_world_assumptions.md` and is zero/identity at `t = 0`: translation x 3.0 mm amplitude / 3.0 s period, translation y 3.0 mm amplitude / 4.0 s period, rotation 0.3° amplitude / 5.0 s period, zoom 1.0% amplitude / 6.0 s period (translation converted from mm to pixels with `pixels_per_cm`);
- World-plane fragment truth and point layout are the simplified real-scale/zoomed simple baseline (landscape `1920 × 1080 px`, `40 px/cm`, horizontal gap, sliding-dominant); no noise/dropouts.

## Setup and input

`CAMERA_SHAKE_CASES` in `tests/fixtures/synthetic/camera_shake_case.py`: base `0°` and `45°` gap variants, each evaluated for `homography` and `similarity` by `tests/e2e/test_synthetic_analysis.py`.

## Expectation

Both methods should recover the known world-plane motion within CSV rounding because the camera motion is a similarity transform; homography should also fit the reference points exactly (its extra projective freedom should not introduce meaningful error on a similarity-only camera). Raw apparent previews should show camera distortion relative to truth.

## Observed results

Validated against current version 0.2.0:

| Group | Method | Max motion error | Max point error | Warnings |
|---|---|---:|---:|---:|
| Camera-shake base and 45° | `homography` | 0.000564 mm | 0.000000 mm | 0 |
| Camera-shake base and 45° | `similarity` | 0.000503 mm | 0.000000 mm | 0 |

- No automatic exclusions and no warnings occurred.
- Preview static/animated outputs show truth panels and uncorrected raw-apparent panels; raw motion visibly differs from truth due to the known camera shake, while recovered analysis curves match truth.

## Interpretation

The camera similarity transform, sign conventions, and image-to-reference correction work correctly in synthetic fronto-parallel conditions. The slightly larger numerical error for homography is at the CSV-rounding level and not a reliability concern.

This study does not establish behavior under perspective-changing camera motion; that remains planned in `ROADMAP.md`.

## History and rationale

- Version `0.2.0` replaced the earlier `1000 × 800 px`, `10 px/cm` scene and larger/faster shake (`8/6 mm`, `0.6°`, `1.5%` at `1.5–3 s`) with the current rounded real-scale motion and revalidated the case. The old shake was retired as less representative of measured clip-1 hand motion.
