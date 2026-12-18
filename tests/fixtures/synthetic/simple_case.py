"""Specification of the simple synthetic planar test case."""
from tests.synthetic.generator import SyntheticCaseSpec, grid_points

SIMPLE_CASE = SyntheticCaseSpec(
    name="synthetic_simple",
    gap_angle_deg=0.0,
    pixels_per_cm=10.0,  # 1 px = 1 mm
    frame_count=180,
    fps=30,
    image_size_px=(1000, 800),
    ref_points=grid_points(
        (230.0, 410.0, 590.0, 770.0), (520.0, 630.0), "ref"
    ),
    mov_points=grid_points(
        (230.0, 410.0, 590.0, 770.0), (170.0, 280.0), "mov"
    ),
    opening_amplitude_mm=10.0,
    opening_period_s=2.0,
    sliding_amplitude_mm=5.0,
    sliding_period_s=3.0,
)
