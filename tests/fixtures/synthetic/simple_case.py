"""Specification of the simple synthetic planar test case."""
from tests.synthetic.generator import SyntheticCaseSpec, grid_points

SIMPLE_CASE = SyntheticCaseSpec(
    name="synthetic_simple",
    gap_angle_deg=0.0,
    pixels_per_cm=40.0,
    frame_count=180,
    fps=30,
    image_size_px=(1920, 1080),
    ref_points=grid_points(
        (660.0, 860.0, 1060.0, 1260.0), (750.0, 900.0), "ref"
    ),
    mov_points=grid_points(
        (660.0, 860.0, 1060.0, 1260.0), (180.0, 330.0), "mov"
    ),
    opening_amplitude_mm=1.0,
    opening_period_s=6.0,
    sliding_amplitude_mm=2.5,
    sliding_period_s=5.0,
)
