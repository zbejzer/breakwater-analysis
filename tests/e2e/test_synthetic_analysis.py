"""End-to-end correctness tests on synthetic planar data with known truth."""
import csv
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.fixtures.synthetic.angle_cases import ANGLE_CASES
from tests.fixtures.synthetic.camera_shake_case import CAMERA_SHAKE_CASES
from tests.fixtures.synthetic.perspective_camera_case import (
    PERSPECTIVE_CAMERA_SHAKE_CASE,
    PERSPECTIVE_CAMERA_SHAKE_STRESS_CASE,
)
from tests.fixtures.synthetic.simple_case import SIMPLE_CASE
from tests.fixtures.synthetic.static_tilt_case import STATIC_TILT_MOTION_CASE
from tests.synthetic.generator import (
    PerspectiveCameraSpec,
    gap_rotation_matrix,
    generate_case,
    perspective_projection_matrix,
    write_case,
)

pytestmark = pytest.mark.synthetic

ROOT = Path(__file__).resolve().parents[2]
PREVIEW_ROOT = ROOT / "build" / "tests" / "synthetic"
PYPREVIEWS_GENERATED = set()


def _case_id(spec):
    if spec.name == SIMPLE_CASE.name:
        return "simple"
    if spec.name.startswith("synthetic_simple_"):
        return spec.name[len("synthetic_simple_"):]
    if spec.name == "synthetic_similarity_camera_shake":
        return "camera_shake_0"
    if spec.name == "synthetic_similarity_camera_shake_45":
        return "camera_shake_45"
    if spec.name.startswith("synthetic_static_tilt_"):
        return spec.name[len("synthetic_"):]
    if spec.name == "synthetic_perspective_camera_shake":
        return "perspective_camera_shake"
    if spec.name == "synthetic_perspective_camera_shake_stress":
        return "perspective_camera_shake_stress"
    return spec.name


ALL_CASES = (SIMPLE_CASE, *ANGLE_CASES, *CAMERA_SHAKE_CASES)
CASE_PARAMS = [
    pytest.param(spec, _case_id(spec), id=_case_id(spec)) for spec in ALL_CASES
]


def _read_csv(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _run_analysis(csv_path, cwd, method):
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "breakwater_analysis.analysis",
            str(csv_path),
            "--method",
            method,
        ],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def _maybe_generate_previews(case, case_id, csv_path, config_path, enabled):
    if not enabled or case_id in PYPREVIEWS_GENERATED:
        return
    from tests.synthetic.visuals.animation import render_animation
    from tests.synthetic.visuals.static import render_preview

    outdir = PREVIEW_ROOT / case_id
    outdir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(csv_path, outdir / "synthetic_points.csv")
    shutil.copy2(config_path, outdir / "synthetic_config.json")
    render_preview(case, outdir / "preview.png")
    render_animation(case, outdir / "preview.gif")
    PYPREVIEWS_GENERATED.add(case_id)


@pytest.mark.parametrize("method", ["homography", "similarity"])
@pytest.mark.parametrize("spec,case_id", CASE_PARAMS)
def test_synthetic_case_recovers_known_motion(
    tmp_path, spec, case_id, method, generate_previews
):
    case = generate_case(spec)
    case_dir = tmp_path / spec.name
    case_dir.mkdir()
    csv_path = case_dir / "synthetic_points.csv"
    config_path = case_dir / "synthetic_config.json"
    write_case(case, csv_path, config_path)

    completed = _run_analysis(csv_path, tmp_path, method)
    assert completed.returncode == 0, (
        f"analysis CLI failed for synthetic {case_id} ({method}):\n"
        f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
    )

    suffix = "" if method == "homography" else "_similarity"
    result_dir = case_dir / f"results_synthetic_points{suffix}"
    assert result_dir.is_dir()

    actual = _read_csv(result_dir / "relative_movement.csv")
    expected = case["expected_movement"]
    assert len(actual) == len(expected)
    for row, truth in zip(actual, expected):
        assert int(row["frame"]) == truth["frame"]
        assert float(row["time_s"]) == pytest.approx(truth["time_s"], abs=1e-4)
        for key in ("sliding_mm", "opening_mm", "total_mm", "rotation_deg"):
            assert float(row[key]) == pytest.approx(truth[key], abs=2e-3)

    summary = (result_dir / "summary.txt").read_text(encoding="utf-8")
    assert "WARNING:" not in summary
    assert "Points excluded automatically: none" in summary

    points = _read_csv(result_dir / "point_report.csv")
    assert len(points) == 16
    for row in points:
        assert row["excluded"] == "no"
        assert float(row["error_mm"]) == pytest.approx(0.0, abs=2e-3)
        assert float(row["frames_tracked_pct"]) == pytest.approx(100.0)

    _maybe_generate_previews(
        case, case_id, csv_path, config_path, generate_previews
    )

def test_static_tilted_camera_world_motion_documents_perspective_bias(
    tmp_path, generate_previews
):
    spec = STATIC_TILT_MOTION_CASE
    case_id = _case_id(spec)
    case = generate_case(spec)
    case_dir = tmp_path / spec.name
    case_dir.mkdir()
    csv_path = case_dir / "synthetic_points.csv"
    config_path = case_dir / "synthetic_config.json"
    write_case(case, csv_path, config_path)

    expected = case["expected_movement"]
    outputs = {}
    for method in ("homography", "similarity"):
        completed = _run_analysis(csv_path, tmp_path, method)
        assert completed.returncode == 0, (
            f"analysis CLI failed for static tilt {method}:\n"
            f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )
        suffix = "" if method == "homography" else "_similarity"
        result_dir = case_dir / f"results_synthetic_points{suffix}"
        assert result_dir.is_dir()
        rows = _read_csv(result_dir / "relative_movement.csv")
        outputs[method] = rows
        assert len(rows) == len(expected)
        opening_error = max(
            abs(float(row["opening_mm"]) - truth["opening_mm"])
            for row, truth in zip(rows, expected)
        )
        sliding_error = max(
            abs(float(row["sliding_mm"]) - truth["sliding_mm"])
            for row, truth in zip(rows, expected)
        )
        # Static tilted camera: current image-plane analysis is perspective-biased
        # relative to world-plane truth; both methods should share this bias.
        assert opening_error > 0.05
        assert sliding_error > 0.05

        summary = (result_dir / "summary.txt").read_text(encoding="utf-8")
        assert "WARNING:" not in summary

    # With a static camera, reference correction is identity for both methods.
    for row_h, row_s in zip(outputs["homography"], outputs["similarity"]):
        assert int(row_h["frame"]) == int(row_s["frame"])
        for key in ("time_s", "sliding_mm", "opening_mm", "total_mm", "rotation_deg"):
            assert float(row_h[key]) == pytest.approx(float(row_s[key]), abs=2e-3)

    _maybe_generate_previews(case, case_id, csv_path, config_path, generate_previews)


def _assert_fronto_parallel_reference_frame(case):
    """Check t=0 camera projection is identity on the gap-rotated base layout."""
    ideal = {
        **{name: (x, y) for name, x, y in case["ref_points"]},
        **{name: (x, y) for name, x, y in case["mov_points"]},
    }
    h_gap = gap_rotation_matrix(
        float(case["config"]["gap_angle_deg"]), case["image_size_px"]
    )
    for frame, _t, name, x, y in case["rows"]:
        if frame != 1:
            continue
        ix, iy = ideal[name]
        denom = h_gap[2][0] * ix + h_gap[2][1] * iy + h_gap[2][2]
        ex = (h_gap[0][0] * ix + h_gap[0][1] * iy + h_gap[0][2]) / denom
        ey = (h_gap[1][0] * ix + h_gap[1][1] * iy + h_gap[1][2]) / denom
        assert x == pytest.approx(ex, abs=1e-9)
        assert y == pytest.approx(ey, abs=1e-9)


def _assert_centre_anchored_perspective(case):
    camera = case.get("perspective_camera")
    if camera is None:
        return
    spec = PerspectiveCameraSpec(
        tilt_x_deg=float(camera["tilt_x_deg"]),
        tilt_x_period_s=float(camera["tilt_x_period_s"]),
        tilt_y_deg=float(camera["tilt_y_deg"]),
        tilt_y_period_s=float(camera["tilt_y_period_s"]),
        height_mm=float(camera["height_mm"]),
    )
    width, height = case["image_size_px"]
    cx, cy = width / 2.0, height / 2.0
    for t in (0.5, 1.0, 3.0):
        h = perspective_projection_matrix(
            spec, t, case["image_size_px"], case["config"]["pixels_per_cm"]
        )
        denom = h[2][0] * cx + h[2][1] * cy + h[2][2]
        u = (h[0][0] * cx + h[0][1] * cy + h[0][2]) / denom
        v = (h[1][0] * cx + h[1][1] * cy + h[1][2]) / denom
        assert u == pytest.approx(cx, abs=1e-7)
        assert v == pytest.approx(cy, abs=1e-7)


def _run_perspective_case(tmp_path, spec, case_id, generate_previews):
    case = generate_case(spec)
    _assert_fronto_parallel_reference_frame(case)
    _assert_centre_anchored_perspective(case)

    case_dir = tmp_path / spec.name
    case_dir.mkdir()
    csv_path = case_dir / "synthetic_points.csv"
    config_path = case_dir / "synthetic_config.json"
    write_case(case, csv_path, config_path)

    expected = case["expected_movement"]
    outputs = {}
    max_errors = {}
    errors_by_key = {}
    for method in ("homography", "similarity"):
        completed = _run_analysis(csv_path, tmp_path, method)
        assert completed.returncode == 0, (
            f"analysis CLI failed for perspective case {case_id} ({method}):\n"
            f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )
        suffix = "" if method == "homography" else "_similarity"
        result_dir = case_dir / f"results_synthetic_points{suffix}"
        assert result_dir.is_dir()
        rows = _read_csv(result_dir / "relative_movement.csv")
        outputs[method] = rows
        assert len(rows) == len(expected)
        errors = {
            key: max(
                abs(float(row[key]) - truth[key])
                for row, truth in zip(rows, expected)
            )
            for key in ("sliding_mm", "opening_mm", "total_mm", "rotation_deg")
        }
        errors_by_key[method] = errors
        max_errors[method] = max(errors.values())

        summary = (result_dir / "summary.txt").read_text(encoding="utf-8")
        if method == "homography":
            assert max_errors[method] <= 2e-3
            assert "WARNING:" not in summary
            assert "Points excluded automatically: none" in summary
            points = _read_csv(result_dir / "point_report.csv")
            assert len(points) == 16
            for row in points:
                assert row["excluded"] == "no"
                assert float(row["error_mm"]) == pytest.approx(0.0, abs=2e-3)
                assert float(row["frames_tracked_pct"]) == pytest.approx(100.0)

    _maybe_generate_previews(case, case_id, csv_path, config_path, generate_previews)
    return case, outputs, errors_by_key, max_errors


def test_perspective_camera_shake_recovers_world_truth_and_exposes_similarity_bias(
    tmp_path, generate_previews
):
    spec = PERSPECTIVE_CAMERA_SHAKE_CASE
    case_id = _case_id(spec)
    _case, outputs, errors_by_key, max_errors = _run_perspective_case(
        tmp_path, spec, case_id, generate_previews
    )

    # Similarity cannot model the inter-frame perspective tilt.
    assert errors_by_key["similarity"]["opening_mm"] > 0.01
    assert max_errors["similarity"] >= 10.0 * max_errors["homography"]

    # Both methods see the same raw observation but correct it differently.
    differences = [
        abs(float(row_h["opening_mm"]) - float(row_s["opening_mm"]))
        for row_h, row_s in zip(outputs["homography"], outputs["similarity"])
    ]
    assert max(differences) > 0.01


def test_perspective_camera_shake_stronger_tilt_stress_scales_perspective_bias(
    tmp_path, generate_previews
):
    realistic_spec = PERSPECTIVE_CAMERA_SHAKE_CASE
    realistic_case_id = _case_id(realistic_spec)
    _case_r, _out_r, realistic_errors, realistic_max = _run_perspective_case(
        tmp_path, realistic_spec, realistic_case_id, generate_previews
    )

    stress_spec = PERSPECTIVE_CAMERA_SHAKE_STRESS_CASE
    stress_case_id = _case_id(stress_spec)
    _case_s, _out_s, stress_errors, stress_max = _run_perspective_case(
        tmp_path, stress_spec, stress_case_id, generate_previews
    )

    # 20x realistic tilt should amplify similarity perspective error roughly 20x,
    # with mild pinhole nonlinearity (total ratio observed slightly above 21).
    ratio_ranges = {
        "sliding_mm": (15.0, 21.0),
        "opening_mm": (15.0, 21.0),
        "total_mm": (15.0, 23.0),
    }
    for key, (lo, hi) in ratio_ranges.items():
        ratio = stress_errors["similarity"][key] / realistic_errors["similarity"][key]
        assert lo <= ratio <= hi, (
            f"{key}: stress/realistic similarity error ratio {ratio:.2f}"
        )
    max_ratio = stress_max["similarity"] / realistic_max["similarity"]
    assert 15.0 <= max_ratio <= 21.0, f"max similarity error ratio {max_ratio:.2f}"

    assert 0.65 <= stress_errors["similarity"]["opening_mm"] <= 1.0
    assert 0.22 <= stress_errors["similarity"]["sliding_mm"] <= 0.35
    assert 0.5 <= stress_errors["similarity"]["total_mm"] <= 0.8
    assert 0.2 <= stress_errors["similarity"]["rotation_deg"] <= 0.3
    assert stress_max["similarity"] >= 10.0 * stress_max["homography"]
