# Synthetic test specifications

This directory contains **synthetic test specifications**, not generated data and not tracked data.

Each synthetic case is a Python module describing its parameter spec (geometry, motion, scale, gap angle):

- `simple_case.py`: `SIMPLE_CASE` — simplified real-proportion standard landscape 16:9 config (`1920 × 1080 px`, `pixels_per_cm = 40` = `4 px/mm`, field `48 × 27 cm`, horizontal `gap_angle_deg = 0`), stationary camera, 8 `ref_*` + 8 `mov_*` points on the compact template (physical layout preserved), 180 frames at 30 fps, opening amplitude 1.0 mm / period 6 s, sliding amplitude 2.5 mm / period 5 s (sliding-dominant ratio 2.5, slightly amplified), no noise/dropouts.
- `angle_cases.py`: `ANGLE_CASES` — the same simplified case rotated to gap angles `30`, `45`, `60`, `90`, `-30`, `-45`, `-60` degrees; the compact template stays inside the landscape frame for all rotations.
- `camera_shake_case.py`: `CAMERA_SHAKE_CASES` — base `0°` and `45°` cases with similarity camera motion (translation x 3 mm / 3 s, y 3 mm / 4 s, rotation 0.3° / 5 s, zoom 1% / 6 s) zero/identity at `t = 0`; translation is converted from mm to pixels using `pixels_per_cm`.
- `static_tilt_case.py`: `STATIC_TILT_MOTION_CASE` — static tilted-camera stress case (`tilt_deg=20`, `height_mm=1000`) on the horizontal-gap zoomed base geometry with known world-plane opening/sliding motion.
- `perspective_camera_case.py`: `PERSPECTIVE_CAMERA_SHAKE_CASE` — fronto-parallel reference frame (`t = 0` identity camera projection) with realistic centre-anchored dynamic pinhole tilts (`tilt_x=0.2° / period 4 s`, `tilt_y=0.1° / period 6 s`, `height_mm=1000`), zero at `t = 0` and no similarity/static tilt, with known world-plane opening/sliding motion; also defines separate 20× stronger-tilt stress case `PERSPECTIVE_CAMERA_SHAKE_STRESS_CASE` (`tilt_x=4.0° / 4 s`, `tilt_y=2.0° / 6 s`; initially 10×, then increased) for error-scaling data and a clearer perspective preview.

Truth definition: synthetic ground truth is always world-plane rigid fragment motion in millimetres; camera similarity and static/dynamic perspective projection are observations, not truth. Real-world configuration targets are in `docs/analysis/real_world_assumptions.md`.

Generated CSVs, configs, and visual previews are **not committed**. They are generated on demand when pytest runs with `--generate-previews`, using pytest's normal selection mechanisms:

```bash
# all synthetic cases
uv run pytest -m synthetic --generate-previews

# selected cases only
uv run pytest -m synthetic -k "simple or angle_45" --generate-previews
uv run pytest -m synthetic -k camera_shake --generate-previews
uv run pytest -m synthetic -k perspective_camera_shake --generate-previews
```

Preview overlays for non-flat perspective cases show a 100 mm projected world-plane grid (cyan) and a 100 mm nominal camera-plane grid (orange; spacing in pixels is `100 mm × pixels_per_cm / 10`, i.e. 400 px at 40 px/cm). Previews preserve the case aspect ratio and scale to at most 1920 px on the long side; current cases render natively at landscape `1920 × 1080` (`4 px/mm`, no downscaling).

Generated locations (ignored by git):

```text
build/tests/synthetic/<case-id>/
├── synthetic_points.csv
├── synthetic_config.json
├── preview.png
└── preview.gif
```

Case IDs: `simple`, `angle_30`, `angle_45`, `angle_60`, `angle_90`, `angle_-30`, `angle_-45`, `angle_-60`, `camera_shake_0`, `camera_shake_45`, `static_tilt_motion`, `perspective_camera_shake`, `perspective_camera_shake_stress`.

Normal `uv run pytest` runs all tests without generating preview files. The synthetic e2e tests generate their analysis inputs into pytest's `tmp_path`; previews are duplicated into `build/tests/synthetic/<case-id>/` only when `--generate-previews` is passed.
