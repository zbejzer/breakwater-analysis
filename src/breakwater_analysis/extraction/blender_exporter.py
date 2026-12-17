"""Export the motion tracks of the first movie clip to CSV.

Executed inside Blender in background mode:

    blender -b clip.blend --python blender_exporter.py -- out.csv

Writes one row per unmuted marker: frame, time, track name, x and y pixels
(y pointing down). This file must remain self-contained and only import from
the standard library and Blender's ``bpy`` module.
"""
import csv
import sys

import bpy

# None = frame rate read from the clip
FPS = None


def main():
    clip = bpy.data.movieclips[0]
    width, height = clip.size
    if width == 0 or height == 0:
        raise RuntimeError("Clip size is 0x0. Check that the video file exists.")
    render = bpy.context.scene.render
    fps = FPS or getattr(clip, "fps", 0) or render.fps / render.fps_base

    path = sys.argv[sys.argv.index("--") + 1]

    with open(path, "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(["frame", "time_s", "track", "x_px", "y_px"])
        for obj in clip.tracking.objects:
            for track in obj.tracks:
                for m in track.markers:
                    if not m.mute:
                        x = (m.co[0] + track.offset[0]) * width
                        y = (1.0 - m.co[1] - track.offset[1]) * height  # y down
                        out.writerow([m.frame, f"{(m.frame - 1) / fps:.6f}",
                                      track.name, f"{x:.4f}", f"{y:.4f}"])

    print(f"Exported {path} ({fps:g} fps)")


if __name__ == "__main__":
    main()
