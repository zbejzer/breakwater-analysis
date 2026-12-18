"""Render a visual preview of the simple synthetic planar case.

Run from the project root with:
    uv run python tests/synthetic/preview.py

The generated CSV/config are written next to the preview image. This script
is for human verification only; pytest does not compare rendered images.
"""
import argparse
import math
import sys
from dataclasses import replace
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.fixtures.synthetic.angle_cases import ANGLE_CASES
from tests.fixtures.synthetic.camera_shake_case import CAMERA_SHAKE_CASES
from tests.fixtures.synthetic.simple_case import SIMPLE_CASE
from tests.synthetic.generator import camera_state, generate_case, write_case


def make_background(width, height):
    """Procedural concrete-like background with a horizontal dark gap."""
    rng = np.random.default_rng(1234)
    base = rng.normal(0.48, 0.11, (height, width))
    # Two slightly different slabs separated by a rough horizontal gap.
    base[:392] *= 0.93
    base[408:] *= 1.04
    base[392:408] = 0.08 + rng.normal(0, 0.015, (16, width))
    # A few coloured aggregate flecks.
    flecks_y = rng.integers(0, height, 900)
    flecks_x = rng.integers(0, width, 900)
    base[flecks_y, flecks_x] += rng.choice([-0.18, -0.12, 0.12, 0.2], 900)
    base = np.clip(base, 0.02, 0.92)
    return np.dstack([base, base, base])


def positions_by_frame(case):
    by_frame = {}
    for frame, _t, track, x, y in case["rows"]:
        by_frame.setdefault(frame, {})[track] = (x, y)
    return by_frame


def _draw_points(ax, positions, case, colour_ref="#1f5fd1", colour_mov="#d62728",
                 alpha=1.0, empty=False, labels=False):
    ref_xy = [positions[name] for name, _x, _y in case["ref_points"]]
    mov_xy = [positions[name] for name, _x, _y in case["mov_points"]]
    if empty:
        ax.scatter([p[0] for p in ref_xy], [p[1] for p in ref_xy],
                   facecolors="none", edgecolors=colour_ref, marker="o", s=70,
                   linewidths=1.3, alpha=alpha)
        ax.scatter([p[0] for p in mov_xy], [p[1] for p in mov_xy],
                   facecolors="none", edgecolors=colour_mov, marker="^", s=85,
                   linewidths=1.3, alpha=alpha)
    else:
        ax.scatter([p[0] for p in ref_xy], [p[1] for p in ref_xy],
                   c=colour_ref, marker="o", s=55, alpha=alpha,
                   label="ref_*" if labels else None)
        ax.scatter([p[0] for p in mov_xy], [p[1] for p in mov_xy],
                   c=colour_mov, marker="^", s=65, alpha=alpha,
                   label="mov_*" if labels else None)


def _style_scene(ax, case, title):
    width, height = case["image_size_px"]
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.set_aspect("equal")
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_xlabel("x (px = mm)")
    ax.set_ylabel("y (px = mm)")
    ax.tick_params(labelsize=8)


def _camera_active(case):
    camera = case.get("camera", {})
    keys = (
        "translation_x_mm", "translation_y_mm", "rotation_deg", "zoom"
    )
    return any(float(camera.get(key, 0.0)) != 0.0 for key in keys)


def _camera_text(case, t):
    tx, ty, zoom_scale, rotation_deg = camera_state(case["camera"], t)
    return (
        f"camera: tx={tx:+.2f} mm, ty={ty:+.2f} mm, "
        f"rot={rotation_deg:+.2f} deg, zoom={zoom_scale:.4f}x"
    )


def _apply_camera_to_image(image, case, t):
    """Apply the case's similarity camera motion around the image centre."""
    if not _camera_active(case):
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
        fillcolor=(24, 24, 24),
    )


def _rotated_slab_background(case, sliding_mm=0.0, opening_mm=0.0,
                             size=(1000, 800), time_s=0.0):
    """Render the synthetic slab/gap background at an arbitrary gap angle."""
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

    top_texture = _slab_texture(
        work_w + 2 * margin_x,
        top_base_edge + max_shift_y,
        124,
        seed=1234,
        large_flecks=4,
    )
    bottom_texture = _slab_texture(
        work_w, work_h - ref_top_edge, 142, seed=4321, large_flecks=4
    )

    work = Image.new("RGB", (work_w, work_h), (24, 24, 24))
    work.paste(bottom_texture, (0, ref_top_edge))
    opening_px = opening_mm * scale_y
    sliding_px = sliding_mm * scale_x
    paste_y = top_base_edge - int(round(opening_px)) - top_texture.height
    paste_x = -margin_x + int(round(sliding_px))
    work.paste(top_texture, (paste_x, paste_y))

    if gap_angle:
        work = work.rotate(
            gap_angle, resample=Image.Resampling.BICUBIC, center=center
        )
    image = work.crop(
        (offset_x, offset_y, offset_x + size[0], offset_y + size[1])
    )
    image = _apply_camera_to_image(image, case, time_s)
    return np.asarray(image)


def _raw_apparent_motion(case, by_frame):
    """Uncorrected apparent moving-fragment motion in the base gap axes (mm)."""
    frames = sorted(by_frame)
    base = by_frame[1]
    def mean_complex(points, names):
        values = [complex(points[name][0], points[name][1]) for name in names]
        return sum(values) / len(values)

    ref_names = [name for name, _x, _y in case["ref_points"]]
    mov_names = [name for name, _x, _y in case["mov_points"]]
    ref_base = mean_complex(base, ref_names)
    mov_base = mean_complex(base, mov_names)
    theta = math.radians(case["config"]["gap_angle_deg"])
    along = complex(math.cos(theta), -math.sin(theta))
    across = along * 1j
    if ((across.conjugate() * (mov_base - ref_base)).real) < 0:
        across = -across
    mm_per_px = 10.0 / case["config"]["pixels_per_cm"]
    raw_sliding, raw_opening = [], []
    for frame in frames:
        pos = by_frame[frame]
        mov_cur = mean_complex(pos, mov_names)
        disp = (mov_cur - mov_base) * mm_per_px
        raw_sliding.append((along.conjugate() * disp).real)
        raw_opening.append((across.conjugate() * disp).real)
    mean_sliding = sum(raw_sliding) / len(raw_sliding)
    mean_opening = sum(raw_opening) / len(raw_opening)
    raw_sliding = [v - mean_sliding for v in raw_sliding]
    raw_opening = [v - mean_opening for v in raw_opening]
    raw_total = [math.hypot(a, b) for a, b in zip(raw_sliding, raw_opening)]
    times = [case["expected_movement"][frame - 1]["time_s"] for frame in frames]
    return times, raw_sliding, raw_opening, raw_total


def _plot_motion(ax, times, opening, sliding, total, title):
    ax.plot(times, opening, label="opening", color="#d62728")
    ax.plot(times, sliding, label="sliding", color="#1f5fd1")
    ax.plot(times, total, label="total", color="#444444", linewidth=1.1)
    ax.axvline(0.5, color="0.5", linestyle="--", linewidth=0.9)
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_xlabel("time (s)")
    ax.set_ylabel("mm")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8, ncol=3)


def _plot_path(ax, sliding, opening, title, colour="#6a3d9a", shared=False):
    ax.plot(sliding, opening, color=colour, linewidth=1.2)
    ax.scatter([sliding[1]], [opening[1]], color=colour, s=30, zorder=3)
    ax.annotate("t=0", (sliding[1], opening[1]), xytext=(6, 6),
                textcoords="offset points", fontsize=8)
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_xlabel("sliding (mm)")
    ax.set_ylabel("opening (mm)")
    ax.grid(alpha=0.25)
    ax.set_aspect("equal", adjustable="box" if shared else "datalim")


def render_preview(case, output_path):
    """Save an annotated visual preview and return its path."""
    by_frame = positions_by_frame(case)
    base = by_frame[1]  # t=0 -> all points at their rotated base positions
    truth = {row["frame"]: row for row in case["expected_movement"]}
    zoom_frame = 1 + round(0.5 * case["fps"])  # t = 0.5 s
    camera_active = _camera_active(case)
    # With camera shake, show the full scene at the same displaced time as the
    # zoom panel so the camera transform is visible in the static preview too.
    show_frame = zoom_frame if camera_active else 1
    zoom_name = "mov_3"
    width, height = case["image_size_px"]
    gap_angle = float(case["config"]["gap_angle_deg"])

    scene_truth = truth[show_frame]
    background_scene = _rotated_slab_background(
        case,
        sliding_mm=scene_truth["sliding_mm"],
        opening_mm=scene_truth["opening_mm"],
        time_s=scene_truth["time_s"],
    )
    background_zoom = background_scene if show_frame == zoom_frame else _rotated_slab_background(
        case,
        sliding_mm=truth[zoom_frame]["sliding_mm"],
        opening_mm=truth[zoom_frame]["opening_mm"],
        time_s=truth[zoom_frame]["time_s"],
    )

    if camera_active:
        fig = plt.figure(figsize=(14, 15), dpi=130)
        gs = fig.add_gridspec(3, 2, hspace=0.32, wspace=0.18)
        ax1 = fig.add_subplot(gs[0, 0])
        ax2 = fig.add_subplot(gs[0, 1])
        ax3 = fig.add_subplot(gs[1, 0])
        ax3_raw = fig.add_subplot(gs[1, 1], sharex=ax3, sharey=ax3)
        ax4_truth = fig.add_subplot(gs[2, 0])
        ax4_raw = fig.add_subplot(gs[2, 1], sharex=ax4_truth, sharey=ax4_truth)
    else:
        fig = plt.figure(figsize=(14, 10), dpi=130)
        gs = fig.add_gridspec(2, 2, hspace=0.28, wspace=0.18)
        ax1 = fig.add_subplot(gs[0, 0])
        ax2 = fig.add_subplot(gs[0, 1])
        ax3 = fig.add_subplot(gs[1, 0])
        ax4_truth = fig.add_subplot(gs[1, 1])

    # Panel: full scene (t=0 normally; t=0.5 s when camera shake is active).
    ax1.imshow(background_scene, extent=(0, width, height, 0))
    _draw_points(ax1, by_frame[show_frame], case, labels=True)
    scene_title = (
        f"Synthetic scene at t = {scene_truth['time_s']:.1f} s "
        f"(gap_angle = {gap_angle:g} deg"
        + (", similarity camera shake)" if camera_active else ")")
    )
    _style_scene(ax1, case, scene_title)
    ax1.legend(loc="lower right", fontsize=8, framealpha=0.85)
    if camera_active:
        ax1.text(
            0.02, 0.98, _camera_text(case, scene_truth["time_s"]),
            transform=ax1.transAxes, va="top", fontsize=8,
            bbox=dict(facecolor="white", alpha=0.8, edgecolor="none", pad=2),
        )

    # Panel: zoom on one moving point at maximum opening.
    ax2.imshow(background_zoom, extent=(0, width, height, 0))
    _draw_points(ax2, base, case, alpha=0.55, empty=True)
    _draw_points(ax2, by_frame[zoom_frame], case, alpha=1.0)
    for name, _x, _y in case["mov_points"]:
        if name != zoom_name:
            continue
        x0, y0 = base[name]
        x1, y1 = by_frame[zoom_frame][name]
        ax2.annotate("", xy=(x1, y1), xytext=(x0, y0),
                     arrowprops=dict(arrowstyle="-|>", color="#ffd92f",
                                     lw=2.5, shrinkA=0, shrinkB=0,
                                     mutation_scale=13))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zoom_title = (
        f"Zoom on {zoom_name} at t = 0.5 s: "
        f"opening={truth[zoom_frame]['opening_mm']:.1f} mm, "
        f"sliding={truth[zoom_frame]['sliding_mm']:.1f} mm"
    )
    _style_scene(ax2, case, zoom_title)
    ax2.set_xlim(cx - 90, cx + 90)
    ax2.set_ylim(cy + 75, cy - 75)
    zoom_note = "hollow = t=0; filled = t=0.5; yellow arrow = true image shift"
    if camera_active:
        zoom_note += " (includes camera)"
    ax2.text(
        0.02, 0.04, zoom_note,
        transform=ax2.transAxes, fontsize=8,
        bbox=dict(facecolor="white", alpha=0.8, edgecolor="none", pad=2),
    )

    times = [row["time_s"] for row in case["expected_movement"]]
    opening = [row["opening_mm"] for row in case["expected_movement"]]
    sliding = [row["sliding_mm"] for row in case["expected_movement"]]
    total = [row["total_mm"] for row in case["expected_movement"]]

    _plot_motion(ax3, times, opening, sliding, total,
                 "Known synthetic motion (truth, relative to mean)")
    _plot_path(ax4_truth, sliding, opening,
               "Known synthetic path (truth)", shared=camera_active)

    if camera_active:
        raw_times, raw_sliding, raw_opening, raw_total = _raw_apparent_motion(
            case, by_frame
        )
        _plot_motion(
            ax3_raw, raw_times, raw_opening, raw_sliding, raw_total,
            "Uncorrected raw apparent motion (includes camera shake)",
        )
        _plot_path(
            ax4_raw, raw_sliding, raw_opening,
            "Raw apparent path (includes camera shake)", shared=True,
        )

    camera_note = (
        "; similarity camera shake (see animation for live values)"
        if camera_active
        else "; stationary camera"
    )
    fig.suptitle(
        "Synthetic simple case: 1 px = 1 mm "
        f"(pixels_per_cm = {case['config']['pixels_per_cm']:g}), "
        f"gap_angle = {case['config']['gap_angle_deg']:g} deg"
        f"{camera_note}, "
        f"{case['frame_count']} frames at {case['fps']} fps, no noise/dropouts\n"
        f"opening amplitude = {case['opening_amplitude_mm']:g} mm "
        f"(period {case['opening_period_s']:g} s), "
        f"sliding amplitude = {case['sliding_amplitude_mm']:g} mm "
        f"(period {case['sliding_period_s']:g} s)",
        fontsize=11, x=0.01, ha="left",
    )
    fig.subplots_adjust(top=0.90 if camera_active else 0.88)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=130)
    plt.close(fig)
    return output_path

def _load_font(size):
    try:
        return ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size
        )
    except OSError:
        return ImageFont.load_default()


def _slab_texture(width, height, tone, seed, large_flecks=0):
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


def render_animation(case, output_path, animation_fps=10, size=(1000, 800)):
    """Save an animated GIF of the synthetic scene with live truth values."""
    width, height = case["image_size_px"]
    scale_x = size[0] / width
    scale_y = size[1] / height
    gap_angle = float(case["config"]["gap_angle_deg"])

    # Render the unrotated local scene on a canvas large enough that rotating
    # it by any gap angle still covers the full output crop.
    max_radius = int(math.ceil(math.hypot(size[0] / 2, size[1] / 2))) + 10
    work_w = work_h = 2 * max_radius
    offset_x = max_radius - size[0] // 2
    offset_y = max_radius - size[1] // 2
    center = (max_radius, max_radius)

    top_base_edge = offset_y + int(round(392 * scale_y))
    ref_top_edge = offset_y + int(round(408 * scale_y))
    max_shift_y = int(math.ceil(case["opening_amplitude_mm"] * scale_y)) + 2
    margin_x = int(math.ceil(case["sliding_amplitude_mm"] * scale_x)) + 2

    top_texture = _slab_texture(
        work_w + 2 * margin_x,
        top_base_edge + max_shift_y,
        124,
        seed=1234,
        large_flecks=4,
    )
    bottom_texture = _slab_texture(
        work_w, work_h - ref_top_edge, 142, seed=4321, large_flecks=4
    )

    base = {
        **{name: (x, y) for name, x, y in case["ref_points"]},
        **{name: (x, y) for name, x, y in case["mov_points"]},
    }
    truth = {row["frame"]: row for row in case["expected_movement"]}
    font = _load_font(14)
    small_font = _load_font(10)

    palette_seed = Image.new("RGB", (64, 64), (120, 120, 120))
    seed_draw = ImageDraw.Draw(palette_seed)
    swatches = [
        (31, 95, 209), (214, 39, 40), (255, 217, 47), (255, 255, 255),
        (20, 20, 20), (160, 160, 160), (124, 124, 124), (142, 142, 142),
    ]
    for index, colour in enumerate(swatches):
        seed_draw.rectangle((0, index * 8, 16, index * 8 + 7), fill=colour)
    palette = palette_seed.quantize(colors=64, method=Image.Quantize.MEDIANCUT)

    def to_work(x, y):
        return int(round(offset_x + x * scale_x)), int(round(offset_y + y * scale_y))

    frames = []
    # 30 fps source, every third frame -> 10 fps GIF (60 frames over 6 s).
    for frame in range(1, case["frame_count"] + 1, 3):
        row = truth[frame]
        sliding_mm = row["sliding_mm"]
        opening_mm = row["opening_mm"]

        work = Image.new("RGB", (work_w, work_h), (24, 24, 24))
        work.paste(bottom_texture, (0, ref_top_edge))

        # The upper slab translates by exactly the same known displacement as
        # the moving points: sliding along the gap and opening across it.
        opening_px = opening_mm * scale_y
        sliding_px = sliding_mm * scale_x
        paste_y = top_base_edge - int(round(opening_px)) - top_texture.height
        paste_x = -margin_x + int(round(sliding_px))
        work.paste(top_texture, (paste_x, paste_y))

        draw = ImageDraw.Draw(work, "RGBA")

        # Faint base outlines for moving points.
        for name, _x, _y in case["mov_points"]:
            bx, by = to_work(*base[name])
            draw.ellipse((bx - 5, by - 5, bx + 5, by + 5),
                         outline=(255, 255, 255, 130), width=1)

        # Reference points: blue circles (static in local scene).
        for name, _x, _y in case["ref_points"]:
            x, y = to_work(*base[name])
            r = 5
            draw.ellipse((x - r, y - r, x + r, y + r),
                         fill=(31, 95, 209, 255), outline=(255, 255, 255, 255))

        # Moving points: red triangles translated by true sliding/opening.
        for name, bx0, by0 in case["mov_points"]:
            x, y = to_work(bx0 + sliding_mm, by0 - opening_mm)
            r = 7
            draw.polygon(
                [(x, y - r), (x - r, y + r), (x + r, y + r)],
                fill=(214, 39, 40, 255), outline=(255, 255, 255, 255),
            )

        # True displacement arrows on top of all markers.
        for name, bx0, by0 in case["mov_points"]:
            bx, by = to_work(bx0, by0)
            cx, cy = to_work(bx0 + sliding_mm, by0 - opening_mm)
            draw.line([(bx, by), (cx, cy)], fill=(255, 217, 47, 255), width=3)
            draw.ellipse((cx - 2, cy - 2, cx + 2, cy + 2),
                         fill=(255, 217, 47, 255))

        # Rotate the local scene by gap_angle_deg and crop to output size.
        if gap_angle:
            work = work.rotate(
                gap_angle,
                resample=Image.Resampling.BICUBIC,
                center=center,
            )
        left = offset_x
        top = offset_y
        image = work.crop((left, top, left + size[0], top + size[1]))
        image = _apply_camera_to_image(image, case, row["time_s"])
        draw = ImageDraw.Draw(image, "RGBA")

        header = (
            f"Synthetic simple case | gap = {gap_angle:g} deg | 1 px = 1 mm | "
            f"t = {row['time_s']:4.2f} s | "
            f"opening = {opening_mm:+6.2f} mm | sliding = {sliding_mm:+5.2f} mm"
        )
        header_height = 42 if _camera_active(case) else 26
        draw.rectangle((0, 0, size[0], header_height), fill=(0, 0, 0, 175))
        draw.text((6, 5), header, fill=(255, 255, 255, 255), font=font)
        if _camera_active(case):
            draw.text(
                (6, 23), _camera_text(case, row["time_s"]),
                fill=(255, 217, 47, 255), font=small_font,
            )
        draw.rectangle((0, size[1] - 22, size[0], size[1]),
                       fill=(0, 0, 0, 175))
        draw.text((6, size[1] - 17),
                  "hollow circle = t=0; yellow = true shift (on top); blue = ref_*; red = mov_*; slabs translate with opening/sliding",
                  fill=(255, 255, 255, 230), font=small_font)

        frames.append(image.quantize(palette=palette, dither=Image.Dither.NONE))

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    duration_ms = int(round(1000 * 3 / 30))  # source frames stepped by 3
    frames[0].save(
        output_path,
        save_all=True,
        append_images=frames[1:],
        duration=duration_ms,
        loop=0,
        optimize=True,
        disposal=1,
    )
    return output_path

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="output directory (default: build/tests/synthetic/angles/angle_<deg>)",
    )
    parser.add_argument(
        "--gap-angle",
        type=float,
        default=0.0,
        help="gap angle in degrees for a single generated case (default: 0)",
    )
    parser.add_argument(
        "--variants",
        action="store_true",
        help="generate the standard gap-angle variants under build/tests/synthetic/angles",
    )
    parser.add_argument(
        "--variants-out",
        type=Path,
        default=ROOT / "build" / "tests" / "synthetic" / "angles",
        help="output root for --variants",
    )
    parser.add_argument(
        "--camera-shake",
        action="store_true",
        help="generate similarity camera-shake cases under build/tests/synthetic/camera_shake",
    )
    parser.add_argument(
        "--camera-shake-out",
        type=Path,
        default=ROOT / "build" / "tests" / "synthetic" / "camera_shake",
        help="output root for --camera-shake",
    )
    args = parser.parse_args()
    if args.camera_shake:
        for spec in CAMERA_SHAKE_CASES:
            case = generate_case(spec)
            outdir = args.camera_shake_out / spec.name
            outdir.mkdir(parents=True, exist_ok=True)
            csv_path = outdir / "synthetic_points.csv"
            config_path = outdir / "synthetic_config.json"
            write_case(case, csv_path, config_path)
            preview_path = render_preview(case, outdir / "preview.png")
            animation_path = render_animation(case, outdir / "preview.gif")
            print(f"Wrote {csv_path}")
            print(f"Wrote {config_path}")
            print(f"Wrote {preview_path}")
            print(f"Wrote {animation_path}")
        return
    if args.variants:
        for spec in ANGLE_CASES:
            case = generate_case(spec)
            angle_text = f"{spec.gap_angle_deg:g}"
            outdir = args.variants_out / f"angle_{angle_text}"
            outdir.mkdir(parents=True, exist_ok=True)
            csv_path = outdir / "synthetic_points.csv"
            config_path = outdir / "synthetic_config.json"
            write_case(case, csv_path, config_path)
            preview_path = render_preview(case, outdir / "preview.png")
            animation_path = render_animation(case, outdir / "preview.gif")
            print(f"Wrote {csv_path}")
            print(f"Wrote {config_path}")
            print(f"Wrote {preview_path}")
            print(f"Wrote {animation_path}")
        return

    if args.gap_angle == 0:
        spec = SIMPLE_CASE
    else:
        spec = replace(
            SIMPLE_CASE,
            name=f"synthetic_simple_angle_{args.gap_angle:g}",
            gap_angle_deg=float(args.gap_angle),
        )
    case = generate_case(spec)
    outdir = args.out
    if outdir is None:
        outdir = (
            ROOT / "build" / "tests" / "synthetic" / "angles"
            / f"angle_{args.gap_angle:g}"
        )
    outdir.mkdir(parents=True, exist_ok=True)
    csv_path = outdir / "synthetic_points.csv"
    config_path = outdir / "synthetic_config.json"
    write_case(case, csv_path, config_path)
    print(f"Wrote {csv_path}")
    print(f"Wrote {config_path}")
    preview_path = render_preview(case, outdir / "preview.png")
    print(f"Wrote {preview_path}")
    animation_path = render_animation(case, outdir / "preview.gif")
    print(f"Wrote {animation_path}")


if __name__ == "__main__":
    main()
