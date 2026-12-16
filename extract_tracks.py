"""
Export the motion tracks of Blender projects to CSV files.

Usage:  python extract_tracks.py clip01.blend [clip02.blend ...]
Needs:  Blender (the "blender" command, or set the BLENDER environment
        variable to its path). No Python packages are needed.

For each .blend file this runs Blender in the background and writes
<name>_points.csv next to it (frame, time, track name, x and y in pixels,
y pointing down). The first movie clip of the project is used. Give the CSV
files to analyze_breakwater.py.

Track names should be ref_1 ... ref_8 and mov_1 ... mov_8.
"""
import csv
import os
import subprocess
import sys
import tempfile
from pathlib import Path

# Run inside Blender to export the tracks of the first movie clip
EXPORTER = '''
import csv
import sys

import bpy

# None = frame rate read from the clip
FPS = None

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
'''


def export_blend(blend):
    """Export the tracks of a .blend file to CSV by running Blender headless."""
    blender = os.environ.get("BLENDER", "blender")
    target = blend.with_name(blend.stem + "_points.csv")
    target.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "export_tracks.py"
        script.write_text(EXPORTER, encoding="utf-8")
        cmd = [blender, "-b", str(blend), "--python-exit-code", "1",
               "--python", str(script), "--", str(target)]
        print(f"Exporting tracks from {blend.name} with Blender...")
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
        except FileNotFoundError:
            sys.exit(f"Could not run '{blender}'. Add Blender to the PATH or "
                     "set the BLENDER environment variable to its path.")
    if result.returncode != 0 or not target.exists():
        tail = "\n".join((result.stdout + result.stderr).strip().splitlines()[-15:])
        sys.exit(f"Blender export failed for {blend.name}:\n{tail}")
    return target


def summarise(csv_path):
    """Print what was exported, so naming mistakes show up straight away."""
    frames, tracks = set(), {}
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            frames.add(int(row["frame"]))
            tracks[row["track"]] = tracks.get(row["track"], 0) + 1
    ref = [n for n in tracks if n.startswith("ref_")]
    mov = [n for n in tracks if n.startswith("mov_")]
    other = sorted(n for n in tracks if n not in ref + mov)
    if not frames:
        print("  WARNING: no tracked points were found in the file.")
        return
    print(f"  {len(ref)} ref_ tracks, {len(mov)} mov_ tracks, "
          f"frames {min(frames)} to {max(frames)}")
    if other:
        print(f"  Other tracks (ignored by the analysis): {', '.join(other)}")
    if len(ref) < 6 or len(mov) < 6:
        print("  WARNING: the analysis needs at least 6 ref_ and 6 mov_ tracks.")


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python extract_tracks.py clip01.blend [clip02.blend ...]")
    failed = []
    for arg in sys.argv[1:]:
        print(f"\n=== {arg} ===")
        path = Path(arg)
        try:
            if path.suffix.lower() != ".blend":
                sys.exit(f"Expected a .blend file, got {path.name}")
            if not path.exists():
                sys.exit(f"File not found: {path}")
            target = export_blend(path)
            print(f"Wrote {target}")
            summarise(target)
        except SystemExit as error:
            print(error.code if isinstance(error.code, str) else error)
            failed.append(arg)
    if failed:
        print("\nFailed: " + ", ".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
