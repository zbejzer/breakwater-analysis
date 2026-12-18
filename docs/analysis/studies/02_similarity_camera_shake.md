# Study 02: Similarity camera shake

**Status:** Validated
**Program version validated:** 0.1.0

## Question

Do both methods recover world-plane fragment motion when the camera undergoes translation, roll rotation, and uniform zoom between frames?

## Assumptions and conventions

- Camera motion is a similarity transform; therefore a fronto-parallel plane observation is mathematically consistent with the similarity camera model.
- Camera motion parameters: translation x 8 mm amplitude / 1.5 s period, translation y 6 mm amplitude / 2 s period, rotation 0.6° amplitude / 3 s period, zoom 1.5% amplitude / 2 s period; all zero/identity at `t = 0`.
- World-plane fragment truth and point layout are the same as the simple baseline; no noise/dropouts.

## Setup and input

`CAMERA_SHAKE_CASES` in `tests/fixtures/synthetic/camera_shake_case.py`: 0° and 45° gap variants, each evaluated for `homography` and `similarity` by `tests/e2e/test_synthetic_analysis.py`.

## Expectation

Both methods should recover the known world-plane motion within CSV rounding because the camera motion is a similarity transform; homography should also fit the reference points exactly (its extra projective freedom should not introduce meaningful error on a similarity-only camera). Raw apparent previews should show camera distortion relative to truth.

## Observed results

Validated against current version 0.1.0:

| Group | Method | Max motion error | Max point error | Warnings |
|---|---|---:|---:|---:|
| Camera-shake 0° and 45° | `homography` | 0.000779 mm | 0.000000 mm | 0 |
| Camera-shake 0° and 45° | `similarity` | 0.000524 mm | 0.000000 mm | 0 |

- No automatic exclusions and no warnings occurred.
- Preview static/animated outputs show truth panels and uncorrected raw-apparent panels; raw motion visibly differs from truth due to the known camera shake, while recovered analysis curves match truth.

## Interpretation

The camera similarity transform, sign conventions, and image-to-reference correction work correctly in synthetic fronto-parallel conditions. The slightly larger numerical error for homography is at the CSV-rounding level and not a reliability concern.

This study does not establish behavior under perspective-changing camera motion; that remains planned in `ROADMAP.md`.
