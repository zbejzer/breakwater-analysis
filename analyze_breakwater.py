"""
Relative in-plane movement of two breakwater fragments.

Usage:  python analyze_breakwater.py clip01.blend [clip02.blend ...]
        python analyze_breakwater.py clip01_points.csv    (already exported)
Needs:  pip install numpy matplotlib, and Blender (the "blender" command,
        or set the BLENDER environment variable to its path)

For a .blend file the script first runs Blender in the background to export
the tracks to <name>_points.csv next to it, then analyses that file.

Track names (any number, at least 2 of each; 4 recommended):
    ref_*    points on the reference fragment
    mov_*    points on the moving fragment
    check_*  optional extra points on the reference fragment, to measure error

Every frame is mapped onto the "reference frame" (the first frame where all
ref_ and mov_ points are tracked) using the ref_ points. This cancels camera
shift, rotation and zoom, but not perspective tilt.

It also writes a .trk file into the results folder for a visual check:
open the video in Tracker, then File > Import > Tracker File.

The script asks for two values, both measured on the reference frame:
    pixels per cm  from the tape, at full video resolution
    gap angle      0 = horizontal, 90 = vertical, "/" = 45, "\\" = -45
"""
import colorsys
import csv
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

COLOR = "#2a78d6"
TRACKER = "org.opensourcephysics.cabrillo.tracker"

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


def load(path):
    tracks, times = {}, {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            frame = int(row["frame"])
            times[frame] = float(row["time_s"])
            # image position as a complex number: x + iy
            tracks.setdefault(row["track"], {})[frame] = complex(
                float(row["x_px"]), float(row["y_px"]))
    return tracks, times


def point_mass_xml(name, data, index):
    r, g, b = (int(255 * c) for c in
               colorsys.hsv_to_rgb((index * 0.618034) % 1.0, 0.9, 0.9))
    lines = [
        '        <property name="item" type="object">',
        f'        <object class="{TRACKER}.PointMass">',
        '            <property name="mass" type="double">1.0</property>',
        f'            <property name="name" type="string">{escape(name)}</property>',
        '            <property name="color" type="object">',
        '            <object class="java.awt.Color">',
        f'                <property name="red" type="int">{r}</property>',
        f'                <property name="green" type="int">{g}</property>',
        f'                <property name="blue" type="int">{b}</property>',
        '                <property name="alpha" type="int">255</property>',
        '            </object>',
        '            </property>',
        '            <property name="footprint" type="string">Footprint.Diamond</property>',
        '            <property name="visible" type="boolean">true</property>',
        '            <property name="trail" type="boolean">false</property>',
        '            <property name="framedata" type="array" '
        f'class="[L{TRACKER}.PointMass$FrameData;">',
    ]
    # Frames without a marker are simply left out
    for frame, (x, y) in sorted(data.items()):
        lines += [
            f'                <property name="[{frame}]" type="object">',
            f'                <object class="{TRACKER}.PointMass$FrameData">',
            f'                    <property name="x" type="double">{x:.6f}</property>',
            f'                    <property name="y" type="double">{y:.6f}</property>',
            '                </object>',
            '                </property>',
        ]
    lines += [
        '            </property>',
        '        </object>',
        '        </property>',
    ]
    return "\n".join(lines) + "\n"


def write_trk(path, tracks):
    """Raw tracked points as Tracker point masses, for a visual check."""
    with open(path, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write(f'<object class="{TRACKER}.TrackerPanel">\n')
        f.write('    <property name="tracks" type="collection" '
                'class="java.util.ArrayList">\n')
        for index, (name, points) in enumerate(sorted(tracks.items())):
            # Tracker counts video frames from 0, Blender from 1
            data = {frame - 1: (p.real, p.imag)
                    for frame, p in points.items() if frame >= 1}
            if data:
                f.write(point_mass_xml(name, data, index))
        f.write('    </property>\n</object>\n')


def spectrum(t, signal):
    """Amplitude spectrum; gaps are filled by linear interpolation."""
    dt = np.min(np.diff(t))
    grid = np.arange(t[0], t[-1] + dt / 2, dt)
    values = np.interp(grid, t, signal)
    values -= values.mean()
    window = np.hanning(len(grid))
    amplitude = 2 * np.abs(np.fft.rfft(values * window, 8 * len(grid))) / window.sum()
    return np.fft.rfftfreq(8 * len(grid), dt), amplitude


def ask(prompt, positive=False):
    """Read a number from the terminal; a decimal comma is accepted."""
    while True:
        try:
            value = float(input(prompt).strip().replace(",", "."))
        except ValueError:
            print("Please enter a number.")
            continue
        if np.isfinite(value) and (value > 0 or not positive):
            return value
        print("The value must be greater than zero.")


def analyze(source):
    if source.suffix.lower() == ".blend":
        source = export_blend(source)
    elif source.suffix.lower() != ".csv":
        sys.exit(f"Expected a .blend or .csv file, got {source.name}")
    if not source.exists():
        sys.exit(f"File not found: {source}")
    tracks, times = load(source)

    ref = sorted(n for n in tracks if n.startswith("ref"))
    mov = sorted(n for n in tracks if n.startswith("mov"))
    if len(ref) < 2 or len(mov) < 2:
        sys.exit(f"Need at least 2 ref_ and 2 mov_ tracks. Found: {sorted(tracks)}")

    complete = set.intersection(*(set(tracks[n]) for n in ref + mov))
    if not complete:
        sys.exit("No frame has all ref_ and mov_ points tracked.")
    base = min(complete)
    template = {n: tracks[n][base] for n in ref + mov}
    print(f"{source.name}: measure on frame {base} (Blender frame number)")
    pixels_per_cm = ask("Pixels per cm: ", positive=True)
    gap_angle = ask("Gap angle in degrees: ")
    mm_per_px = 10.0 / pixels_per_cm

    def fit(source_points, target_points, rigid):
        """Least-squares fit: target = a * source + b (|a| = 1 if rigid)."""
        sm, tm = source_points.mean(), target_points.mean()
        a = np.vdot(source_points - sm, target_points - tm)
        a /= abs(a) if rigid else np.sum(np.abs(source_points - sm) ** 2)
        return a, tm - a * sm

    # Gap axes in image coordinates (y points down)
    along_axis = np.exp(-1j * np.radians(gap_angle))
    ref_centre = np.mean([template[n] for n in ref])
    mov_centre = np.mean([template[n] for n in mov])
    across_axis = along_axis * 1j
    if (np.conj(across_axis) * (mov_centre - ref_centre)).real < 0:
        across_axis = -across_axis  # positive towards the moving fragment

    frames, shifts, angles = [], [], []
    errors = {n: [] for n in tracks}  # distance of each point from its fit
    check_positions = {n: [] for n in tracks if n.startswith("check")}

    for frame in sorted(times):
        r = [n for n in ref if frame in tracks[n]]
        m = [n for n in mov if frame in tracks[n]]
        if len(r) < 2 or len(m) < 2:
            continue

        # Remove camera movement
        a, b = fit(np.array([tracks[n][frame] for n in r]),
                   np.array([template[n] for n in r]), rigid=False)
        stable = {n: a * tracks[n][frame] + b
                  for n in tracks if frame in tracks[n]}

        # Shift and rotation of the moving fragment
        rot, off = fit(np.array([template[n] for n in m]),
                       np.array([stable[n] for n in m]), rigid=True)

        frames.append(frame)
        shifts.append((rot * mov_centre + off - mov_centre) * mm_per_px)
        angles.append(np.angle(rot))
        for n in r:
            errors[n].append(abs(stable[n] - template[n]) * mm_per_px)
        for n in m:
            errors[n].append(abs(stable[n] - rot * template[n] - off) * mm_per_px)
        for n in check_positions:
            if n in stable:
                check_positions[n].append(stable[n] * mm_per_px)

    if len(frames) < 10:
        sys.exit("Fewer than 10 usable frames.")
    t = np.array([times[f] for f in frames])
    shifts = np.array(shifts)
    along_abs = (np.conj(along_axis) * shifts).real
    across_abs = (np.conj(across_axis) * shifts).real
    along = along_abs - along_abs.mean()
    across = across_abs - across_abs.mean()
    total = np.hypot(along, across)  # distance from the average position
    angle = np.unwrap(angles)
    rotation = np.degrees(angle - angle.mean())  # positive = clockwise on screen

    out = source.parent / f"results_{source.stem}"
    out.mkdir(exist_ok=True)

    write_trk(out / f"{source.stem}.trk", tracks)

    # Per-frame table
    with open(out / "relative_movement.csv", "w", newline="",
              encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["frame", "time_s",
                    "sliding_from_first_mm", "opening_from_first_mm",
                    "sliding_from_mean_mm", "opening_from_mean_mm",
                    "total_from_mean_mm", "total_from_first_mm",
                    "rotation_from_mean_deg"])
        for i, frame in enumerate(frames):
            values = [along_abs[i], across_abs[i],
                      along[i], across[i], total[i],
                      np.hypot(along_abs[i], across_abs[i]), rotation[i]]
            w.writerow([frame, f"{t[i]:.4f}"] + [f"{v:.3f}" for v in values])

    # Break plotted lines where frames are missing
    gaps = np.where(np.diff(frames) > 1)[0] + 1

    def broken(x):
        return np.insert(x.astype(float), gaps, np.nan)

    panels = [("Gap opening (+) / closing (-)", across, "mm"),
              ("Sliding along the gap", along, "mm"),
              ("Relative rotation", rotation, "degrees"),
              ("Total distance from average position", total, "mm")]

    fig, axes = plt.subplots(4, 1, figsize=(11, 10), sharex=True)
    for ax, (title, values, unit) in zip(axes, panels):
        ax.plot(broken(t), broken(values), color=COLOR, linewidth=1.2)
        ax.set_title(title, loc="left")
        ax.set_ylabel(unit)
        ax.grid(alpha=0.25)
    axes[-1].set_xlabel("time (s)")
    fig.tight_layout()
    fig.savefig(out / "movement_vs_time.png", dpi=150)

    fig, ax = plt.subplots(figsize=(7, 7))
    ax.plot(broken(along), broken(across), color=COLOR, linewidth=0.8)
    ax.set_aspect("equal", adjustable="datalim")
    ax.set_xlabel("sliding (mm)")
    ax.set_ylabel("opening (mm)")
    ax.set_title("Path of the moving fragment (centre of its points)", loc="left")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out / "path.png", dpi=150)

    fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
    peaks = []
    for ax, (title, values, unit) in zip(axes, panels[:2]):
        freq, amp = spectrum(t, values)
        ax.plot(freq, amp, color=COLOR, linewidth=1.2)
        ax.set_title(f"Spectrum: {title}", loc="left")
        ax.set_ylabel("amplitude (mm)")
        ax.grid(alpha=0.25)
        peaks.append(freq[1:][np.argmax(amp[1:])])
    axes[-1].set_xlabel("frequency (Hz)")
    axes[-1].set_xlim(0, min(5, freq[-1]))
    fig.tight_layout()
    fig.savefig(out / "spectrum.png", dpi=150)

    lines = [f"Source: {source.name}",
             f"Pixels per cm: {pixels_per_cm:g}, gap angle: {gap_angle:g} deg",
             f"Reference frame: {base}",
             f"Frames used: {len(frames)}, duration: {t[-1] - t[0]:.1f} s"]
    for (title, values, unit), peak in zip(panels, peaks + [None]):
        line = (f"{title}: peak-to-peak {np.ptp(values):.2f} {unit}, "
                f"RMS {np.std(values):.2f} {unit}")
        if peak:
            line += f", dominant period {1 / peak:.1f} s"
        lines.append(line)

    positions = along + 1j * across
    span = max(np.abs(positions - p).max() for p in positions)
    lines.append(f"Total movement: max {total.max():.2f} mm from average, "
                 f"RMS {np.sqrt(np.mean(total ** 2)):.2f} mm, "
                 f"largest distance between any two positions {span:.2f} mm")

    # A much larger value than the others suggests a badly tracked point
    lines.append("Fit error per point (mm RMS):")
    for n in ref + mov:
        if errors[n]:
            lines.append(f"  {n}: {np.sqrt(np.mean(np.square(errors[n]))):.2f}")

    # Points that were not used in the correction and should not move
    for n, p in sorted(check_positions.items()):
        if p:
            p = np.array(p)
            error = np.sqrt(np.mean(np.abs(p - p.mean()) ** 2))
            lines.append(f"Measurement error at {n}: {error:.2f} mm RMS")

    summary = "\n".join(lines)
    (out / "summary.txt").write_text(summary + "\n", encoding="utf-8")
    print(summary)
    print(f"Results saved in {out}")


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python analyze_breakwater.py clip01.blend [clip02.blend ...]")
    failed = []
    for arg in sys.argv[1:]:
        print(f"\n=== {arg} ===")
        try:
            analyze(Path(arg))
        except SystemExit as error:
            print(error.code if isinstance(error.code, str) else error)
            failed.append(arg)
    if failed:
        print("\nFailed: " + ", ".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
