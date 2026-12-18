"""Specifications of synthetic similarity-camera-shake test cases."""
from dataclasses import replace

from tests.fixtures.synthetic.simple_case import SIMPLE_CASE
from tests.synthetic.generator import CameraMotionSpec

_SIMILARITY_SHAKE = CameraMotionSpec(
    translation_x_mm=8.0,
    translation_x_period_s=1.5,
    translation_y_mm=6.0,
    translation_y_period_s=2.0,
    rotation_deg=0.6,
    rotation_period_s=3.0,
    zoom=0.015,
    zoom_period_s=2.0,
)

CAMERA_SHAKE_CASE = replace(
    SIMPLE_CASE,
    name="synthetic_similarity_camera_shake",
    camera=_SIMILARITY_SHAKE,
)

CAMERA_SHAKE_45_CASE = replace(
    CAMERA_SHAKE_CASE,
    name="synthetic_similarity_camera_shake_45",
    gap_angle_deg=45.0,
)

CAMERA_SHAKE_CASES = (CAMERA_SHAKE_CASE, CAMERA_SHAKE_45_CASE)
