r"""
Relative in-plane movement of two breakwater fragments, from hand-held video.

Usage:  analyze-breakwater clip01_points.csv [clip02_points.csv ...]
        (the CSV files are made from the .blend files by extract-tracks)
Options:
        --method homography|similarity   camera correction (default: homography)
        --exclude ref_3,mov_2            also ignore these points
        --keep-all                       never exclude a point automatically
Install: uv tool install .   (provides numpy and matplotlib)

Tracks (names must start like this, numbered freely):
    ref_1 ... ref_8   points on the reference fragment (at least 6)
    mov_1 ... mov_8   points on the moving fragment (at least 6)

How it works
  1. On every frame the ref_ points are mapped back onto where they were in the
     reference frame. A homography is the exact mapping between two views of a
     flat surface, so it also cancels the perspective change caused by tilting
     the phone. ("similarity" only cancels shift, rotation and zoom.)
  2. The same mapping is applied to the mov_ points. Then a rigid movement
     (shift and rotation) of the moving fragment is fitted to them. Points that
     jitter less get more weight.
  3. Points that clearly disagree with the others are left out automatically,
     and the report says which. How well the correction works is measured by
     predicting reference points that were not used in the fit.
  4. Everything is reported relative to the average position.

A frame is only used if all (remaining) ref_ points and at least 6 mov_ points
are tracked on it. Frames that fail this are left out, never guessed.

The script asks for two values, both measured on the reference frame:
    pixels per cm  from the tape, at full video resolution
    gap angle      0 = horizontal, 90 = vertical, "/" = 45, "\" = -45

A .trk file with the raw tracked points is written into the results folder for
a visual check: open the video in Tracker, then File > Import > Tracker File.
"""
import argparse
import colorsys
import csv
import re
import sys
import warnings
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# ---- Settings (rarely need changing) ---------------------------------------
MIN_MOV_POINTS = 6       # moving points needed on a frame (and kept in total)
MIN_REF_POINTS = 6       # reference points to keep (homography needs several)
MAX_EXCLUDED = 2         # at most this many automatic exclusions per fragment
EXCLUDE_RATIO = 1.3      # exclude a point if leaving it out makes the others
EXCLUDE_MIN_PX = 0.5     # fit this much better (and they misfit by >= 0.5 px)
MAX_WEIGHT_RATIO = 10.0  # the best moving point counts at most 10x the worst

COLOR = "#2a78d6"
TRACKER = "org.opensourcephysics.cabrillo.tracker"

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

# ---- Geometry and statistics -----------------------------------------------
# Image positions are complex numbers x + iy (y points down). NaN = not tracked.
NAN = complex(np.nan, np.nan)


def natural(name):
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", name)]


def rms(e):
    e = e[np.isfinite(e)]
    return float(np.sqrt(np.mean(np.abs(e) ** 2))) if len(e) else np.nan


def rms_dev(e):
    """RMS distance from the average (the average position is the zero)."""
    e = e[np.isfinite(e)]
    return rms(e - e.mean()) if len(e) else np.nan


def fit_similarity(src, dst):
    """Shift, rotation and zoom: dst = a * src + b."""
    sm, dm = src.mean(), dst.mean()
    a = np.vdot(src - sm, dst - dm) / np.sum(np.abs(src - sm) ** 2)
    return lambda z: a * (z - sm) + dm


def _normalise(z):
    c = z.mean()
    s = np.sqrt(2) / np.mean(np.abs(z - c))
    T = np.array([[s, 0, -s * c.real], [0, s, -s * c.imag], [0, 0, 1]])
    return T, s * (z - c)


def fit_homography(src, dst):
    """Exact mapping between two views of a flat surface (normalised DLT)."""
    Ts, s = _normalise(src)
    Td, d = _normalise(dst)
    one = np.ones(len(s))
    rows = np.stack([s.real, s.imag, one], axis=1)
    A = np.zeros((2 * len(s), 9))
    A[0::2, 0:3] = rows
    A[0::2, 6:9] = -d.real[:, None] * rows
    A[1::2, 3:6] = rows
    A[1::2, 6:9] = -d.imag[:, None] * rows
    H = np.linalg.inv(Td) @ np.linalg.svd(A)[2][-1].reshape(3, 3) @ Ts

    def apply(z):
        with np.errstate(all="ignore"):
            p = H @ np.stack([z.real, z.imag, np.ones(len(z))])
            return (p[0] + 1j * p[1]) / p[2]
    return apply


def fit_rigid(src, dst, w):
    """Weighted shift and rotation: dst = a * src + b, |a| = 1."""
    w = w / w.sum()
    sm, dm = np.sum(w * src), np.sum(w * dst)
    a = np.sum(w * np.conj(src - sm) * (dst - dm))
    a /= abs(a)
    return a, dm - a * sm


def camera_correction(P, ref_rows, tmpl_ref, fit, ok):
    """Map every frame's points into the reference frame's picture plane."""
    S = np.full(P.shape, NAN)
    for i in np.flatnonzero(ok):
        S[:, i] = fit(P[ref_rows, i], tmpl_ref)(P[:, i])
    return S


def leave_one_out(P_ref, tmpl_ref, fit, ok):
    """Error of predicting each reference point from all the others."""
    n = len(tmpl_ref)
    E = np.full(P_ref.shape, NAN)
    for i in np.flatnonzero(ok):
        for k in range(n):
            rest = [j for j in range(n) if j != k]
            predicted = fit(P_ref[rest, i], tmpl_ref[rest])(P_ref[k:k + 1, i])[0]
            E[k, i] = predicted - tmpl_ref[k]
    return E


def rigid_motion(S, tmpl, weights, need):
    """Per frame: rotation, shift and per-point residual of the moving points."""
    nf = S.shape[1]
    rot = np.full(nf, NAN)
    off = np.full(nf, NAN)
    res = np.full(S.shape, NAN)
    for i in range(nf):
        present = np.isfinite(S[:, i])
        if present.sum() < need:
            continue
        a, b = fit_rigid(tmpl[present], S[present, i], weights[present])
        rot[i], off[i] = a, b
        res[present, i] = S[present, i] - (a * tmpl[present] + b)
    return rot, off, res


def jitter_weights(S):
    """Weight of each moving point from how much its track jitters.

    The second difference over three frames removes smooth motion. What all
    points do together (the real vibration) is subtracted, leaving tracker
    noise. Returns (noise in px, weights adding up to 1).
    """
    d2 = S[:, 2:] - 2 * S[:, 1:-1] + S[:, :-2]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        common = np.nanmedian(d2.real, axis=0) + 1j * np.nanmedian(d2.imag, axis=0)
    d = d2 - common
    sigma = np.full(len(S), np.nan)
    for k in range(len(S)):
        v = np.concatenate([d[k].real, d[k].imag])
        v = v[np.isfinite(v)]
        if len(v) >= 100:
            sigma[k] = 1.4826 * np.median(np.abs(v - np.median(v))) / np.sqrt(6)
    if not np.all(np.isfinite(sigma)):
        return sigma, np.full(len(S), 1.0 / len(S))
    w = 1.0 / np.maximum(sigma, 0.02) ** 2
    w = np.maximum(w, w.max() / MAX_WEIGHT_RATIO)
    return sigma, w / w.sum()


def correction_misfit(P_rows, tmpl, fit, columns, dof):
    """Typical leftover error (px) of the reference points after the fit.

    Divided by the degrees of freedom still free, so that groups with
    different numbers of points can be compared.
    """
    total = 0.0
    for i in columns:
        total += np.sum(np.abs(fit(P_rows[:, i], tmpl)(P_rows[:, i]) - tmpl) ** 2)
    return np.sqrt(total / (len(columns) * (2 * len(tmpl) - dof)))


def rigid_misfit(S, tmpl):
    """Typical leftover error (px) of the moving points after the rigid fit."""
    rot, off, res = rigid_motion(S, tmpl, np.ones(len(tmpl)), MIN_MOV_POINTS)
    count = np.isfinite(res).sum(axis=0)
    fitted = count >= MIN_MOV_POINTS
    dof = np.sum(2 * count[fitted] - 3)
    if dof <= 0:
        return np.inf
    return np.sqrt(np.nansum(np.abs(res[:, fitted]) ** 2) / dof)


def pick_by_removal(group, misfit):
    """Point whose removal clearly improves the fit of the rest, if any.

    A bad point also pulls the fit towards itself and makes every other point
    look worse, so each point is judged by what happens when it is left out.
    Returns (name or None, misfit with all, misfit without that point).
    """
    base = misfit(group)
    after, name = min((misfit([g for g in group if g != n]), n) for n in group)
    if base >= EXCLUDE_MIN_PX and base / after >= EXCLUDE_RATIO:
        return name, base, after
    return None, base, after


def spectrum(t, signal):
    """Amplitude spectrum of the detrended signal; gaps are interpolated."""
    ok = np.isfinite(signal)
    t, signal = t[ok], signal[ok]
    dt = np.median(np.diff(t))
    grid = np.arange(t[0], t[-1] + dt / 2, dt)
    values = np.interp(grid, t, signal)
    values = values - np.polyval(np.polyfit(grid, values, 1), grid)
    window = np.hanning(len(grid))
    amplitude = 2 * np.abs(np.fft.rfft(values * window, 8 * len(grid))) / window.sum()
    return np.fft.rfftfreq(8 * len(grid), dt), amplitude


# ---- The analysis ----------------------------------------------------------
def analyze(source, options):
    if source.suffix.lower() == ".blend":
        sys.exit(f"{source.name} is a .blend file. Run extract_tracks.py on it "
                 "first and give this script the _points.csv it makes.")
    if source.suffix.lower() != ".csv":
        sys.exit(f"Expected a .csv file, got {source.name}")
    if not source.exists():
        sys.exit(f"File not found: {source}")
    tracks, times = load(source)

    # ---- Which points ------------------------------------------------------
    method = options.method
    fit = fit_homography if method == "homography" else fit_similarity
    need_ref = MIN_REF_POINTS if method == "homography" else 3

    manual = [n.strip() for n in options.exclude.split(",") if n.strip()]
    unknown = [n for n in manual if n not in tracks]
    if unknown:
        sys.exit(f"--exclude names not found in the file: {unknown}")
    ref = sorted((n for n in tracks if n.startswith("ref_") and n not in manual),
                 key=natural)
    mov = sorted((n for n in tracks if n.startswith("mov_") and n not in manual),
                 key=natural)
    if len(ref) < need_ref or len(mov) < MIN_MOV_POINTS:
        sys.exit(f"Found {len(ref)} ref_ and {len(mov)} mov_ tracks; need at least "
                 f"{need_ref} and {MIN_MOV_POINTS} (method: {method}). "
                 f"Tracks in the file: {sorted(tracks)}")
    ignored = sorted(n for n in tracks if n not in ref + mov + manual)

    complete = set.intersection(*(set(tracks[n]) for n in ref + mov))
    if not complete:
        shortest = sorted(ref + mov, key=lambda n: len(tracks[n]))[:3]
        sys.exit("No frame has all ref_ and mov_ points tracked at once. "
                 f"Points with the fewest frames: {shortest}")
    base = min(complete)
    print(f"{source.name}: measure on frame {base} (Blender frame number)")
    pixels_per_cm = ask("Pixels per cm: ", positive=True)
    gap_angle = ask("Gap angle in degrees: ")
    mm_per_px = 10.0 / pixels_per_cm

    # ---- Arrays: one column per frame, NaN where a point is not tracked -----
    f0 = min(times)
    nf = max(times) - f0 + 1
    frames = np.arange(f0, f0 + nf)
    t_known = np.full(nf, np.nan)
    for f, value in times.items():
        t_known[f - f0] = value
    good = np.isfinite(t_known)
    t_full = np.interp(frames, frames[good], t_known[good])

    names = ref + mov
    idx = {n: i for i, n in enumerate(names)}
    P = np.full((len(names), nf), NAN)
    for n in names:
        for f, p in tracks[n].items():
            P[idx[n], f - f0] = p
    tmpl = {n: tracks[n][base] for n in names}

    def rows(group):
        return [idx[n] for n in group]

    def template(group):
        return np.array([tmpl[n] for n in group])

    def all_present(group):
        return np.all(np.isfinite(P[rows(group)]), axis=0)

    # Gap axes in image coordinates; "across" is positive towards the moving side
    along_axis = np.exp(-1j * np.radians(gap_angle))
    across_axis = along_axis * 1j
    if (np.conj(across_axis) * (template(mov).mean() - template(ref).mean())).real < 0:
        across_axis = -across_axis

    excluded = {}  # name -> reason

    # ---- Reference points: automatic exclusion -----------------------------
    def ref_errors(active):
        """Error of each reference point predicted from the other active ones."""
        ok = all_present(active)
        if ok.sum() < 10:
            sys.exit(f"Fewer than 10 frames have all {len(active)} reference points "
                     "tracked. Retrack the point that is lost most often.")
        errors = {}
        E = leave_one_out(P[rows(active)], template(active), fit, ok)
        for k, n in enumerate(active):
            errors[n] = E[k]
        for n in ref:
            if n not in active:
                e = np.full(nf, NAN)
                for i in np.flatnonzero(ok & np.isfinite(P[idx[n]])):
                    e[i] = (fit(P[rows(active), i], template(active))(
                        P[idx[n]:idx[n] + 1, i])[0] - tmpl[n])
                errors[n] = e
        return errors, ok

    ref_active = list(ref)
    dof = 8 if method == "homography" else 4
    while True:
        ok = all_present(ref_active)
        if ok.sum() < 10:
            sys.exit(f"Fewer than 10 frames have all {len(ref_active)} reference points "
                     "tracked. Retrack the point that is lost most often.")
        columns = np.flatnonzero(ok)[::max(1, ok.sum() // 400)]  # enough, and quick
        worst = None
        if (not options.keep_all and len(ref_active) > need_ref
                and sum(n in excluded for n in ref) < MAX_EXCLUDED):
            worst, before, after = pick_by_removal(
                ref_active, lambda g: correction_misfit(
                    P[rows(g)], template(g), fit, columns, dof))
        if worst is None:
            break
        excluded[worst] = (f"without it the other reference points fit "
                           f"{before / after:.1f}x better "
                           f"({before * mm_per_px:.2f} to {after * mm_per_px:.2f} mm)")
        ref_active.remove(worst)
    ref_error, ok = ref_errors(ref_active)

    S = camera_correction(P, rows(ref_active), template(ref_active), fit, ok)

    # ---- Moving points: automatic exclusion --------------------------------
    mov_active = list(mov)
    while True:
        worst = None
        if (not options.keep_all and len(mov_active) > MIN_MOV_POINTS
                and sum(n in excluded for n in mov) < MAX_EXCLUDED):
            worst, before, after = pick_by_removal(
                mov_active, lambda g: rigid_misfit(S[rows(g)], template(g)))
        if worst is None:
            break
        excluded[worst] = (f"without it the other moving points fit "
                           f"{before / after:.1f}x better "
                           f"({before * mm_per_px:.2f} to {after * mm_per_px:.2f} mm)")
        mov_active.remove(worst)

    # ---- Final fit of the moving fragment, weighted by jitter --------------
    if not np.isfinite(rigid_motion(S[rows(mov_active)], template(mov_active),
                                    np.ones(len(mov_active)), MIN_MOV_POINTS)[0]).any():
        sys.exit(f"No frame has at least {MIN_MOV_POINTS} moving points and all "
                 "reference points tracked together.")
    sigma, weights = jitter_weights(S[rows(mov_active)])
    tm = template(mov_active)
    rot, off, res = rigid_motion(S[rows(mov_active)], tm, weights, MIN_MOV_POINTS)
    centre = np.sum(weights * tm)
    shift = rot * centre + off - centre  # movement of the centre, px
    used = np.isfinite(shift)
    if used.sum() < 10:
        sys.exit("Fewer than 10 usable frames.")

    mov_error = {}
    for k, n in enumerate(mov_active):
        mov_error[n] = res[k]
    for n in mov:
        if n not in mov_active:
            mov_error[n] = S[idx[n]] - (rot * tmpl[n] + off)

    # ---- Measurement uncertainty: hold out the reference points at the gap --
    n_hold = 2 if len(ref_active) >= need_ref + 2 else 1
    ref_c = template(ref_active).mean()
    toward_gap = (np.conj(across_axis) * (template(ref_active) - ref_c)).real
    held = [ref_active[k] for k in np.argsort(toward_gap)[::-1][:n_hold]]
    rest = [n for n in ref_active if n not in held]
    held_dev = {n: np.full(nf, NAN) for n in held}
    for i in np.flatnonzero(ok):
        predicted = fit(P[rows(rest), i], template(rest))(P[rows(held), i])
        for k, n in enumerate(held):
            held_dev[n][i] = predicted[k] - tmpl[n]
    hd = np.concatenate([(d - np.nanmean(d))[np.isfinite(d)] for d in held_dev.values()])
    unc_across = float(np.sqrt(np.mean((np.conj(across_axis) * hd).real ** 2))) * mm_per_px
    unc_along = float(np.sqrt(np.mean((np.conj(along_axis) * hd).real ** 2))) * mm_per_px
    unc_95 = float(np.percentile(np.abs(hd), 95)) * mm_per_px

    # ---- Results, relative to the average position --------------------------
    disp = shift * mm_per_px
    along_abs = (np.conj(along_axis) * disp).real
    across_abs = (np.conj(across_axis) * disp).real
    along = along_abs - np.nanmean(along_abs)
    across = across_abs - np.nanmean(across_abs)
    total = np.hypot(along, across)
    angle = np.full(nf, np.nan)
    angle[used] = np.unwrap(np.angle(rot[used]))
    rotation = np.degrees(angle - np.nanmean(angle))  # positive = clockwise on screen

    tu = t_full[used]
    duration = tu[-1] - tu[0]
    gap_lengths = np.diff(np.flatnonzero(used)) - 1
    longest_gap = gap_lengths.max() * float(np.median(np.diff(t_full))) if len(gap_lengths) else 0.0

    # ---- Files ---------------------------------------------------------------
    suffix = "" if method == "homography" else "_similarity"
    out = source.parent / f"results_{source.stem}{suffix}"
    out.mkdir(exist_ok=True)
    write_trk(out / f"{source.stem}.trk", tracks)

    with open(out / "relative_movement.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["frame", "time_s", "sliding_mm", "opening_mm", "total_mm",
                    "rotation_deg"])
        for i in np.flatnonzero(used):
            w.writerow([frames[i], f"{t_full[i]:.4f}", f"{along[i]:.3f}",
                        f"{across[i]:.3f}", f"{total[i]:.3f}", f"{rotation[i]:.3f}"])

    point_rows = []
    for n in ref + mov:
        is_ref = n.startswith("ref_")
        e = ref_error[n] if is_ref else mov_error[n]
        score = (rms_dev(e) if is_ref else rms(e)) * mm_per_px
        k = mov_active.index(n) if n in mov_active else None
        point_rows.append({
            "point": n, "group": "reference" if is_ref else "moving",
            "error_mm": score,
            "jitter_px": sigma[k] if k is not None else np.nan,
            "weight": weights[k] if k is not None else np.nan,
            "frames_tracked_pct": 100 * np.isfinite(P[idx[n]]).mean(),
            "excluded": "yes" if n in excluded else "no"})
    with open(out / "point_report.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["point", "group", "excluded", "error_mm", "jitter_px",
                    "weight", "frames_tracked_pct"])
        for r in point_rows:
            w.writerow([r["point"], r["group"], r["excluded"],
                        f"{r['error_mm']:.3f}",
                        "" if np.isnan(r["jitter_px"]) else f"{r['jitter_px']:.3f}",
                        "" if np.isnan(r["weight"]) else f"{r['weight']:.3f}",
                        f"{r['frames_tracked_pct']:.1f}"])

    # ---- Plots ---------------------------------------------------------------
    panels = [("Gap opening (+) / closing (-)", across, "mm"),
              ("Sliding along the gap", along, "mm"),
              ("Relative rotation", rotation, "degrees"),
              ("Total distance from average position", total, "mm")]
    fig, axes = plt.subplots(4, 1, figsize=(11, 10), sharex=True)
    for ax, (title, values, unit) in zip(axes, panels):
        ax.plot(t_full, values, color=COLOR, linewidth=1.2)
        ax.set_title(title, loc="left")
        ax.set_ylabel(unit)
        ax.grid(alpha=0.25)
    axes[-1].set_xlabel("time (s)")
    fig.tight_layout()
    fig.savefig(out / "movement_vs_time.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 7))
    ax.plot(along, across, color=COLOR, linewidth=0.8)
    ax.set_aspect("equal", adjustable="datalim")
    ax.set_xlabel("sliding (mm)")
    ax.set_ylabel("opening (mm)")
    ax.set_title("Path of the moving fragment (its centre)", loc="left")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out / "path.png", dpi=150)
    plt.close(fig)

    f_min = 2.0 / duration  # below this the clip holds fewer than 2 cycles
    fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
    peaks = []
    for ax, (title, values, unit) in zip(axes, panels[:2]):
        freq, amp = spectrum(t_full, values)
        ax.plot(freq, amp, color=COLOR, linewidth=1.2)
        ax.axvspan(0, f_min, color="0.9")
        ax.set_title(f"Spectrum: {title}", loc="left")
        ax.set_ylabel("amplitude (mm)")
        ax.grid(alpha=0.25)
        valid = freq >= f_min
        k = np.argmax(np.where(valid, amp, -1))
        peaks.append((freq[k], amp[k]))
    axes[-1].set_xlabel("frequency (Hz)   (grey band: fewer than 2 cycles in the clip, not searched)")
    axes[-1].set_xlim(0, min(5, freq[-1]))
    fig.tight_layout()
    fig.savefig(out / "spectrum.png", dpi=150)
    plt.close(fig)

    ncols = 4
    nrows = int(np.ceil(len(names) / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(12, 2.1 * nrows),
                             sharex=True, sharey=True, squeeze=False)
    series = {}
    for n in ref + mov:
        e = ref_error[n] if n.startswith("ref_") else mov_error[n]
        e = e - np.nanmean(e) if n.startswith("ref_") else e
        series[n] = np.abs(e) * mm_per_px
    top = np.nanpercentile(np.concatenate([s[np.isfinite(s)] for s in series.values()]), 99)
    for ax in axes.flat:
        ax.set_visible(False)
    for ax, n in zip(axes.flat, ref + mov):
        ax.set_visible(True)
        dead = n in excluded
        ax.plot(t_full, series[n], color="0.6" if dead else COLOR, linewidth=0.9)
        score = next(r["error_mm"] for r in point_rows if r["point"] == n)
        ax.set_title(f"{n}  {score:.2f} mm" + ("  (excluded)" if dead else ""),
                     loc="left", fontsize=9)
        ax.grid(alpha=0.25)
    for ax in axes[:, 0]:
        ax.set_ylabel("mm")
    for ax in axes[-1]:
        ax.set_xlabel("time (s)")
    axes.flat[0].set_ylim(0, top * 1.1)
    fig.suptitle("How far each point is from where the others say it should be",
                 x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(out / "point_quality.png", dpi=150)
    plt.close(fig)

    # ---- Report --------------------------------------------------------------
    lines = [f"Source: {source.name}",
             f"Pixels per cm: {pixels_per_cm:g}, gap angle: {gap_angle:g} deg, "
             f"method: {method}",
             f"Reference frame (geometry and scale): {base}",
             f"Frames used: {used.sum()} of {nf} ({100 * used.mean():.0f}%), "
             f"duration {duration:.1f} s, longest gap {longest_gap:.2f} s"]
    if ignored:
        lines.append(f"Ignored tracks: {', '.join(ignored)}")
    if manual:
        lines.append(f"Excluded by you: {', '.join(manual)}")
    lines.append("")
    if excluded:
        lines.append("Points excluded automatically:")
        lines += [f"  {n}: {reason}" for n, reason in excluded.items()]
    else:
        lines.append("Points excluded automatically: none")
    lines += ["",
              f"Measurement uncertainty ({', '.join(held)} predicted from the other "
              f"{len(rest)} reference points, nearest the gap):",
              f"  opening direction {unc_across:.2f} mm RMS, sliding direction "
              f"{unc_along:.2f} mm RMS, 95% of errors below {unc_95:.2f} mm",
              f"  This is for a single point and uses fewer points than the real "
              f"correction, so it is cautious for the centre of the fragment.",
              "", "Movement of the moving fragment (relative to its average position):"]
    for (title, values, unit), (peak, amp) in zip(panels[:3], peaks + [(None, None)]):
        v = values[used]
        line = f"  {title}: peak-to-peak {np.ptp(v):.2f} {unit}, RMS {np.std(v):.2f} {unit}"
        if peak:
            line += f", dominant period {1 / peak:.1f} s ({amp:.2f} mm)"
        lines.append(line)
    lines.append(f"  Total distance from average position: max {np.max(total[used]):.2f} mm, "
                 f"RMS {np.sqrt(np.mean(total[used] ** 2)):.2f} mm")
    positions = (along + 1j * across)[used]
    span = max(np.abs(positions - p).max() for p in positions)
    lines.append(f"  Largest distance between any two positions: {span:.2f} mm")
    drift = [np.polyfit(tu, v[used], 1)[0] * duration for v in (along, across)]
    lines.append(f"  Slow drift over the clip (linear trend): sliding {drift[0]:+.2f} mm, "
                 f"opening {drift[1]:+.2f} mm")
    lines.append(f"  The dominant period only searches periods up to half the clip "
                 f"({duration / 2:.1f} s).")
    for label, v, u in (("opening", across, unc_across), ("sliding", along, unc_along)):
        if np.std(v[used]) < 2 * u:
            lines.append(f"  WARNING: {label} movement (RMS {np.std(v[used]):.2f} mm) is "
                         f"within 2x the measurement uncertainty ({u:.2f} mm). "
                         "Treat it as unreliable.")
    lines += ["", "Per point (error = distance from where the others say it should be):"]
    for r in point_rows:
        text = f"  {r['point']}: {r['error_mm']:.2f} mm"
        if r["point"] in excluded:
            text += "  EXCLUDED"
        elif not np.isnan(r["weight"]):
            text += f"  weight {r['weight']:.2f}"
        if r["frames_tracked_pct"] < 95:
            text += f"  (tracked on {r['frames_tracked_pct']:.0f}% of frames)"
        lines.append(text)

    summary = "\n".join(lines)
    (out / "summary.txt").write_text(summary + "\n", encoding="utf-8")
    print(summary)
    print(f"Results saved in {out}")


def main():
    parser = argparse.ArgumentParser(
        description="Relative movement of two fragments from hand-held video.")
    parser.add_argument("files", nargs="+", help="_points.csv files from extract-tracks")
    parser.add_argument("--method", choices=["homography", "similarity"],
                        default="homography", help="camera correction")
    parser.add_argument("--exclude", default="",
                        help="comma-separated points to ignore, e.g. ref_3,mov_2")
    parser.add_argument("--keep-all", action="store_true",
                        help="do not exclude any point automatically")
    options = parser.parse_args()

    failed = []
    for arg in options.files:
        print(f"\n=== {arg} ===")
        try:
            analyze(Path(arg), options)
        except SystemExit as error:
            print(error.code if isinstance(error.code, str) else error)
            failed.append(arg)
    if failed:
        print("\nFailed: " + ", ".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
