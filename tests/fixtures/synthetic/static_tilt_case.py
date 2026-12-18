"""Static tilted-camera case with world-plane truth."""
from dataclasses import replace

from tests.fixtures.synthetic.simple_case import SIMPLE_CASE
from tests.synthetic.generator import WorldCameraSpec

_TILTED_CAMERA = WorldCameraSpec(tilt_deg=20.0, height_mm=1000.0)

STATIC_TILT_MOTION_CASE = replace(
    SIMPLE_CASE,
    name="synthetic_static_tilt_motion",
    world_camera=_TILTED_CAMERA,
)

STATIC_TILT_CASES = (STATIC_TILT_MOTION_CASE,)
