"""End-to-end regression tests for the analysis CLI on the tracked clip 1 fixture."""
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = [pytest.mark.tracked, pytest.mark.clip01]

FIXTURE_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "tracked" / "clip01"
CSV_NAME = "clip01_points.csv"
CONFIG_NAME = "clip01_config.json"

EXPECTED_FILES = [
    (f"expected_{method}.json", method)
    for method in ("homography", "similarity")
]


def _read_csv(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _summary_warnings(text):
    return [line.strip() for line in text.splitlines() if "WARNING:" in line]


@pytest.mark.parametrize("expected_name, method", EXPECTED_FILES)
def test_clip01_matches_expected_snapshot(tmp_path, expected_name, method):
    expected = json.loads((FIXTURE_DIR / expected_name).read_text(encoding="utf-8"))
    assert expected["method"] == method

    shutil.copy2(FIXTURE_DIR / CSV_NAME, tmp_path / CSV_NAME)
    shutil.copy2(FIXTURE_DIR / CONFIG_NAME, tmp_path / CONFIG_NAME)

    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "breakwater_analysis.analysis",
            str(tmp_path / CSV_NAME),
            "--method",
            method,
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, (
        f"analysis CLI failed for {method}:\n"
        f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
    )

    suffix = "" if method == "homography" else "_similarity"
    result_dir = tmp_path / f"results_clip01_points{suffix}"
    assert result_dir.is_dir()

    actual_files = sorted(p.name for p in result_dir.iterdir() if p.is_file())
    assert actual_files == expected["output_files"]
    for name in expected["output_files"]:
        path = result_dir / name
        assert path.stat().st_size > 0
        if path.suffix == ".png":
            assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

    summary = (result_dir / "summary.txt").read_text(encoding="utf-8")
    assert (
        f"Pixels per cm: {expected['pixels_per_cm']:g}, "
        f"gap angle: {expected['gap_angle_deg']:g} deg, method: {method}"
    ) in summary
    assert f"Reference frame (geometry and scale): {expected['reference_frame']}" in summary
    assert _summary_warnings(summary) == expected["warnings"]

    movement = _read_csv(result_dir / "relative_movement.csv")
    assert len(movement) == len(expected["relative_movement"])
    for actual, wanted in zip(movement, expected["relative_movement"]):
        assert int(actual["frame"]) == wanted["frame"]
        assert float(actual["time_s"]) == pytest.approx(wanted["time_s"], abs=1e-4)
        for key in ("sliding_mm", "opening_mm", "total_mm", "rotation_deg"):
            assert float(actual[key]) == pytest.approx(wanted[key], abs=2e-3)

    point_report = _read_csv(result_dir / "point_report.csv")
    assert len(point_report) == len(expected["point_report"])
    for actual, wanted in zip(point_report, expected["point_report"]):
        assert actual["point"] == wanted["point"]
        assert actual["group"] == wanted["group"]
        assert actual["excluded"] == wanted["excluded"]
        for key in ("error_mm", "jitter_px", "weight", "frames_tracked_pct"):
            if wanted[key] is None:
                assert actual[key] == ""
            else:
                assert float(actual[key]) == pytest.approx(wanted[key], abs=2e-3)
