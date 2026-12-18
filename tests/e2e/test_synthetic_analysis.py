"""End-to-end correctness tests on synthetic planar data with known truth."""
import csv
import subprocess
import sys

import pytest

from tests.fixtures.synthetic.angle_cases import ANGLE_CASES
from tests.fixtures.synthetic.camera_shake_case import CAMERA_SHAKE_CASES
from tests.fixtures.synthetic.simple_case import SIMPLE_CASE
from tests.synthetic.generator import generate_case, write_case


def _read_csv(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _run_analysis(csv_paths, cwd, method):
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "breakwater_analysis.analysis",
            *[str(path) for path in csv_paths],
            "--method",
            method,
        ],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def _assert_matches_truth(result_dir, expected):
    actual = _read_csv(result_dir / "relative_movement.csv")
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


@pytest.mark.parametrize("method", ["homography", "similarity"])
def test_simple_synthetic_case_recovers_known_motion(tmp_path, method):
    case = generate_case(SIMPLE_CASE)
    csv_path = tmp_path / "synthetic_simple_points.csv"
    config_path = tmp_path / "synthetic_simple_config.json"
    write_case(case, csv_path, config_path)

    completed = _run_analysis([csv_path], tmp_path, method)
    assert completed.returncode == 0, (
        f"analysis CLI failed for synthetic {method} case:\n"
        f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
    )

    suffix = "" if method == "homography" else "_similarity"
    result_dir = tmp_path / f"results_synthetic_simple_points{suffix}"
    assert result_dir.is_dir()
    _assert_matches_truth(result_dir, case["expected_movement"])


@pytest.mark.parametrize("method", ["homography", "similarity"])
def test_synthetic_angle_variants_recover_known_motion(tmp_path, method):
    csv_paths = []
    expected_by_angle = {}
    for spec in ANGLE_CASES:
        case = generate_case(spec)
        case_dir = tmp_path / f"angle_{spec.gap_angle_deg:g}"
        case_dir.mkdir()
        csv_path = case_dir / "synthetic_points.csv"
        config_path = case_dir / "synthetic_config.json"
        write_case(case, csv_path, config_path)
        csv_paths.append(csv_path)
        expected_by_angle[spec.gap_angle_deg] = case["expected_movement"]

    completed = _run_analysis(csv_paths, tmp_path, method)
    assert completed.returncode == 0, (
        f"analysis CLI failed for synthetic angle {method} cases:\n"
        f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
    )

    suffix = "" if method == "homography" else "_similarity"
    for spec in ANGLE_CASES:
        case_dir = tmp_path / f"angle_{spec.gap_angle_deg:g}"
        result_dir = case_dir / f"results_synthetic_points{suffix}"
        assert result_dir.is_dir()
        _assert_matches_truth(result_dir, expected_by_angle[spec.gap_angle_deg])

@pytest.mark.parametrize("method", ["homography", "similarity"])
def test_similarity_camera_shake_cases_recover_known_motion(tmp_path, method):
    csv_paths = []
    expected_by_name = {}
    for spec in CAMERA_SHAKE_CASES:
        case = generate_case(spec)
        case_dir = tmp_path / spec.name
        case_dir.mkdir()
        csv_path = case_dir / "synthetic_points.csv"
        config_path = case_dir / "synthetic_config.json"
        write_case(case, csv_path, config_path)
        csv_paths.append(csv_path)
        expected_by_name[spec.name] = case["expected_movement"]

    completed = _run_analysis(csv_paths, tmp_path, method)
    assert completed.returncode == 0, (
        f"analysis CLI failed for camera shake {method} cases:\n"
        f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
    )

    suffix = "" if method == "homography" else "_similarity"
    for spec in CAMERA_SHAKE_CASES:
        case_dir = tmp_path / spec.name
        result_dir = case_dir / f"results_synthetic_points{suffix}"
        assert result_dir.is_dir()
        _assert_matches_truth(result_dir, expected_by_name[spec.name])
