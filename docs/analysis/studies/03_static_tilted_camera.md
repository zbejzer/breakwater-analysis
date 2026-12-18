# Study 03: Static tilted camera and world-plane truth

**Status:** Validated
**Program version validated:** 0.1.0

## Question

How does a fixed tilted perspective view affect measured world-plane motion, and does method choice (homography vs similarity) change the bias when the camera is static?

## Assumptions and conventions

- World-plane truth is a planar rigid translation of the moving fragment; observation is a pinhole projection of that plane.
- Static camera: tilt 20° around the horizontal image axis, camera height 1000 mm; pixels_per_cm is the nominal central scale (`1 px = 1 mm` at the image centre).
- Reference and moving fragments lie in the same tilted plane; 8+8 points, 180 frames at 30 fps, opening 10 mm amplitude / 2 s period, sliding 5 mm amplitude / 3 s period.
- Because the camera is static, reference points are identical every frame and both camera-correction methods fit an identity reference transform.

## Setup and input

`STATIC_TILT_MOTION_CASE` in `tests/fixtures/synthetic/static_tilt_case.py`, checked by `test_static_tilted_camera_world_motion_documents_perspective_bias` in `tests/e2e/test_synthetic_analysis.py`.

## Expectation

Both methods should produce identical results because reference correction is identity. Both should differ from world-plane truth because the current analysis fits rigid image-plane motion with one uniform scale and does not rectify the tilted reference view. Cross-gap opening should be biased more than along-gap sliding because depth/scale varies primarily in the tilt direction.

## Observed results

Validated against current version 0.1.0:

| Metric | Homography max / RMS error | Similarity max / RMS error | True motion RMS |
|---|---:|---:|---:|
| Sliding | 0.275 / 0.187 mm | 0.275 / 0.187 mm | 3.536 mm |
| Opening | 1.583 / 1.110 mm | 1.583 / 1.110 mm | 7.071 mm |
| Rotation | 0.005 / 0.004° | 0.005 / 0.004° | 0° |

- Max homography-vs-similarity difference: 0.0 mm.
- Max point-fit error: 0.605 mm (same for both methods).
- No warnings were emitted by the current summary, despite the opening RMS error being about 16% of the true opening RMS and the sliding error about 5%.
- Preview overlays show the projected world-plane grid (100 mm, cyan) and nominal camera-plane grid (100 mm/100 px, orange); the difference visually demonstrates perspective distortion.

## Interpretation

A fixed tilted camera introduces a projective distortion that neither method removes. Homography only maps moving-frame images back to the reference-frame image plane; with a static camera that mapping is identity, so it does not rectify the reference view itself. A single uniform scale cannot represent spatially varying pixel scale, and rigid image-plane motion cannot represent projective image motion of an in-plane translation.

## Conclusion and follow-up

The current analysis measures a biased image-plane observation under significant static tilt; both methods are equally limited by the unmodeled perspective. Recovering world-plane truth under tilted views requires plane rectification/calibration or a different moving-motion model; this is recorded in `ROADMAP.md`. Current outputs do not warn about this bias.
