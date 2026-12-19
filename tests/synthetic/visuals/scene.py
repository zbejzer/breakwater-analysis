"""Shared scene/background rendering for synthetic preview images."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from tests.synthetic.generator import (
    PerspectiveCameraSpec,
    WorldCameraSpec,
    camera_similarity_matrix,
    camera_state,
    gap_rotation_matrix,
    perspective_camera_state,
    perspective_projection_matrix,
    world_projection_matrix,
)

GAP_COLOUR = (24, 24, 24)
REF_COLOUR = (31, 95, 209)
MOV_COLOUR = (214, 39, 40)
ARROW_COLOUR = (255, 217, 47)
WORLD_GRID_MM = 100.0
CAMERA_GRID_MM_NOMINAL = 100.0
WORLD_GRID_COLOUR = (0, 210, 255)
CAMERA_GRID_COLOUR = (255, 145, 0)
WORLD_GRID_WIDTH = 4
CAMERA_GRID_WIDTH = 2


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


def world_camera_active(case):
    return case.get("world_camera") is not None


def world_camera_text(case):
    world = case["world_camera"]
    return (
        f"static tilted camera: tilt={world['tilt_deg']:g} deg, "
        f"height={world['height_mm']:g} mm"
    )


def perspective_camera_active(case):
    camera = case.get("perspective_camera")
    if camera is None:
        return False
    keys = ("tilt_x_deg", "tilt_y_deg")
    return any(float(camera.get(key, 0.0)) != 0.0 for key in keys)


def perspective_camera_text(case, t):
    camera = case["perspective_camera"]
    tilt_x, tilt_y = perspective_camera_state(camera, t)
    return (
        f"perspective camera: tilt_x={tilt_x:+.2f} deg, "
        f"tilt_y={tilt_y:+.2f} deg, height={camera['height_mm']:g} mm"
    )


def camera_grid_spacing_px(case):
    return max(
        1,
        int(round(
            CAMERA_GRID_MM_NOMINAL * case["config"]["pixels_per_cm"] / 10.0
        )),
    )


def grid_text(case):
    spacing_px = camera_grid_spacing_px(case)
    return (
        f"grids: world plane {WORLD_GRID_MM:g} mm (cyan, projected) | "
        f"camera plane {CAMERA_GRID_MM_NOMINAL:g} mm nominal = "
        f"{spacing_px} px (orange)"
    )




def _total_plane_to_image_matrix(case, time_s):
    matrix = np.asarray(
        gap_rotation_matrix(
            float(case["config"]["gap_angle_deg"]), case["image_size_px"]
        ),
        dtype=float,
    )
    pixels_per_cm = float(case["config"]["pixels_per_cm"])
    if world_camera_active(case):
        world = case["world_camera"]
        spec = WorldCameraSpec(
            tilt_deg=float(world["tilt_deg"]),
            height_mm=float(world["height_mm"]),
        )
        matrix = np.asarray(
            world_projection_matrix(
                spec, case["image_size_px"], pixels_per_cm
            ),
            dtype=float,
        ) @ matrix
    if case.get("perspective_camera") is not None:
        camera = case["perspective_camera"]
        spec = PerspectiveCameraSpec(
            tilt_x_deg=float(camera["tilt_x_deg"]),
            tilt_x_period_s=float(camera["tilt_x_period_s"]),
            tilt_y_deg=float(camera["tilt_y_deg"]),
            tilt_y_period_s=float(camera["tilt_y_period_s"]),
            height_mm=float(camera["height_mm"]),
        )
        matrix = np.asarray(
            perspective_projection_matrix(
                spec,
                time_s,
                case["image_size_px"],
                pixels_per_cm,
            ),
            dtype=float,
        ) @ matrix
    return np.asarray(
        camera_similarity_matrix(
            case["camera"], time_s, case["image_size_px"], pixels_per_cm
        ),
        dtype=float,
    ) @ matrix


def _plane_to_output_matrix(case, time_s, size):
    matrix = _total_plane_to_image_matrix(case, time_s)
    sx = size[0] / case["image_size_px"][0]
    sy = size[1] / case["image_size_px"][1]
    scale = np.array([[sx, 0.0, 0.0], [0.0, sy, 0.0], [0.0, 0.0, 1.0]])
    return scale @ matrix

def _map_point(matrix, x, y):
    point = matrix @ np.array([x, y, 1.0])
    return float(point[0] / point[2]), float(point[1] / point[2])


def _draw_world_grid(image, case, time_s):
    width, height = image.size
    matrix = _plane_to_output_matrix(case, time_s, (width, height))
    inverse = np.linalg.inv(matrix)
    corners = []
    for u, v in ((0, 0), (width, 0), (0, height), (width, height)):
        point = inverse @ np.array([u, v, 1.0])
        point /= point[2]
        corners.append(point[:2])
    xs = [p[0] for p in corners]
    ys = [p[1] for p in corners]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    spacing = WORLD_GRID_MM
    draw = ImageDraw.Draw(image)
    for k in range(math.floor(x0 / spacing), math.ceil(x1 / spacing) + 1):
        x = k * spacing
        a = _map_point(matrix, x, y0)
        b = _map_point(matrix, x, y1)
        draw.line([a, b], fill=WORLD_GRID_COLOUR, width=WORLD_GRID_WIDTH)
    for k in range(math.floor(y0 / spacing), math.ceil(y1 / spacing) + 1):
        y = k * spacing
        a = _map_point(matrix, x0, y)
        b = _map_point(matrix, x1, y)
        draw.line([a, b], fill=WORLD_GRID_COLOUR, width=WORLD_GRID_WIDTH)


def _draw_camera_grid(image, case):
    draw = ImageDraw.Draw(image)
    spacing = camera_grid_spacing_px(case)
    for x in range(spacing, image.width, spacing):
        draw.line(
            [(x, 0), (x, image.height)],
            fill=CAMERA_GRID_COLOUR,
            width=CAMERA_GRID_WIDTH,
        )
    for y in range(spacing, image.height, spacing):
        draw.line(
            [(0, y), (image.width, y)],
            fill=CAMERA_GRID_COLOUR,
            width=CAMERA_GRID_WIDTH,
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


def preview_size(case):
    """Return a preview size preserving the case aspect ratio."""
    width, height = case["image_size_px"]
    scale = min(1.0, 1920.0 / max(width, height))
    return (max(1, int(round(width * scale))),
            max(1, int(round(height * scale))))


def render_scene(case, sliding_mm, opening_mm, time_s, size=None,
                 include_markers=False, include_arrows=False,
                 include_base_hollow=False):
    """Render the synthetic scene at one frame in display coordinates.

    This is the single source of visual slab/gap/point/camera/projection
    geometry. The ideal plane scene is rendered on a generously padded work
    canvas, then sampled once through the composed plane-to-image homography
    (gap rotation + static/dynamic perspective projection + camera similarity), so every
    output pixel comes from the larger ideal picture without border gaps.
    """
    if size is None:
        size = preview_size(case)
    width, height = case["image_size_px"]
    scale_x = size[0] / width
    scale_y = size[1] / height
    pixels_per_mm = float(case["config"]["pixels_per_cm"]) / 10.0
    work_margin = 80

    max_radius = int(math.ceil(math.hypot(size[0] / 2, size[1] / 2))) + work_margin
    work_w = work_h = 2 * max_radius
    offset_x = max_radius - size[0] // 2
    offset_y = max_radius - size[1] // 2

    gap_center_y = height / 2.0
    top_base_edge = offset_y + int(round((gap_center_y - 8.0) * scale_y))
    ref_top_edge = offset_y + int(round((gap_center_y + 8.0) * scale_y))
    max_shift_y = int(math.ceil(
        case["opening_amplitude_mm"] * pixels_per_mm * scale_y
    )) + 2
    margin_x = int(math.ceil(
        case["sliding_amplitude_mm"] * pixels_per_mm * scale_x
    )) + 2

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
    opening_px = opening_mm * pixels_per_mm * scale_y
    sliding_px = sliding_mm * pixels_per_mm * scale_x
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
        move_px = pixels_per_mm
        for _name, bx0, by0 in case["mov_points"]:
            px, py = to_work(
                bx0 + sliding_mm * move_px,
                by0 - opening_mm * move_px,
            )
            r = 7
            draw.polygon(
                [(px, py - r), (px - r, py + r), (px + r, py + r)],
                fill=MOV_COLOUR + (255,),
                outline=(255, 255, 255, 255),
            )
        if include_arrows:
            for _name, bx0, by0 in case["mov_points"]:
                bx, by = to_work(bx0, by0)
                cx, cy = to_work(
                    bx0 + sliding_mm * pixels_per_mm,
                    by0 - opening_mm * pixels_per_mm,
                )
                draw.line(
                    [(bx, by), (cx, cy)], fill=ARROW_COLOUR + (255,), width=3
                )
                draw.ellipse(
                    (cx - 2, cy - 2, cx + 2, cy + 2),
                    fill=ARROW_COLOUR + (255,),
                )

    matrix = _plane_to_output_matrix(case, time_s, size)
    inverse = np.linalg.inv(matrix)
    corners = []
    for u, v in ((0, 0), (size[0], 0), (0, size[1]), (size[0], size[1])):
        point = inverse @ np.array([u, v, 1.0])
        point /= point[2]
        corners.append(point[:2])
    xs = [offset_x + x * scale_x for x, _y in corners]
    ys = [offset_y + y * scale_y for _x, y in corners]
    sx0 = max(0, int(math.floor(min(xs))) - 1)
    sy0 = max(0, int(math.floor(min(ys))) - 1)
    sx1 = min(work.width, int(math.ceil(max(xs))) + 1)
    sy1 = min(work.height, int(math.ceil(max(ys))) + 1)
    source = work.crop((sx0, sy0, sx1, sy1))
    to_crop = np.array([
        [scale_x, 0.0, offset_x - sx0],
        [0.0, scale_y, offset_y - sy0],
        [0.0, 0.0, 1.0],
    ])
    mapping = to_crop @ inverse
    mapping /= mapping[2, 2]
    if abs(mapping[2, 0]) < 1e-12 and abs(mapping[2, 1]) < 1e-12:
        image = source.transform(
            size,
            Image.Transform.AFFINE,
            (
                mapping[0, 0], mapping[0, 1], mapping[0, 2],
                mapping[1, 0], mapping[1, 1], mapping[1, 2],
            ),
            resample=Image.Resampling.BICUBIC,
            fillcolor=GAP_COLOUR,
        )
    else:
        image = source.transform(
            size,
            Image.Transform.PERSPECTIVE,
            (
                mapping[0, 0], mapping[0, 1], mapping[0, 2],
                mapping[1, 0], mapping[1, 1], mapping[1, 2],
                mapping[2, 0], mapping[2, 1],
            ),
            resample=Image.Resampling.BICUBIC,
            fillcolor=GAP_COLOUR,
        )
    if world_camera_active(case) or perspective_camera_active(case):
        # Draw the thicker projected world grid first so the camera grid
        # remains visible on top where the two overlap.
        _draw_world_grid(image, case, time_s)
        _draw_camera_grid(image, case)
    return image
