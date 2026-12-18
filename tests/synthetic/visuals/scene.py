"""Shared scene/background rendering for synthetic preview images."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from tests.synthetic.generator import camera_state

GAP_COLOUR = (24, 24, 24)
REF_COLOUR = (31, 95, 209)
MOV_COLOUR = (214, 39, 40)
ARROW_COLOUR = (255, 217, 47)


def load_font(size):
    try:
        return ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size
        )
    except OSError:
        return ImageFont.load_default()


def camera_active(case):
    camera = case.get("camera", {})
    keys = ("translation_x_mm", "translation_y_mm", "rotation_deg", "zoom")
    return any(float(camera.get(key, 0.0)) != 0.0 for key in keys)


def camera_text(case, t):
    tx, ty, zoom_scale, rotation_deg = camera_state(case["camera"], t)
    return (
        f"camera: tx={tx:+.2f} mm, ty={ty:+.2f} mm, "
        f"rot={rotation_deg:+.2f} deg, zoom={zoom_scale:.4f}x"
    )


def apply_camera_to_image(image, case, t):
    """Apply the case's similarity camera motion around the image centre."""
    if not camera_active(case):
        return image
    tx, ty, zoom_scale, rotation_deg = camera_state(case["camera"], t)
    if tx == 0.0 and ty == 0.0 and zoom_scale == 1.0 and rotation_deg == 0.0:
        return image
    width, height = image.size
    src_w, src_h = case["image_size_px"]
    sx, sy = width / src_w, height / src_h
    tx_px, ty_px = tx * sx, ty * sy
    cx, cy = width / 2.0, height / 2.0
    theta = math.radians(rotation_deg)
    c, sn = math.cos(theta), math.sin(theta)
    # Inverse of the forward similarity transform:
    # X = cx + tx + zoom*(dx*cos + dy*sin)
    # Y = cy + ty + zoom*(-dx*sin + dy*cos)
    a = c / zoom_scale
    b = -sn / zoom_scale
    cc = cx - (c * (cx + tx_px) - sn * (cy + ty_px)) / zoom_scale
    d = sn / zoom_scale
    e = c / zoom_scale
    ff = cy - (sn * (cx + tx_px) + c * (cy + ty_px)) / zoom_scale
    return image.transform(
        (width, height),
        Image.Transform.AFFINE,
        (a, b, cc, d, e, ff),
        resample=Image.Resampling.BICUBIC,
        fillcolor=GAP_COLOUR,
    )


def slab_texture(width, height, tone, seed, large_flecks=0):
    """Simple GIF-friendly slab texture with sparse aggregate flecks."""
    image = Image.new("RGB", (width, height), (tone, tone, tone))
    draw = ImageDraw.Draw(image)
    rng = np.random.default_rng(seed)
    for _ in range(large_flecks):
        x = int(rng.integers(25, max(26, width - 25)))
        y = int(rng.integers(25, max(26, height - 25)))
        rx = int(rng.integers(8, 17))
        ry = int(rng.integers(6, 14))
        delta = int(rng.choice([-18, 18]))
        shade = max(20, min(230, tone + delta))
        draw.ellipse((x - rx, y - ry, x + rx, y + ry), fill=(shade, shade, shade))
    for _ in range(int(width * height / 600)):
        x = int(rng.integers(0, width))
        y = int(rng.integers(0, height))
        delta = int(rng.integers(-27, 28))
        fleck = tuple(max(20, min(220, tone + delta)) for _ in range(3))
        r = int(rng.integers(1, 3))
        draw.ellipse((x - r, y - r, x + r, y + r), fill=fleck)
    return image


def render_scene(case, sliding_mm, opening_mm, time_s, size=(1000, 800),
                 include_markers=False, include_arrows=False,
                 include_base_hollow=False):
    """Render the synthetic scene at one frame in display coordinates.

    This is the single source of truth for visual slab/gap/point/camera
    geometry. It renders the unrotated local scene on a padded work canvas,
    rotates it by ``gap_angle_deg``, crops it to ``size``, then applies the
    case's camera transform.
    """
    width, height = case["image_size_px"]
    scale_x = size[0] / width
    scale_y = size[1] / height
    gap_angle = float(case["config"]["gap_angle_deg"])

    max_radius = int(math.ceil(math.hypot(size[0] / 2, size[1] / 2))) + 10
    work_w = work_h = 2 * max_radius
    offset_x = max_radius - size[0] // 2
    offset_y = max_radius - size[1] // 2
    center = (max_radius, max_radius)

    top_base_edge = offset_y + int(round(392 * scale_y))
    ref_top_edge = offset_y + int(round(408 * scale_y))
    max_shift_y = int(math.ceil(case["opening_amplitude_mm"] * scale_y)) + 2
    margin_x = int(math.ceil(case["sliding_amplitude_mm"] * scale_x)) + 2

    top_texture = slab_texture(
        work_w + 2 * margin_x,
        top_base_edge + max_shift_y,
        124,
        seed=1234,
        large_flecks=4,
    )
    bottom_texture = slab_texture(
        work_w, work_h - ref_top_edge, 142, seed=4321, large_flecks=4
    )

    work = Image.new("RGB", (work_w, work_h), GAP_COLOUR)
    work.paste(bottom_texture, (0, ref_top_edge))
    opening_px = opening_mm * scale_y
    sliding_px = sliding_mm * scale_x
    paste_y = top_base_edge - int(round(opening_px)) - top_texture.height
    paste_x = -margin_x + int(round(sliding_px))
    work.paste(top_texture, (paste_x, paste_y))

    def to_work(x, y):
        return (
            int(round(offset_x + x * scale_x)),
            int(round(offset_y + y * scale_y)),
        )

    if include_markers:
        draw = ImageDraw.Draw(work, "RGBA")
        base = {
            **{name: (x, y) for name, x, y in case["ref_points"]},
            **{name: (x, y) for name, x, y in case["mov_points"]},
        }
        if include_base_hollow:
            for name, _x, _y in case["mov_points"]:
                bx, by = to_work(*base[name])
                draw.ellipse(
                    (bx - 5, by - 5, bx + 5, by + 5),
                    outline=(255, 255, 255, 130), width=1,
                )
        for _name, x, y in case["ref_points"]:
            px, py = to_work(x, y)
            r = 5
            draw.ellipse(
                (px - r, py - r, px + r, py + r),
                fill=REF_COLOUR + (255,),
                outline=(255, 255, 255, 255),
            )
        for _name, bx0, by0 in case["mov_points"]:
            px, py = to_work(bx0 + sliding_mm, by0 - opening_mm)
            r = 7
            draw.polygon(
                [(px, py - r), (px - r, py + r), (px + r, py + r)],
                fill=MOV_COLOUR + (255,),
                outline=(255, 255, 255, 255),
            )
        if include_arrows:
            for _name, bx0, by0 in case["mov_points"]:
                bx, by = to_work(bx0, by0)
                cx, cy = to_work(bx0 + sliding_mm, by0 - opening_mm)
                draw.line(
                    [(bx, by), (cx, cy)], fill=ARROW_COLOUR + (255,), width=3
                )
                draw.ellipse(
                    (cx - 2, cy - 2, cx + 2, cy + 2),
                    fill=ARROW_COLOUR + (255,),
                )

    if gap_angle:
        work = work.rotate(
            gap_angle, resample=Image.Resampling.BICUBIC, center=center
        )
    image = work.crop(
        (offset_x, offset_y, offset_x + size[0], offset_y + size[1])
    )
    return apply_camera_to_image(image, case, time_s)
