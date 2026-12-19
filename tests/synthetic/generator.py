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
from typing import Optional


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
class WorldCameraSpec:
    """Static pinhole camera tilted around the horizontal image axis."""

    tilt_deg: float
    height_mm: float = 1000.0


@dataclass(frozen=True)
class PerspectiveCameraSpec:
    """Dynamic pinhole camera tilting around image x/y axes (zero at t=0)."""

    tilt_x_deg: float = 0.0
    tilt_x_period_s: float = 1.0
    tilt_y_deg: float = 0.0
    tilt_y_period_s: float = 1.0
    height_mm: float = 1000.0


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
    world_camera: Optional[WorldCameraSpec] = None
    perspective_camera: Optional[PerspectiveCameraSpec] = None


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


def perspective_camera_state(camera, t):
    """Return (tilt_x_deg, tilt_y_deg) at time t (zero at t=0)."""
    get = camera.get if isinstance(camera, dict) else lambda name: getattr(camera, name)

    def wave(amplitude_key, period_key):
        amplitude = float(get(amplitude_key))
        if amplitude == 0.0:
            return 0.0
        period = float(get(period_key))
        return amplitude * math.sin(2 * math.pi * t / period)

    return (
        wave("tilt_x_deg", "tilt_x_period_s"),
        wave("tilt_y_deg", "tilt_y_period_s"),
    )


def grid_points(xs, ys, prefix):
    """Build numbered track tuples ``(name, x, y)`` on a regular grid."""
    return tuple(
        (f"{prefix}_{row * len(xs) + col + 1}", float(x), float(y))
        for row, y in enumerate(ys)
        for col, x in enumerate(xs)
    )


def world_projection_matrix(world_camera, image_size_px, pixels_per_cm=10.0):
    """Return the 3x3 homography mapping ideal plane pixels to tilted image pixels."""
    width, height = image_size_px
    cx, cy = width / 2.0, height / 2.0
    pixels_per_mm = pixels_per_cm / 10.0
    tilt = math.radians(world_camera.tilt_deg)
    cos_t, sin_t = math.cos(tilt), math.sin(tilt)
    a = sin_t * cos_t / world_camera.height_mm
    plane_to_centered_mm = (
        (1.0 / pixels_per_mm, 0.0, -cx / pixels_per_mm),
        (0.0, 1.0 / pixels_per_mm, -cy / pixels_per_mm),
        (0.0, 0.0, 1.0),
    )
    tilt_centered = (
        (1.0, 0.0, 0.0),
        (0.0, cos_t, 0.0),
        (0.0, -a, 1.0),
    )
    centered_mm_to_image = (
        (pixels_per_mm, 0.0, cx),
        (0.0, pixels_per_mm, cy),
        (0.0, 0.0, 1.0),
    )
    return _matmul(
        centered_mm_to_image,
        _matmul(tilt_centered, plane_to_centered_mm),
    )


def project_world_point(
    x, y, world_camera, image_size_px, pixels_per_cm=10.0
):
    """Project an ideal-plane point through the static tilted pinhole camera."""
    h = world_projection_matrix(world_camera, image_size_px, pixels_per_cm)
    denominator = h[2][0] * x + h[2][1] * y + h[2][2]
    u = (h[0][0] * x + h[0][1] * y + h[0][2]) / denominator
    v = (h[1][0] * x + h[1][1] * y + h[1][2]) / denominator
    return u, v


def _matmul(a, b):
    return tuple(
        tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3))
        for i in range(3)
    )


def _pixel_to_centered_mm_matrix(image_size_px, pixels_per_cm):
    """Map ideal-plane pixel coordinates to centred plane millimetres."""
    width, height = image_size_px
    cx, cy = width / 2.0, height / 2.0
    px_per_mm = pixels_per_cm / 10.0
    return (
        (1.0 / px_per_mm, 0.0, -cx / px_per_mm),
        (0.0, 1.0 / px_per_mm, -cy / px_per_mm),
        (0.0, 0.0, 1.0),
    )


def perspective_projection_matrix(
    perspective_camera, time_s, image_size_px, pixels_per_cm=10.0
):
    """3x3 homography for a centre-anchored dynamic perspective tilt.

    The reference pose at t=0 is fronto-parallel and maps plane pixels
    identically to image pixels at the nominal central scale (1 px = 1 mm
    when pixels_per_cm = 10). Tilt angles are zero at t=0. At nonzero tilt
    the pinhole projection is post-translated so the plane/image centre stays
    fixed, isolating projective/keystone distortion from the global image
    shift caused by rotating the camera about its optical centre.
    """
    tilt_x_deg, tilt_y_deg = perspective_camera_state(perspective_camera, time_s)
    if tilt_x_deg == 0.0 and tilt_y_deg == 0.0:
        return ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

    width, height = image_size_px
    cx, cy = width / 2.0, height / 2.0
    pixels_per_mm = pixels_per_cm / 10.0
    height_mm = float(perspective_camera.height_mm)
    focal_px = pixels_per_mm * height_mm

    ax = math.radians(tilt_x_deg)
    ay = math.radians(tilt_y_deg)
    cax, sax = math.cos(ax), math.sin(ax)
    cay, say = math.cos(ay), math.sin(ay)
    rx = (
        (1.0, 0.0, 0.0),
        (0.0, cax, -sax),
        (0.0, sax, cax),
    )
    ry = (
        (cay, 0.0, say),
        (0.0, 1.0, 0.0),
        (-say, 0.0, cay),
    )
    q = _matmul(ry, rx)
    # Camera coordinates of V = P - C with C=(0,0,height) in plane mm:
    # c = B @ Q^T @ A @ [X, Y, 1]^T, where A raises the plane point to V.
    q_t = tuple(tuple(q[j][i] for j in range(3)) for i in range(3))
    b = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, -1.0))
    a = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, -height_mm))
    camera_from_plane = _matmul(b, _matmul(q_t, a))
    t_mm = _pixel_to_centered_mm_matrix(image_size_px, pixels_per_cm)
    camera_from_pixel = _matmul(camera_from_plane, t_mm)
    k = ((focal_px, 0.0, cx), (0.0, focal_px, cy), (0.0, 0.0, 1.0))
    matrix = _matmul(k, camera_from_pixel)
    norm = matrix[2][2]
    if abs(norm) > 1e-12:
        matrix = tuple(
            tuple(value / norm for value in row) for row in matrix
        )
    # Centre-anchor the projection: keep the plane centre at image centre.
    denom_c = matrix[2][0] * cx + matrix[2][1] * cy + matrix[2][2]
    u_c = (matrix[0][0] * cx + matrix[0][1] * cy + matrix[0][2]) / denom_c
    v_c = (matrix[1][0] * cx + matrix[1][1] * cy + matrix[1][2]) / denom_c
    anchor = ((1.0, 0.0, cx - u_c), (0.0, 1.0, cy - v_c), (0.0, 0.0, 1.0))
    matrix = _matmul(anchor, matrix)
    norm = matrix[2][2]
    if abs(norm) > 1e-12:
        matrix = tuple(
            tuple(value / norm for value in row) for row in matrix
        )
    return matrix


def _transform_point(matrix, x, y):
    denominator = (
        matrix[2][0] * x + matrix[2][1] * y + matrix[2][2]
    )
    u = (matrix[0][0] * x + matrix[0][1] * y + matrix[0][2]) / denominator
    v = (matrix[1][0] * x + matrix[1][1] * y + matrix[1][2]) / denominator
    return u, v


def gap_rotation_matrix(gap_angle_deg, image_size_px):
    """3x3 homography rotating the ideal image around its centre."""
    if gap_angle_deg == 0.0:
        return ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    width, height = image_size_px
    cx, cy = width / 2.0, height / 2.0
    theta = math.radians(gap_angle_deg)
    c, sn = math.cos(theta), math.sin(theta)
    return (
        (c, sn, cx - cx * c - cy * sn),
        (-sn, c, cy + cx * sn - cy * c),
        (0.0, 0.0, 1.0),
    )


def camera_similarity_matrix(
    camera, t, image_size_px, pixels_per_cm=10.0
):
    """3x3 homography for the camera similarity motion around image centre."""
    tx_mm, ty_mm, zoom_scale, rotation_deg = camera_state(camera, t)
    if (
        tx_mm == 0.0
        and ty_mm == 0.0
        and zoom_scale == 1.0
        and rotation_deg == 0.0
    ):
        return ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    pixels_per_mm = pixels_per_cm / 10.0
    tx = tx_mm * pixels_per_mm
    ty = ty_mm * pixels_per_mm
    width, height = image_size_px
    cx, cy = width / 2.0, height / 2.0
    theta = math.radians(rotation_deg)
    c, sn = math.cos(theta), math.sin(theta)
    return (
        (
            zoom_scale * c,
            zoom_scale * sn,
            cx + tx - zoom_scale * (cx * c + cy * sn),
        ),
        (
            -zoom_scale * sn,
            zoom_scale * c,
            cy + ty - zoom_scale * (-cx * sn + cy * c),
        ),
        (0.0, 0.0, 1.0),
    )


def generate_case(spec):
    """Generate rows, config, metadata, and expected truth for a case spec."""
    if spec.world_camera is not None and spec.perspective_camera is not None:
        raise ValueError("Specify either world_camera or perspective_camera, not both")
    h_gap = gap_rotation_matrix(spec.gap_angle_deg, spec.image_size_px)
    if spec.world_camera is not None:
        h_projection = world_projection_matrix(
            spec.world_camera, spec.image_size_px, spec.pixels_per_cm
        )
    else:
        h_projection = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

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
        h_camera = camera_similarity_matrix(
            spec.camera, t, spec.image_size_px, spec.pixels_per_cm
        )
        if spec.perspective_camera is not None:
            h_projection = perspective_projection_matrix(
                spec.perspective_camera,
                t,
                spec.image_size_px,
                spec.pixels_per_cm,
            )
        matrix = _matmul(h_camera, _matmul(h_projection, h_gap))
        pixels_per_mm = spec.pixels_per_cm / 10.0
        # Opening is positive when the moving fragment moves away across the
        # gap (local negative y); sliding is positive along the gap direction
        # (local positive x). Convert physical mm to ideal plane pixels.
        for name, x, y in spec.ref_points:
            rx, ry = _transform_point(matrix, x, y)
            rows.append([frame, t, name, rx, ry])
        for name, x, y in spec.mov_points:
            rx, ry = _transform_point(
                matrix,
                x + sliding_mm * pixels_per_mm,
                y - opening_mm * pixels_per_mm,
            )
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
        "world_camera": (
            None if spec.world_camera is None else asdict(spec.world_camera)
        ),
        "perspective_camera": (
            None
            if spec.perspective_camera is None
            else asdict(spec.perspective_camera)
        ),
        "truth_space": "world_plane",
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
