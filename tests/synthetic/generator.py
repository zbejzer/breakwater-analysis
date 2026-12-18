"""Deterministic synthetic planar track generation with known ground truth.

A case is described by a ``SyntheticCaseSpec`` from ``tests/fixtures/synthetic``.
By convention the reference fragment is on the side below the unrotated
horizontal gap and the moving fragment is above it; a case-level
``gap_angle_deg`` rotates the whole scene around the image centre.
"""
import csv
import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class CameraMotionSpec:
    """Smooth similarity camera shake (all terms zero/identity at t=0)."""

    translation_x_mm: float = 0.0
    translation_x_period_s: float = 1.0
    translation_y_mm: float = 0.0
    translation_y_period_s: float = 1.0
    rotation_deg: float = 0.0
    rotation_period_s: float = 1.0
    zoom: float = 0.0  # fractional scale amplitude, e.g. 0.02 = +/-2%
    zoom_period_s: float = 1.0


@dataclass(frozen=True)
class SyntheticCaseSpec:
    """Complete specification of one deterministic synthetic planar case."""

    name: str
    gap_angle_deg: float
    pixels_per_cm: float
    frame_count: int
    fps: int
    image_size_px: tuple
    ref_points: tuple
    mov_points: tuple
    opening_amplitude_mm: float
    opening_period_s: float
    sliding_amplitude_mm: float
    sliding_period_s: float
    camera: CameraMotionSpec = field(default_factory=CameraMotionSpec)


def camera_state(camera, t):
    """Return (tx, ty, zoom_scale, rotation_deg) at time t (seconds)."""
    get = camera.get if isinstance(camera, dict) else lambda name: getattr(camera, name)

    def wave(amplitude_key, period_key):
        amplitude = float(get(amplitude_key))
        if amplitude == 0.0:
            return 0.0
        period = float(get(period_key))
        return amplitude * math.sin(2 * math.pi * t / period)

    tx = wave("translation_x_mm", "translation_x_period_s")
    ty = wave("translation_y_mm", "translation_y_period_s")
    rotation_deg = wave("rotation_deg", "rotation_period_s")
    zoom_scale = 1.0 + wave("zoom", "zoom_period_s")
    return tx, ty, zoom_scale, rotation_deg


def grid_points(xs, ys, prefix):
    """Build numbered track tuples ``(name, x, y)`` on a regular grid."""
    return tuple(
        (f"{prefix}_{row * len(xs) + col + 1}", float(x), float(y))
        for row, y in enumerate(ys)
        for col, x in enumerate(xs)
    )


def generate_case(spec):
    """Generate rows, config, metadata, and expected truth for a case spec."""
    theta = math.radians(spec.gap_angle_deg)
    cos_t, sin_t = math.cos(theta), math.sin(theta)
    cx, cy = spec.image_size_px[0] / 2, spec.image_size_px[1] / 2

    def rotate(x, y):
        # Complex-z rotation z' = z * exp(-i * theta) around the image centre;
        # gap_angle_deg = 0 is the unrotated horizontal-gap layout.
        dx, dy = x - cx, y - cy
        return (
            cx + dx * cos_t + dy * sin_t,
            cy - dx * sin_t + dy * cos_t,
        )

    def project(x, y, t):
        gx, gy = rotate(x, y)
        tx, ty, zoom_scale, rotation_deg = camera_state(spec.camera, t)
        if tx == 0.0 and ty == 0.0 and zoom_scale == 1.0 and rotation_deg == 0.0:
            return gx, gy
        theta_cam = math.radians(rotation_deg)
        cc, sc = math.cos(theta_cam), math.sin(theta_cam)
        dx, dy = gx - cx, gy - cy
        return (
            cx + tx + zoom_scale * (dx * cc + dy * sc),
            cy + ty + zoom_scale * (-dx * sc + dy * cc),
        )

    rows = []
    truth = []
    for frame in range(1, spec.frame_count + 1):
        t = (frame - 1) / spec.fps
        opening_mm = spec.opening_amplitude_mm * math.sin(
            2 * math.pi * t / spec.opening_period_s
        )
        sliding_mm = spec.sliding_amplitude_mm * math.sin(
            2 * math.pi * t / spec.sliding_period_s
        )
        # 1 px = 1 mm when pixels_per_cm = 10. Opening is positive when the
        # moving fragment moves away across the gap (local negative y);
        # sliding is positive along the gap direction (local positive x).
        for name, x, y in spec.ref_points:
            rx, ry = project(x, y, t)
            rows.append([frame, t, name, rx, ry])
        for name, x, y in spec.mov_points:
            rx, ry = project(x + sliding_mm, y - opening_mm, t)
            rows.append([frame, t, name, rx, ry])
        truth.append((frame, t, sliding_mm, opening_mm))

    # Match the analysis convention: output is relative to the mean over used frames.
    mean_sliding = sum(item[2] for item in truth) / len(truth)
    mean_opening = sum(item[3] for item in truth) / len(truth)
    expected_movement = []
    for frame, t, sliding_mm, opening_mm in truth:
        sliding = sliding_mm - mean_sliding
        opening = opening_mm - mean_opening
        expected_movement.append(
            {
                "frame": frame,
                "time_s": t,
                "sliding_mm": sliding,
                "opening_mm": opening,
                "total_mm": math.hypot(sliding, opening),
                "rotation_deg": 0.0,
            }
        )

    return {
        "name": spec.name,
        "data_source": "synthetic (not tracked data)",
        "config": {
            "pixels_per_cm": spec.pixels_per_cm,
            "gap_angle_deg": spec.gap_angle_deg,
        },
        "image_size_px": spec.image_size_px,
        "ref_points": spec.ref_points,
        "mov_points": spec.mov_points,
        "frame_count": spec.frame_count,
        "fps": spec.fps,
        "opening_amplitude_mm": spec.opening_amplitude_mm,
        "opening_period_s": spec.opening_period_s,
        "sliding_amplitude_mm": spec.sliding_amplitude_mm,
        "sliding_period_s": spec.sliding_period_s,
        "camera": asdict(spec.camera),
        "rows": rows,
        "expected_movement": expected_movement,
    }


def write_case(case, csv_path, config_path):
    """Write a generated case as an analysis input CSV and JSON config."""
    csv_path = Path(csv_path)
    config_path = Path(config_path)
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["frame", "time_s", "track", "x_px", "y_px"])
        for frame, t, track, x, y in case["rows"]:
            writer.writerow([frame, f"{t:.6f}", track, f"{x:.4f}", f"{y:.4f}"])
    config_path.write_text(
        json.dumps(case["config"], indent=2) + "\n", encoding="utf-8"
    )
    return csv_path, config_path
