# Testing conventions

The suite uses pytest with native markers and selection; there is no custom preview CLI or test-selector switch other than the opt-in `--generate-previews` pytest option. Empirical results and the program version they were validated against are recorded in `docs/analysis/studies/`; measured real-world geometry/motion targets are in `docs/analysis/real_world_assumptions.md`.

## Truth definition

Synthetic ground truth is always defined as the **real world-plane rigid movement of the two fragments, in millimetres**, independent of how the camera projects it into the image. Camera similarity motion, static/dynamic perspective projection, and gap rotation are observation transforms; they must not redefine the expected movement truth. A static tilted camera therefore exposes perspective bias in the image-plane analysis rather than changing world truth.

## Quick commands

```bash
uv run pytest
uv run pytest -m synthetic
uv run pytest -m tracked
uv run pytest -m clip01
uv run pytest -m synthetic --generate-previews
uv run pytest -m synthetic -k "simple or angle_45" --generate-previews
uv run pytest -m synthetic -k camera_shake --generate-previews
uv run pytest -m synthetic -k perspective_camera_shake --generate-previews
uv run pytest -m synthetic --collect-only -q
```

Normal test runs generate synthetic inputs only in pytest's `tmp_path` and do not write previews. `--generate-previews` is opt-in and writes selected synthetic previews/CSVs to the ignored directory `build/tests/synthetic/<case-id>/`.

## Layout

```text
tests/
├── conftest.py                      # --generate-previews option + fixture
├── e2e/
│   ├── test_tracked_analysis.py     # tracked clip01 regression tests
│   └── test_synthetic_analysis.py   # parametrized synthetic known-truth tests
├── fixtures/
│   ├── tracked/clip01/              # committed real tracked fixture + expected snapshots
│   └── synthetic/                   # Python synthetic case specifications only
└── synthetic/
    ├── generator.py                 # pure synthetic case generation + expected truth
    └── visuals/
        ├── scene.py                 # shared slab/gap/camera/point frame rendering
        ├── static.py                # preview.png (matplotlib)
        └── animation.py             # preview.gif (Pillow)
```

## Markers

| Marker | Meaning |
|---|---|
| `synthetic` | Generated known-truth synthetic analysis cases |
| `tracked` | Tests using committed tracked-data fixtures |
| `clip01` | Tests using the tracked clip 1 fixture specifically |

Markers are registered in `pyproject.toml` and applied with `pytestmark` in the e2e modules.

## Synthetic e2e tests

- `tests/fixtures/synthetic/simple_case.py` defines `SIMPLE_CASE` via `SyntheticCaseSpec`: standard landscape `1920 × 1080 px`, `pixels_per_cm = 40` (`4 px/mm`, `0.25 mm/px`), base gap `gap_angle_deg = 0°` (horizontal), stationary camera, 180 frames at 30 fps, 8 `ref_*` + 8 `mov_*` points on the compact real-scale template, opening amplitude 1.0 mm / period 6 s, sliding amplitude 2.5 mm / period 5 s (sliding-dominant ratio 2.5, ~2× real clip-1 peak-to-peak), no noise/dropouts.
- `tests/fixtures/synthetic/angle_cases.py` defines `ANGLE_CASES` as `dataclasses.replace(SIMPLE_CASE, gap_angle_deg=...)` for angles `30`, `45`, `60`, `90`, `-30`, `-45`, `-60`; the template radius fits the landscape frame for all rotations.
- `tests/fixtures/synthetic/camera_shake_case.py` defines `CAMERA_SHAKE_CASES` for base `0°` and 45° gaps with `CameraMotionSpec` similarity camera motion (translation x 3 mm / 3 s, translation y 3 mm / 4 s, rotation 0.3° / 5 s, zoom 1% / 6 s), identity at `t = 0`.
- `tests/fixtures/synthetic/static_tilt_case.py` defines `STATIC_TILT_MOTION_CASE` with `WorldCameraSpec(tilt_deg=20, height_mm=1000)` static pinhole perspective projection on the horizontal-gap zoomed geometry and known world-plane opening/sliding motion.
- `tests/fixtures/synthetic/perspective_camera_case.py` defines `PERSPECTIVE_CAMERA_SHAKE_CASE` with `PerspectiveCameraSpec(tilt_x_deg=0.2, tilt_x_period_s=4.0, tilt_y_deg=0.1, tilt_y_period_s=6.0, height_mm=1000.0)`: fronto-parallel camera projection at `t = 0` and centre-anchored realistic dynamic pinhole tilts around image x/y axes; also defines `PERSPECTIVE_CAMERA_SHAKE_STRESS_CASE` with 20× tilts (`tilt_x=4.0°`, `tilt_y=2.0°`; originally 10×) for error-scaling and a visibly stronger stress preview.
- `tests/synthetic/generator.py` applies gap rotation, static/dynamic perspective projection, and camera similarity motion to local base points; camera translation and fragment motion are converted from mm to pixels using `pixels_per_cm`; static/perspective projection math scales with `pixels_per_cm`. `write_case` writes CSV/config and expected sliding/opening/total/rotation truth is returned in mm (mean-subtracted like the analysis).
- `tests/e2e/test_synthetic_analysis.py` collects `ALL_CASES = (SIMPLE_CASE, *ANGLE_CASES, *CAMERA_SHAKE_CASES)` and parametrizes each case against both `homography` and `similarity`.
- Case IDs: `simple`, `angle_30`, `angle_45`, `angle_60`, `angle_90`, `angle_-30`, `angle_-45`, `angle_-60`, `camera_shake_0`, `camera_shake_45`. Dedicated tests use preview IDs `static_tilt_motion`, `perspective_camera_shake`, and `perspective_camera_shake_stress`.
- Each parametrized test runs the real CLI as a subprocess (`python -m breakwater_analysis.analysis`), checks exit code 0, result directory existence, every movement row against expected truth with `abs=2e-3` tolerance for mm/degree values and `1e-4` for time, summary has no warnings and no automatic exclusions, and every point-report row has zero error and 100% coverage. Synthetic tests do not snapshot plot files.
- `test_static_tilted_camera_world_motion_documents_perspective_bias` checks that for the static tilted camera (a) both methods produce identical outputs because reference correction is identity, and (b) both differ from world-plane truth due to perspective bias: current horizontal-gap zoomed case gives max errors of about `0.102 mm` opening, `0.061 mm` sliding, and `0.005°` rotation (point max `0.026 mm`). This is a documented limitation of the current image-plane analysis, not a camera-shake difference.
- `test_perspective_camera_shake_recovers_world_truth_and_exposes_similarity_bias` checks the pre-registered Study 07 native-1080p horizontal-gap case: frame-1 fronto-parallel camera projection, homography recovering world truth within `0.002 mm` with no warnings/exclusions/point errors, and similarity showing a modest perspective bias (opening error `0.047 mm` > `0.01 mm`, max error `0.047 mm` ~84× homography) plus homography/similarity output divergence; helper also checks the plane/image centre stays fixed by the centre-anchored tilt model.
- `test_perspective_camera_shake_stronger_tilt_stress_scales_perspective_bias` checks the separate 20× tilt stress case (`4.0°/2.0°`): homography remains accurate to `0.000564 mm`, similarity max error is `0.778 mm` (~1379× homography), absolute similarity errors are opening `0.778 mm` / sliding `0.322 mm` / total `0.734 mm` / rotation `0.257°`, and channel ratios versus realistic are `16.5–22.0×` (nominal 20×); generates its own preview under `perspective_camera_shake_stress`.

## Tracked clip01 tests

- `tests/fixtures/tracked/clip01/` contains `clip01_points.csv` (real tracked data trimmed by 2 s from both ends of the original 778-frame clip), `clip01_config.json`, `README.md`, `expected_homography.json`, and `expected_similarity.json`.
- The fixture README marks it explicitly as real tracked data, not synthetic.
- `tests/e2e/test_tracked_analysis.py` runs the CLI for both methods, verifies output files/PNG signatures, summary metadata/warnings, every movement row, and every point-report row against the expected snapshots (`abs=1e-4` time, `abs=2e-3` motion/point values).
- Expected snapshots are regression baselines generated by the current implementation for this fixture; they are not independent physical ground truth. Regenerate them only for intentional behavior changes and review the diff.

## Preview generation

- `tests/conftest.py` registers `--generate-previews` and exposes the `generate_previews` boolean fixture.
- `test_synthetic_analysis.py` calls `_maybe_generate_previews` after a successful assertion when the flag is true. A module-level set (`PYPREVIEWS_GENERATED`) prevents duplicate rendering when both methods for the same case run in one pytest session.
- Output per selected case: `build/tests/synthetic/<case-id>/synthetic_points.csv`, `synthetic_config.json`, `preview.png`, and `preview.gif`.
- `tests/synthetic/visuals/scene.py` is the single source of visual geometry/camera/projection rendering; `static.py` draws the matplotlib preview PNG; `animation.py` renders GIF frames. For the static tilted and dynamic perspective camera cases, raw-apparent graphs show the perspective-distorted observation vs world-plane truth. For dynamic camera cases (similarity shake and perspective tilt), the preview PNG adds a time-coloured camera translation/tilt path marked at `t = 0` and the preview scene time, plus a camera-parameter time-series panel.
- Preview overlays for non-flat perspective cases include a projected world-plane grid at 100 mm spacing (cyan, 4 px wide) layered under a camera-plane nominal grid at 100 mm spacing (orange, 2 px wide; pixel spacing is `100 mm × pixels_per_cm / 10`, 400 px at 40 px/cm), with grid spacing noted in the preview text/header. Previews preserve case aspect ratio and current cases render natively at landscape `1920 × 1080`.
- Preview rendering is for human verification only: tests never compare image pixels, and passing `--generate-previews` simply exercises the renderers and writes the artifacts. PNG file validity (signature/non-empty size) is asserted only by the tracked clip01 regression test.
- Do not commit generated files from `build/` or `real_data/`.

## Adding a synthetic case

1. Define or extend a `SyntheticCaseSpec` in `tests/fixtures/synthetic/`.
2. Import it in `tests/e2e/test_synthetic_analysis.py`, include it in `ALL_CASES` when both methods must recover the same truth or give it a dedicated test when documenting method-specific bias, and give it a stable case ID through `_case_id` if it is a new family.
3. Run the selected test normally and with previews:
   ```bash
   uv run pytest -m synthetic -k "<case-id>"
   uv run pytest -m synthetic -k "<case-id>" --generate-previews
   ```
4. Keep generated CSV/PNG/GIF out of git; only specs and test code belong in the repository.

## Adding a tracked fixture

- Commit the real tracked CSV, its per-clip config, a README documenting provenance/trimming, and method-specific expected JSON snapshots.
- Add it to an e2e test module with `tracked` and fixture-specific markers; use readable test IDs.
- Prefer tolerances over exact float/string snapshots for non-critical formatting; never use tracked data as a substitute for synthetic known-truth correctness tests.

## Coverage notes

- Extraction (`extract-tracks` / `blender_exporter.py`) is not covered by automated tests.
- Automated coverage is end-to-end analysis CLI tests; there are no separate unit tests for pure analysis math.
