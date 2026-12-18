# Synthetic test specifications

This directory contains **synthetic test specifications**, not generated data and not tracked data.

Each synthetic case is a Python module describing its parameter spec (geometry, motion, scale, gap angle):

- `simple_case.py`: `SIMPLE_CASE` — 1 px = 1 mm, `gap_angle_deg = 0`, stationary camera, 8 `ref_*` + 8 `mov_*` points, 180 frames at 30 fps, opening amplitude 10 mm / period 2 s, sliding amplitude 5 mm / period 3 s, no noise/dropouts.
- `angle_cases.py`: `ANGLE_CASES` — the same case rotated to gap angles `30`, `45`, `60`, `90`, `-30`, `-45`, `-60` degrees.
- `camera_shake_case.py`: `CAMERA_SHAKE_CASES` — two similarity-camera-shake cases (0° and 45° gap) with translation, rotation, and zoom motion that is zero/identity at `t = 0`.

Every generated case includes `preview.png` and `preview.gif`.

Generated CSVs, configs, and visual previews are **not committed**. Generate them on demand under the ignored `build/tests/synthetic/` directory:

```bash
# simple case (angle_0) + preview.png + preview.gif
uv run python tests/synthetic/preview.py

# all angle variants (each with CSV, config, preview.png, and preview.gif)
uv run python tests/synthetic/preview.py --variants

# similarity camera-shake cases
uv run python tests/synthetic/preview.py --camera-shake
```

Generated locations:

```text
build/tests/synthetic/angles/angle_0/
build/tests/synthetic/angles/angle_30/ ... angle_90/
build/tests/synthetic/angles/angle_-30/ ... angle_-60/
build/tests/synthetic/camera_shake/<case-name>/
```

The 0 degree simple case lives at `angle_0/` alongside the other angle variants.

The automated synthetic tests in `tests/e2e/test_synthetic_analysis.py` generate their own inputs into pytest's `tmp_path` from these specs.
