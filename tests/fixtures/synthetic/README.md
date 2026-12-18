# Synthetic test specifications

This directory contains **synthetic test specifications**, not generated data and not tracked data.

Each synthetic case is a Python module describing its parameter spec (geometry, motion, scale, gap angle):

- `simple_case.py`: `SIMPLE_CASE` — 1 px = 1 mm, `gap_angle_deg = 0`, stationary camera, 8 `ref_*` + 8 `mov_*` points, 180 frames at 30 fps, opening amplitude 10 mm / period 2 s, sliding amplitude 5 mm / period 3 s, no noise/dropouts.
- `angle_cases.py`: `ANGLE_CASES` — the same case rotated to gap angles `30`, `45`, `60`, `90`, `-30`, `-45`, `-60` degrees.
- `camera_shake_case.py`: `CAMERA_SHAKE_CASES` — two similarity-camera-shake cases (0° and 45° gap) with translation, rotation, and zoom motion that is zero/identity at `t = 0`.
- `static_tilt_case.py`: `STATIC_TILT_MOTION_CASE` — static tilted-camera case (`tilt_deg=20`, `height_mm=1000`) with known world-plane opening/sliding motion.

Truth definition: synthetic ground truth is always world-plane rigid fragment motion in millimetres; camera similarity and perspective projection are observations, not truth.

Generated CSVs, configs, and visual previews are **not committed**. They are generated on demand when pytest runs with `--generate-previews`, using pytest's normal selection mechanisms:

```bash
# all synthetic cases
uv run pytest -m synthetic --generate-previews

# selected cases only
uv run pytest -m synthetic -k "simple or angle_45" --generate-previews
uv run pytest -m synthetic -k camera_shake --generate-previews
```

Preview overlays for non-flat perspective cases show a 100 mm projected world-plane grid (cyan) and a 100 mm nominal camera-plane grid (orange).

Generated locations (ignored by git):

```text
build/tests/synthetic/<case-id>/
├── synthetic_points.csv
├── synthetic_config.json
├── preview.png
└── preview.gif
```

Case IDs: `simple`, `angle_30`, `angle_45`, `angle_60`, `angle_90`, `angle_-30`, `angle_-45`, `angle_-60`, `camera_shake_0`, `camera_shake_45`.

Normal `uv run pytest` runs all tests without generating preview files. The synthetic e2e tests generate their analysis inputs into pytest's `tmp_path`; previews are duplicated into `build/tests/synthetic/<case-id>/` only when `--generate-previews` is passed.
