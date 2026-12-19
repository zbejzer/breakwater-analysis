# Study 03: Static tilted camera and world-plane truth

**Status:** Validated
**Program version validated:** 0.2.0

## Question

How does a fixed tilted perspective view affect measured world-plane motion, and does method choice (homography vs similarity) change the bias when the camera is static?

## Assumptions and conventions

- World-plane truth is a planar rigid translation of the moving fragment; observation is a pinhole projection of that plane.
- Static camera: tilt 20° around the horizontal image axis, camera height 1000 mm; this is a deliberate stress view, not typical handshake. Nominal scale uses the simplified real-proportion/zoomed test config: `pixels_per_cm = 40` (`0.25 mm/px`) on standard landscape `1920 × 1080 px`, horizontal base gap `0°`.
- Reference and moving fragments lie in the same tilted plane; 8+8 points, 180 frames at 30 fps, opening 1.0 mm amplitude / 6 s period, sliding 2.5 mm amplitude / 5 s period (slightly amplified real-scale motion, sliding-dominant).
- Because the camera is static, reference points are identical every frame and both camera-correction methods fit an identity reference transform.
- The earlier 0.1.0 validation used the old `1000 × 800 px`, `10 px/cm`, horizontal-gap geometry with 10 mm opening / 5 mm sliding and is retained below as historical context.

## Setup and input

`STATIC_TILT_MOTION_CASE` in `tests/fixtures/synthetic/static_tilt_case.py`, checked by `test_static_tilted_camera_world_motion_documents_perspective_bias` in `tests/e2e/test_synthetic_analysis.py`.

## Expectation

Both methods should produce identical results because reference correction is identity. Both should differ from world-plane truth because the current analysis fits rigid image-plane motion with one uniform scale and does not rectify the tilted reference view. With a horizontal gap and horizontal-axis camera tilt, cross-gap opening is biased more than along-gap sliding because depth/scale varies primarily across the gap in the tilt direction.

## Observed results

Validated against current version 0.2.0:

| Metric | Homography max / RMS error | Similarity max / RMS error | True motion RMS |
|---|---:|---:|---:|
| Sliding | 0.0609 / 0.0383 mm | 0.0609 / 0.0383 mm | 1.714 mm |
| Opening | 0.102 / 0.0720 mm | 0.102 / 0.0720 mm | 0.707 mm |
| Rotation | 0.005 / 0.003° | 0.005 / 0.003° | 0° |

- Max homography-vs-similarity difference: 0.0 mm.
- Max point-fit error: 0.026 mm (same for both methods).
- No warnings were emitted by the current summary; the e2e test asserts both methods share the bias and that opening and sliding max errors both exceed `0.05 mm`.
- Preview overlays show the projected world-plane grid (100 mm, cyan) and nominal camera-plane grid at `100 mm = 400 px` at `40 px/cm` (orange); the difference visually demonstrates perspective distortion after the zoomed real-proportion configuration.

Historical 0.1.0 observation (old `1000 × 800 px`, `10 px/cm`, horizontal gap, opening 10 mm / sliding 5 mm): both methods gave identical max/RMS errors of `1.583/1.110 mm` opening, `0.275/0.187 mm` sliding, `0.005/0.004°` rotation, point max `0.605 mm`, with no warnings. It remains recorded here as history; the current 0.2.0 validation is the real-scale geometry above.

## Interpretation

A fixed tilted camera introduces a projective distortion that neither method removes. Homography only maps moving-frame images back to the reference-frame image plane; with a static camera that mapping is identity, so it does not rectify the reference view itself. A single uniform scale cannot represent spatially varying pixel scale, and rigid image-plane motion cannot represent projective image motion of an in-plane translation.

## Conclusion and follow-up

The current analysis measures a biased image-plane observation under significant static tilt; both methods are equally limited by the unmodeled perspective. Recovering world-plane truth under tilted views requires plane rectification/calibration or a different moving-motion model; this is recorded in `ROADMAP.md`. Current outputs do not warn about this bias.
