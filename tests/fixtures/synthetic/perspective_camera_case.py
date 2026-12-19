"""Fronto-parallel reference perspective camera-shake cases."""
from dataclasses import replace

from tests.fixtures.synthetic.simple_case import SIMPLE_CASE
from tests.synthetic.generator import PerspectiveCameraSpec

_PERSPECTIVE_SHAKE = PerspectiveCameraSpec(
    tilt_x_deg=0.2,
    tilt_x_period_s=4.0,
    tilt_y_deg=0.1,
    tilt_y_period_s=6.0,
    height_mm=1000.0,
)

PERSPECTIVE_CAMERA_SHAKE_CASE = replace(
    SIMPLE_CASE,
    name="synthetic_perspective_camera_shake",
    perspective_camera=_PERSPECTIVE_SHAKE,
)

PERSPECTIVE_CAMERA_SHAKE_CASES = (PERSPECTIVE_CAMERA_SHAKE_CASE,)

# Separate stronger-tilt stress case (20x realistic) for error-scaling data and clearer previews.
_PERSPECTIVE_SHAKE_STRESS = PerspectiveCameraSpec(
    tilt_x_deg=4.0,
    tilt_x_period_s=4.0,
    tilt_y_deg=2.0,
    tilt_y_period_s=6.0,
    height_mm=1000.0,
)

PERSPECTIVE_CAMERA_SHAKE_STRESS_CASE = replace(
    SIMPLE_CASE,
    name="synthetic_perspective_camera_shake_stress",
    perspective_camera=_PERSPECTIVE_SHAKE_STRESS,
)

PERSPECTIVE_CAMERA_SHAKE_STRESS_CASES = (
    PERSPECTIVE_CAMERA_SHAKE_STRESS_CASE,
)
