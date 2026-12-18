# Architecture: analysis package

Audience: a developer or reviewing agent who needs to understand the data flow and structure of the script. The reasoning behind the maths is in `theory.md`; the CSV producer is described in `../extraction/architecture_extract_tracks.md`.

## 1. Purpose and scope

Reads tracked point positions from a hand-held video of two breakwater fragments (one reference, one moving) and computes the **movement of the moving fragment relative to the reference fragment** on every frame, in millimetres, plus plots and a text report.

In scope: `src/breakwater_analysis/analysis/` (`cli.py`, about 700 lines, single implementation file for now, plus `__init__.py` and `__main__.py`; functions only, no classes). Out of scope: the extraction package.

## 2. Usage

```
analyze-breakwater clip01_points.csv [clip02_points.csv ...]
    [--config config.json]             default: <blend name>_config.json beside each CSV
    [--method homography|similarity]   default: homography
    [--exclude ref_3,mov_2]            ignore these points entirely
    [--keep-all]                       disable automatic exclusion
```

Requires `numpy` and `matplotlib` (non-interactive `Agg` backend; no display needed).

Scale and gap angle are read from a JSON config file with keys `pixels_per_cm` (measured on the reference frame at full video resolution, must be positive) and `gap_angle_deg` (0 = horizontal, 90 = vertical, "/" = +45, "\" = -45). By default the config is `<blend name>_config.json` beside each CSV (for `clip01_points.csv`, `clip01_config.json`); `--config` overrides it for all input files. For each file the script prints which reference frame those values refer to. Exit code is `1` if any file failed.

## 3. Input contract

CSV with header `frame,time_s,track,x_px,y_px` (see `../extraction/architecture_extract_tracks.md`). Frames are 1-based Blender clip frames; y points down.

Track-name rules (`startswith`):
- `ref_*` points on the reference fragment (at least 6 for homography, 3 for similarity);
- `mov_*` points on the moving fragment (at least 6);
- anything else (for example old `check_*` tracks) is **ignored**.

## 4. Data flow

```
 points.csv
    │ load()
    ▼
 tracks{name:{frame:complex}}, times{frame:seconds}
    │ choose points, find reference frame "base", apply config scale and gap angle
    ▼
 P  [n_points × n_frames] complex positions, NaN = not tracked
    │
    ├─ (A) reference-point exclusion loop ──► ref_active, excluded{}
    │        pick_by_removal(correction_misfit)
    ▼
 S  = camera_correction(P, ref_active)   every point mapped into the reference-frame plane
    │
    ├─ (B) moving-point exclusion loop ──► mov_active, excluded{}
    │        pick_by_removal(rigid_misfit)
    ▼
 sigma, weights = jitter_weights(S[mov_active])
 rot, off, res  = rigid_motion(S[mov_active], template, weights)
 shift = rot*centre + off - centre        complex px, NaN on unusable frames
    │
    ├─ held-out test on reference points ──► unc_across, unc_along, unc_95
    ▼
 along/across (mm, minus mean), total, rotation (deg, minus mean)
    │
    ▼
 files: relative_movement.csv, point_report.csv, summary.txt,
        movement_vs_time.png, path.png, spectrum.png, point_quality.png
```

## 5. Core representations (read this before the code)

- **Complex positions.** Every 2-D image point is a Python/NumPy complex number `x + 1j*y` (pixels, **y down**). Rotations and similarity transforms become complex multiplications. `NAN = complex(nan, nan)` marks "not tracked".
- **`P`**: array `(n_names, nf)`, rows ordered `names = ref + mov`, columns are consecutive Blender frames `f0 … f0+nf-1` (`f0 = min(times)`), NaN for missing.
- **`idx`** maps a track name to its row; closures `rows(group)`, `template(group)` and `all_present(group)` turn a list of names into row indices, the base-frame positions (`tmpl[name] = tracks[name][base]`), and a boolean mask of frames on which all of them are tracked.
- **`base`**: the first frame on which **all** `ref_` and `mov_` tracks (after manual `--exclude` only) are present. It defines the geometry that all other frames are mapped into, and it is the frame on which the user measures the scale.
- **`t_full`**: time per column, linearly interpolated over frames that have no data at all, so plots have a complete x axis. `NaN` values in result arrays break the plotted lines automatically.
- Names are sorted with `natural()` so `ref_10` follows `ref_9`.

## 6. Function reference

### Geometry and statistics (module level)

| function | inputs → output | notes |
|---|---|---|
| `rms(e)`, `rms_dev(e)` | complex array → float | RMS of magnitudes; `rms_dev` first subtracts the mean (the average is the zero). NaN-aware. |
| `fit_similarity(src, dst)` | complex arrays → callable | Least-squares `dst ≈ a·(z−mean_src)+mean_dst`, `a` complex (shift, rotation, zoom). |
| `fit_homography(src, dst)` | complex arrays → callable | Normalised DLT with SVD; returns a function applying the 3×3 matrix. Errors in `apply` are silenced with `np.errstate` so NaN input gives NaN output. Needs ≥ 4 points. |
| `fit_rigid(src, dst, w)` | → `(a, b)` | Weighted 2-D Procrustes: `|a| = 1`, `dst ≈ a·src + b`. |
| `camera_correction(P, ref_rows, tmpl_ref, fit, ok)` | → `S` | For each frame in `ok`, fit reference points to their base-frame positions and apply to **all** rows of `P`. Other columns stay NaN. |
| `leave_one_out(P_ref, tmpl_ref, fit, ok)` | → complex error array | For each frame and each point, predict it from the others. O(frames × n²) fits. |
| `rigid_motion(S, tmpl, weights, need)` | → `rot, off, res` | Per frame: rigid fit on available points (needs ≥ `need`), returns rotation, offset, per-point residuals. |
| `jitter_weights(S)` | → `sigma, weights` | Noise per moving point from second differences minus the common-mode median; weights `1/σ²` floored at σ=0.02 px and capped (`MAX_WEIGHT_RATIO`), normalised to sum 1. Falls back to equal weights if any σ is undefined (< 100 samples). |
| `correction_misfit(...)`, `rigid_misfit(...)` | → float (px) | Pooled leftover error of a point group after the fit, divided by remaining degrees of freedom so that groups of different size compare fairly. |
| `pick_by_removal(group, misfit)` | → `(name or None, before, after)` | Tries removing each point; returns the one whose removal lowers the misfit most **if** `before ≥ EXCLUDE_MIN_PX` and `before/after ≥ EXCLUDE_RATIO`. |
| `spectrum(t, signal)` | → `freq, amplitude` | Drops NaN, interpolates onto a regular grid at the median step, removes a linear trend, Hann window, 8× zero padding, amplitude scaled by `2/Σwindow`. |

### I/O helpers

`default_config_path(source)` (`<blend name>_config.json` beside the CSV), `load(path)`, `load_config(path)` (reads and validates `pixels_per_cm` and `gap_angle_deg` from JSON).

### `analyze(source, options)`: stage by stage

1. **Validate input**: `.blend` is rejected with a hint to run `extract-tracks`; only `.csv` accepted.
2. **Select points**: apply `--exclude`, split into `ref`/`mov`, enforce minimum counts, find `base` (error if no frame has all points), print the reference frame, use the resolved config scale and gap angle. `mm_per_px = 10 / pixels_per_cm`.
3. **Build arrays**: `frames`, `t_full`, `P`, `tmpl`.
4. **Gap axes**: `along_axis = exp(-1j·angle)`; `across_axis = along_axis·1j`, sign flipped so that it points from the reference centroid towards the moving centroid (computed over all points at this stage).
5. **Reference exclusion loop** (skipped with `--keep-all`): while more than the minimum are left and fewer than `MAX_EXCLUDED` removed, evaluate `pick_by_removal` using `correction_misfit` on at most ~400 evenly spaced frames. After the loop, compute final leave-one-out errors (`ref_errors`) and the frame mask `ok`.
6. **Camera correction** → `S`.
7. **Moving exclusion loop**: same idea with `rigid_misfit` (unweighted).
8. **Final fit**: jitter weights → weighted rigid fit → `shift` of the weighted template centroid; `used = isfinite(shift)`.
9. **Held-out uncertainty**: hold out the 2 (or 1 if few) active reference points furthest towards the gap, fit on the rest, predict, project the mean-removed deviations on both gap axes.
10. **Results**: project `shift·mm_per_px` on the gap axes, subtract means; `total = hypot(along, across)`; `rotation = degrees(unwrap(angle(rot)))` minus mean.
11. **Write files**, 12. **plots**, 13. **report** (text assembled in `lines`, printed and saved).

`main()` parses arguments, loops over files, catches `SystemExit` per file.

## 7. Frame-usability rule

A frame enters the result only if **all active reference points** are tracked (needed for the camera correction) **and at least `MIN_MOV_POINTS` active moving points** are tracked. Unusable frames stay NaN (never interpolated or guessed). The report gives the share of usable frames and the longest internal gap.

## 8. Configuration constants (top of file)

| constant | default | effect |
|---|---|---|
| `MIN_MOV_POINTS` | 6 | moving points needed per frame, and the floor for automatic exclusion |
| `MIN_REF_POINTS` | 6 | floor for reference points (homography only; similarity uses 3) |
| `MAX_EXCLUDED` | 2 | automatic exclusions per fragment |
| `EXCLUDE_RATIO` | 1.3 | required improvement factor when a point is left out |
| `EXCLUDE_MIN_PX` | 0.5 | below this misfit (px) nothing is excluded |
| `MAX_WEIGHT_RATIO` | 10 | best moving point counts at most this much more than the worst |

These thresholds were chosen from simulations (see §11); they are heuristics.

## 9. Output files (in `results_<csv stem>[ _similarity]/`)

See `output.md` for current output files and `../../ROADMAP.md` for planned clean/diagnostic output changes.

| file | content |
|---|---|
| `relative_movement.csv` | one row per **used** frame: `frame,time_s,sliding_mm,opening_mm,total_mm,rotation_deg`, all relative to the average position |
| `point_report.csv` | per point: group, excluded, `error_mm`, `jitter_px`, `weight`, `frames_tracked_pct` |
| `summary.txt` | the printed report |
| `movement_vs_time.png`, `path.png`, `spectrum.png`, `point_quality.png` | plots |

The results folder is overwritten on re-run (no versioning).

## 10. Error handling and failure modes

- Expected failures call `sys.exit("message")`, caught per file in `main()`: missing or invalid config file, wrong file type, missing file, unknown `--exclude` names, too few tracks, no frame with all points, fewer than 10 usable frames, `.blend` given instead of CSV.
- No handling of: malformed CSV rows (a bad `int()`/`float()` raises a traceback), duplicated track/frame rows (last one wins), non-finite values in the CSV.

## 11. Test status

Validated on **simulated** data (a planar scene, pinhole camera with hand tilt, height drift and roll, 8+8 points, tracker noise 0.12 px, dropouts, optionally one jumpy reference point and one slipping moving point), comparing output against known motion, and on plumbing with a stand-in `blender`. Automated e2e tests run the analysis CLI on a trimmed tracked clip-1 fixture (regression snapshots, not independent physical ground truth) and on synthetic known-truth cases including gap angles and similarity camera shake for both homography and similarity (`uv run pytest`). Extraction is not covered by automated tests.

## 12. Known limitations and suspicious spots for review

1. **Frame-rate/time axis** comes entirely from the CSV (see extract script, item 1).
2. **Scale is a single number** measured on the reference frame; the code assumes the reference frame views the plane head-on and the pixel scale is uniform.
3. **No lens-distortion model**, no rolling-shutter model, no handling of points off the plane.
4. **Exclusion heuristics** (`EXCLUDE_RATIO`, `EXCLUDE_MIN_PX`, cap of two) are tuned on simulation. Two equally bad points can mask each other (leaving one out improves the fit less than the ratio). A noisy-but-good point could be excluded when the whole group misfits by more than 0.5 px.
5. **Weights** include correction noise that depends on a point's position, not only tracker noise (intentional, but worth a look).
6. **`centre`** is the weight-weighted centroid of the active template points; the weights come from the same data, so the reported "centre" can change slightly if weights change.
7. **`across_axis` orientation** uses the centroids of all points before exclusion; sign errors here would flip the opening/closing sign.
8. **Rotation sign**: positive = clockwise on screen (consequence of y down); angle is unwrapped across gaps in the used frames.
9. **Reference-point errors in the plots/report** (`rms_dev` of leave-one-out error, mean removed) are not computed the same way as moving-point errors (`rms` of the fit residual, mean not removed). They are comparable in size but not identical quantities.
10. **Spectrum:** linear detrend only; the dominant-period search ignores frequencies below `2/duration`; gaps are linearly interpolated before the FFT.
11. **Performance:** about 3 s for a 1200-frame clip with 16 points; the leave-one-out step scales with `frames × n²` and the exclusion loops with `frames × n`.
12. A bug of this kind was already found during documentation (a `zip` that silently dropped the total-movement line from the report); similar "silent truncation" patterns in report assembly are worth a second look.

## 13. Review checklist

- [ ] Re-derive the sign conventions (`along`, `across`, rotation) on a case with a known motion.
- [ ] Confirm every number printed in `summary.txt` matches `relative_movement.csv` (peak-to-peak, RMS, drift, total).
- [ ] Check NaN handling in `rigid_misfit` when a frame has fewer than `MIN_MOV_POINTS` points.
- [ ] Check what happens when `ok.sum()` is small but at least 10 (the column subsampling in the exclusion loop).
- [ ] Try `--method similarity` and `--keep-all` and `--exclude`; compare outputs.
- [ ] Look for divisions that could hit zero (`before/after`, `mean_abs` in `_normalise`, `abs(a)` in `fit_rigid`).
- [ ] Look for variable shadowing (one already occurred: `base` was overwritten inside a loop and fixed).
- [ ] Verify the CSV schema matches `blender_exporter.py` exactly.
