"""Animated preview.gif rendering for synthetic test cases."""
from pathlib import Path

from PIL import Image, ImageDraw

from tests.synthetic.visuals.scene import (
    camera_active,
    camera_text,
    load_font,
    render_scene,
)


def render_animation(case, output_path, size=(1000, 800)):
    """Save an animated GIF of the synthetic scene with live truth values."""
    truth = {row["frame"]: row for row in case["expected_movement"]}
    font = load_font(14)
    small_font = load_font(10)
    active_camera = camera_active(case)

    # Build one fixed palette so GIF frames can be compared/compressed well.
    palette_seed = Image.new("RGB", (64, 64), (120, 120, 120))
    seed_draw = ImageDraw.Draw(palette_seed)
    swatches = [
        (31, 95, 209), (214, 39, 40), (255, 217, 47), (255, 255, 255),
        (20, 20, 20), (160, 160, 160), (124, 124, 124), (142, 142, 142),
    ]
    for index, colour in enumerate(swatches):
        seed_draw.rectangle((0, index * 8, 16, index * 8 + 7), fill=colour)
    palette = palette_seed.quantize(colors=64, method=Image.Quantize.MEDIANCUT)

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
            f"Synthetic simple case | gap = {case['config']['gap_angle_deg']:g} deg | "
            f"1 px = 1 mm | t = {row['time_s']:4.2f} s | "
            f"opening = {row['opening_mm']:+6.2f} mm | "
            f"sliding = {row['sliding_mm']:+5.2f} mm"
        )
        header_height = 42 if active_camera else 26
        draw.rectangle((0, 0, size[0], header_height), fill=(0, 0, 0, 175))
        draw.text((6, 5), header, fill=(255, 255, 255, 255), font=font)
        if active_camera:
            draw.text(
                (6, 23), camera_text(case, row["time_s"]),
                fill=(255, 217, 47, 255), font=small_font,
            )
        draw.rectangle((0, size[1] - 22, size[0], size[1]),
                       fill=(0, 0, 0, 175))
        draw.text(
            (6, size[1] - 17),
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
