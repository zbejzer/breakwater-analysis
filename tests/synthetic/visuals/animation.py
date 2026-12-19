"""Animated preview.gif rendering for synthetic test cases."""
from pathlib import Path

from PIL import Image, ImageDraw

from tests.synthetic.visuals.scene import (
    camera_active,
    camera_text,
    grid_text,
    load_font,
    perspective_camera_active,
    perspective_camera_text,
    preview_size,
    render_scene,
    world_camera_active,
    world_camera_text,
)


def render_animation(case, output_path, size=None):
    """Save an animated GIF of the synthetic scene with live truth values."""
    if size is None:
        size = preview_size(case)
    truth = {row["frame"]: row for row in case["expected_movement"]}
    font = load_font(12 if size[0] < 900 else 14)
    small_font = load_font(9 if size[0] < 900 else 10)
    pixels_per_cm = float(case["config"]["pixels_per_cm"])
    active_camera = camera_active(case)
    active_world_camera = world_camera_active(case)
    active_perspective_camera = perspective_camera_active(case)
    distortion_active = (
        active_camera or active_world_camera or active_perspective_camera
    )

    # Fixed palette including exact grid/marker colours and a grayscale ramp
    # so grid overlays stay sharp and never collapse into gray GIF pixels.
    palette_colours = [
        (31, 95, 209), (214, 39, 40), (255, 217, 47), (255, 255, 255),
        (20, 20, 20), (24, 24, 24), (0, 210, 255), (255, 145, 0),
    ]
    palette_colours += [(value, value, value) for value in range(0, 256, 4)]
    flat = [channel for colour in palette_colours for channel in colour]
    flat += [0] * (768 - len(flat))
    palette = Image.new("P", (1, 1))
    palette.putpalette(flat)

    frames = []
    # 30 fps source, every third frame -> 10 fps GIF (60 frames over 6 s).
    for frame in range(1, case["frame_count"] + 1, 3):
        row = truth[frame]
        image = render_scene(
            case,
            row["sliding_mm"],
            row["opening_mm"],
            row["time_s"],
            size=size,
            include_markers=True,
            include_arrows=True,
            include_base_hollow=True,
        )
        draw = ImageDraw.Draw(image, "RGBA")

        header = (
            f"Synthetic simple | gap = {case['config']['gap_angle_deg']:g} deg | "
            f"1 px = {10.0 / pixels_per_cm:.3f} mm | t = {row['time_s']:4.2f} s | "
            f"opening = {row['opening_mm']:+5.2f} mm | "
            f"sliding = {row['sliding_mm']:+5.2f} mm"
        )
        header_height = 38 if distortion_active else 24
        draw.rectangle((0, 0, size[0], header_height), fill=(0, 0, 0, 175))
        draw.text((6, 3), header, fill=(255, 255, 255, 255), font=font)
        if active_camera:
            draw.text(
                (6, 20), camera_text(case, row["time_s"]),
                fill=(255, 217, 47, 255), font=small_font,
            )
        elif active_perspective_camera:
            draw.text(
                (6, 20),
                perspective_camera_text(case, row["time_s"])
                + " | "
                + grid_text(case),
                fill=(255, 217, 47, 255), font=small_font,
            )
        elif active_world_camera:
            draw.text(
                (6, 20), world_camera_text(case) + " | " + grid_text(case),
                fill=(255, 217, 47, 255), font=small_font,
            )
        draw.rectangle((0, size[1] - 20, size[0], size[1]),
                       fill=(0, 0, 0, 175))
        draw.text(
            (6, size[1] - 16),
            "hollow circle = t=0; yellow = true shift (on top); blue = ref_*; "
            "red = mov_*; slabs translate with opening/sliding",
            fill=(255, 255, 255, 230), font=small_font,
        )
        frames.append(image.quantize(palette=palette, dither=Image.Dither.NONE))

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    duration_ms = int(round(1000 * 3 / case["fps"]))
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
