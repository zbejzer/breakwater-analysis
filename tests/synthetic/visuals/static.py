"""Static preview.png rendering for synthetic test cases."""
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from tests.synthetic.generator import (
    camera_state,
    perspective_camera_state,
)
from tests.synthetic.visuals.scene import (
    camera_active,
    camera_text,
    grid_text,
    perspective_camera_active,
    perspective_camera_text,
    preview_size,
    render_scene,
    world_camera_active,
    world_camera_text,
)


def positions_by_frame(case):
    by_frame = {}
    for frame, _t, track, x, y in case["rows"]:
        by_frame.setdefault(frame, {})[track] = (x, y)
    return by_frame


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


def _draw_points(ax, positions, case, colour_ref="#1f5fd1",
                 colour_mov="#d62728", alpha=1.0, empty=False, labels=False):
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
    ax.set_title(title, loc="left", fontsize=9)
    ax.set_xlabel("x (px)")
    ax.set_ylabel("y (px)")
    ax.tick_params(labelsize=8)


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


def _camera_motion(case):
    """Return sampled camera path and state data when the camera moves."""
    if not (camera_active(case) or perspective_camera_active(case)):
        return None
    times = [row["time_s"] for row in case["expected_movement"]]
    if camera_active(case):
        states = [camera_state(case["camera"], t) for t in times]
        return {
            "kind": "similarity",
            "times": times,
            "states": states,
            "path_x": [state[0] for state in states],
            "path_y": [state[1] for state in states],
            "x_label": "tx (mm)",
            "y_label": "ty (mm)",
            "path_title": "Camera translation path (similarity shake)",
        }
    states = [
        perspective_camera_state(case["perspective_camera"], t) for t in times
    ]
    return {
        "kind": "perspective",
        "times": times,
        "states": states,
        "path_x": [state[0] for state in states],
        "path_y": [state[1] for state in states],
        "x_label": "tilt_x (deg)",
        "y_label": "tilt_y (deg)",
        "path_title": "Camera tilt path (perspective shake)",
    }


def _plot_camera_path(ax, motion, show_time):
    times = motion["times"]
    xs = motion["path_x"]
    ys = motion["path_y"]
    ax.plot(xs, ys, color="0.75", linewidth=0.9, zorder=1)
    time_scatter = ax.scatter(
        xs, ys, c=times, cmap="viridis", s=7, linewidths=0, zorder=2
    )
    show_idx = min(
        range(len(times)), key=lambda index: abs(times[index] - show_time)
    )
    ax.scatter(
        [xs[0]], [ys[0]], marker="o", s=42, facecolors="white",
        edgecolors="black", linewidths=0.8, zorder=4,
    )
    ax.annotate("t=0", (xs[0], ys[0]), xytext=(5, -12),
                textcoords="offset points", fontsize=8)
    ax.scatter(
        [xs[show_idx]], [ys[show_idx]], marker="*", s=130,
        color="#d62728", edgecolors="white", linewidths=0.7, zorder=5,
    )
    ax.annotate(
        f"scene t={show_time:.1f} s", (xs[show_idx], ys[show_idx]),
        xytext=(7, 5), textcoords="offset points", fontsize=8,
    )
    ax.set_title(motion["path_title"], loc="left", fontsize=11)
    ax.set_xlabel(motion["x_label"])
    ax.set_ylabel(motion["y_label"])
    ax.grid(alpha=0.25)
    ax.set_aspect("equal", adjustable="datalim")
    colorbar = ax.figure.colorbar(
        time_scatter, ax=ax, fraction=0.046, pad=0.03
    )
    colorbar.set_label("time (s)", fontsize=8)
    colorbar.ax.tick_params(labelsize=7)


def _plot_camera_series(ax, motion, show_time):
    times = motion["times"]
    states = motion["states"]
    ax.axvline(show_time, color="0.5", linestyle="--", linewidth=0.9)
    if motion["kind"] == "similarity":
        rotation = [state[3] for state in states]
        zoom_pct = [(state[2] - 1.0) * 100.0 for state in states]
        rotation_line, = ax.plot(
            times, rotation, label="rotation (deg)", color="#6a3d9a"
        )
        ax.set_ylabel("rotation (deg)", color="#6a3d9a")
        ax.tick_params(axis="y", labelcolor="#6a3d9a")
        zoom_axis = ax.twinx()
        zoom_line, = zoom_axis.plot(
            times, zoom_pct, label="zoom (%)", color="#2ca02c"
        )
        zoom_axis.set_ylabel("zoom (%)", color="#2ca02c")
        zoom_axis.tick_params(axis="y", labelcolor="#2ca02c")
        ax.legend(
            [rotation_line, zoom_line],
            [rotation_line.get_label(), zoom_line.get_label()],
            fontsize=8, loc="upper right",
        )
        title = "Camera rotation and zoom vs time"
    else:
        tilt_x = [state[0] for state in states]
        tilt_y = [state[1] for state in states]
        ax.plot(times, tilt_x, label="tilt_x (deg)", color="#1f5fd1")
        ax.plot(times, tilt_y, label="tilt_y (deg)", color="#d62728")
        ax.set_ylabel("tilt (deg)")
        ax.legend(fontsize=8, loc="upper right")
        title = "Camera tilt vs time"
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_xlabel("time (s)")
    ax.grid(alpha=0.25)


def render_preview(case, output_path):
    """Save an annotated visual preview and return its path."""
    by_frame = positions_by_frame(case)
    base = by_frame[1]
    truth = {row["frame"]: row for row in case["expected_movement"]}
    zoom_frame = 1 + round(0.5 * case["fps"])
    active_camera = camera_active(case)
    active_world_camera = world_camera_active(case)
    active_perspective_camera = perspective_camera_active(case)
    distortion_active = (
        active_camera or active_world_camera or active_perspective_camera
    )
    camera_motion = _camera_motion(case)
    show_frame = zoom_frame if distortion_active else 1
    zoom_name = "mov_3"
    width, height = case["image_size_px"]
    gap_angle = float(case["config"]["gap_angle_deg"])

    scene_truth = truth[show_frame]
    background_scene = np.asarray(render_scene(
        case,
        scene_truth["sliding_mm"],
        scene_truth["opening_mm"],
        scene_truth["time_s"],
        include_markers=False,
    ))
    zoom_truth = truth[zoom_frame]
    if show_frame == zoom_frame:
        background_zoom = background_scene
    else:
        background_zoom = np.asarray(render_scene(
            case,
            zoom_truth["sliding_mm"],
            zoom_truth["opening_mm"],
            zoom_truth["time_s"],
            include_markers=False,
        ))

    if distortion_active:
        rows = 4 if camera_motion else 3
        fig = plt.figure(figsize=(14, 18.5 if camera_motion else 15), dpi=130)
        gs = fig.add_gridspec(rows, 2, hspace=0.32, wspace=0.18)
        ax1 = fig.add_subplot(gs[0, 0])
        ax2 = fig.add_subplot(gs[0, 1])
        ax3 = fig.add_subplot(gs[1, 0])
        ax3_raw = fig.add_subplot(gs[1, 1], sharex=ax3, sharey=ax3)
        ax4_truth = fig.add_subplot(gs[2, 0])
        ax4_raw = fig.add_subplot(gs[2, 1], sharex=ax4_truth, sharey=ax4_truth)
        if camera_motion:
            ax_camera_path = fig.add_subplot(gs[3, 0])
            ax_camera_series = fig.add_subplot(gs[3, 1])
    else:
        fig = plt.figure(figsize=(14, 10), dpi=130)
        gs = fig.add_gridspec(2, 2, hspace=0.28, wspace=0.18)
        ax1 = fig.add_subplot(gs[0, 0])
        ax2 = fig.add_subplot(gs[0, 1])
        ax3 = fig.add_subplot(gs[1, 0])
        ax4_truth = fig.add_subplot(gs[1, 1])

    ax1.imshow(background_scene, extent=(0, width, height, 0))
    _draw_points(ax1, by_frame[show_frame], case, labels=True)
    distortion_label = ""
    if active_camera:
        distortion_label = ", similarity shake"
    elif active_perspective_camera:
        distortion_label = ", perspective shake"
    elif active_world_camera:
        distortion_label = ", static tilt"
    scene_title = (
        f"Scene t = {scene_truth['time_s']:.1f} s "
        f"(gap = {gap_angle:g} deg{distortion_label})"
    )
    _style_scene(ax1, case, scene_title)
    ax1.legend(loc="lower right", fontsize=8, framealpha=0.85)
    overlay_text = None
    if active_camera:
        overlay_text = camera_text(case, scene_truth["time_s"])
    elif active_perspective_camera:
        overlay_text = (
            perspective_camera_text(case, scene_truth["time_s"])
            + "\n"
            + grid_text(case)
        )
    elif active_world_camera:
        overlay_text = world_camera_text(case) + "\n" + grid_text(case)
    if overlay_text:
        ax1.text(
            0.02, 0.98, overlay_text,
            transform=ax1.transAxes, va="top", fontsize=7,
            bbox=dict(facecolor="white", alpha=0.8, edgecolor="none", pad=2),
        )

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
        f"{zoom_name} t=0.5 s: opening={zoom_truth['opening_mm']:.2f} mm, "
        f"sliding={zoom_truth['sliding_mm']:.2f} mm"
    )
    _style_scene(ax2, case, zoom_title)
    pixels_per_mm = float(case["config"]["pixels_per_cm"]) / 10.0
    zoom_half_x = max(20, int(round(15.0 * pixels_per_mm)))
    zoom_half_y = max(15, int(round(10.0 * pixels_per_mm)))
    ax2.set_xlim(cx - zoom_half_x, cx + zoom_half_x)
    ax2.set_ylim(cy + zoom_half_y, cy - zoom_half_y)
    zoom_note = "hollow = t=0; filled = t=0.5; yellow arrow = true image shift"
    if active_camera or active_perspective_camera:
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
               "Known synthetic path (truth)", shared=distortion_active)

    if distortion_active:
        raw_times, raw_sliding, raw_opening, raw_total = _raw_apparent_motion(
            case, by_frame
        )
        if active_camera:
            raw_suffix = "includes camera shake"
        elif active_perspective_camera:
            raw_suffix = "includes perspective camera shake"
        elif active_world_camera:
            raw_suffix = "includes perspective tilt"
        else:
            raw_suffix = ""
        _plot_motion(
            ax3_raw, raw_times, raw_opening, raw_sliding, raw_total,
            f"Uncorrected raw apparent motion ({raw_suffix})",
        )
        _plot_path(
            ax4_raw, raw_sliding, raw_opening,
            f"Raw apparent path ({raw_suffix})", shared=True,
        )

    if camera_motion:
        _plot_camera_path(
            ax_camera_path, camera_motion, scene_truth["time_s"]
        )
        _plot_camera_series(
            ax_camera_series, camera_motion, scene_truth["time_s"]
        )

    if active_camera:
        camera_note = "; similarity camera shake (see animation for live values)"
    elif active_perspective_camera:
        camera_note = (
            "; perspective camera shake with fronto-parallel reference frame "
            "(H0 = identity)"
        )
    elif active_world_camera:
        camera_note = f"; {world_camera_text(case)}"
    else:
        camera_note = "; stationary camera"
    pixels_per_cm = float(case["config"]["pixels_per_cm"])
    fig.suptitle(
        f"Synthetic simple case: 1 px = {10.0 / pixels_per_cm:.3f} mm "
        f"(pixels_per_cm = {pixels_per_cm:g}), "
        f"gap_angle = {case['config']['gap_angle_deg']:g} deg"
        f"{camera_note}, "
        f"{case['frame_count']} frames at {case['fps']} fps, no noise/dropouts\n"
        f"opening amplitude = {case['opening_amplitude_mm']:g} mm "
        f"(period {case['opening_period_s']:g} s), "
        f"sliding amplitude = {case['sliding_amplitude_mm']:g} mm "
        f"(period {case['sliding_period_s']:g} s)",
        fontsize=11, x=0.01, ha="left",
    )
    fig.subplots_adjust(
        top=0.92 if camera_motion else (0.90 if distortion_active else 0.88)
    )
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=130)
    plt.close(fig)
    return output_path
