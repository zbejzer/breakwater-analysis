"""Specifications of the standard synthetic gap-angle variants."""
from dataclasses import replace

from tests.fixtures.synthetic.simple_case import SIMPLE_CASE

ANGLE_VARIANTS = (30, 45, 60, 90, -30, -45, -60)

ANGLE_CASES = tuple(
    replace(
        SIMPLE_CASE,
        name=f"synthetic_simple_angle_{angle:g}",
        gap_angle_deg=float(angle),
    )
    for angle in ANGLE_VARIANTS
)
