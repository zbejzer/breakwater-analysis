"""End-to-end correctness tests on synthetic planar data with known truth."""
import csv
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.fixtures.synthetic.angle_cases import ANGLE_CASES
from tests.fixtures.synthetic.camera_shake_case import CAMERA_SHAKE_CASES
from tests.fixtures.synthetic.simple_case import SIMPLE_CASE
from tests.fixtures.synthetic.static_tilt_case import STATIC_TILT_MOTION_CASE
from tests.synthetic.generator import generate_case, write_case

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
        assert opening_error > 1.0
        assert sliding_error > 0.1

        summary = (result_dir / "summary.txt").read_text(encoding="utf-8")
        assert "WARNING:" not in summary

    # With a static camera, reference correction is identity for both methods.
    for row_h, row_s in zip(outputs["homography"], outputs["similarity"]):
        assert int(row_h["frame"]) == int(row_s["frame"])
        for key in ("time_s", "sliding_mm", "opening_mm", "total_mm", "rotation_deg"):
            assert float(row_h[key]) == pytest.approx(float(row_s[key]), abs=2e-3)

    _maybe_generate_previews(case, case_id, csv_path, config_path, generate_previews)
