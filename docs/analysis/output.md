# Analysis output files

This document describes the current output files and input/config contract of `analyze-breakwater`. Planned changes to the output split are tracked in `ROADMAP.md`.

## 1. Current output layout

The analysis writes beside each input CSV:

```text
results_<csv stem>/              # homography (default)
results_<csv stem>_similarity/   # similarity method
```

Files inside the result directory:

| file | content |
|---|---|
| `relative_movement.csv` | one row per used frame: `frame,time_s,sliding_mm,opening_mm,total_mm,rotation_deg` |
| `point_report.csv` | per point: `point,group,excluded,error_mm,jitter_px,weight,frames_tracked_pct` |
| `summary.txt` | the printed human-readable report |
| `movement_vs_time.png` | opening, sliding, rotation, and total-distance panels over time |
| `path.png` | sliding versus opening path of the moving fragment centre |
| `spectrum.png` | amplitude spectra for opening and sliding |
| `point_quality.png` | per-point residual magnitude over time |

The result directory is overwritten on re-run; there is no versioning.

## 2. Current CSV contracts

`relative_movement.csv` contains only frames that passed the frame-usability rule. Values are relative to the mean over used frames; rotation is positive clockwise on screen because image y points down.

`point_report.csv` contains all reference and moving tracks used or considered, with `excluded` set to `yes` for manual or automatic exclusions. Empty `jitter_px`/`weight` cells occur for reference points and excluded points.

`summary.txt` includes source name, method, pixels per cm, gap angle, reference frame, used-frame count and duration, automatic/manual exclusions, held-out uncertainty, peak-to-peak/RMS/dominant-period statistics, drift, total movement, largest separation, and per-point residual/weight/coverage details. It emits warnings such as movement RMS within 2× uncertainty.

## 3. Current input and config contract

- Input CSV header is `frame,time_s,track,x_px,y_px`; coordinates are full-resolution pixels with y pointing down.
- Current track filtering uses names starting with `ref_` and `mov_`; all other names are ignored by the fit.
- Minimums: at least 6 `mov_` points; at least 6 `ref_` points for homography or 3 for similarity.
- Reference frame is the first frame on which all included `ref_` and `mov_` tracks are present; movement is reported relative to the mean over used frames.
- Frame usability: every active reference point and at least `MIN_MOV_POINTS = 6` active moving points must be tracked; unusable frames remain missing and are never interpolated.
- Config JSON accepts exactly `pixels_per_cm` (positive finite number) and `gap_angle_deg` (finite number in degrees; 0 = horizontal, 90 = vertical, "/" = 45, "\" = -45). Unknown or missing keys are rejected.
- Default config path for `clip01_points.csv` is `clip01_config.json` beside the CSV; `--config PATH` overrides it for all input files.
- Calibration tape/crack tracks and `tape_distance_cm` are not parsed by the current implementation; scale and gap angle come from the config JSON.

## 4. Current method and reliability behavior

- Homography is the default camera correction; `--method similarity` selects a similarity transform instead.
- Moving-fragment motion is a weighted rigid fit; weights come from second-difference jitter estimates, capped by `MAX_WEIGHT_RATIO`.
- Automatic exclusion uses leave-one-out misfit heuristics (`EXCLUDE_MIN_PX`, `EXCLUDE_RATIO`, `MAX_EXCLUDED`); `--keep-all` disables automatic exclusion and `--exclude` removes named points manually.
- Held-out uncertainty is measured on the 1–2 active reference points nearest the gap predicted from the remaining reference points.

## 5. Assumptions and known limitations

- Tracked points are assumed to lie on a roughly planar surface and each fragment is assumed to behave as a rigid body in that plane.
- Image coordinates have y pointing down; reported movement is relative to the average over used frames, not an absolute rest state.
- Synthetic truth is defined as world-plane rigid movement; the current analysis measures image-plane motion with a single scale and does not rectify a tilted reference view. A static tilted-camera synthetic case (20° tilt, 1000 mm height) produces identical homography/similarity results biased from world truth by up to about `1.58 mm` opening and `0.27 mm` sliding.
- Scale is a single uniform value measured on the reference frame; no lens-distortion, rolling-shutter, or out-of-plane point model exists.
- The concrete aggregate surface is rough; points sit on stones/patches at slightly different heights and can suffer tracker jitter or slip.
- Homography extrapolates perspective from the reference-point support to the moving points; with a narrow reference strip far from moving points, extrapolation uncertainty can be much larger than the held-out reference-point uncertainty.
- In real clip 1, reference points occupied `x ≈ 87–235 px` while moving points occupied `x ≈ 586–928 px`; leave-one-out homography spread was about `0.03 mm` at reference points, `0.25 mm` near moving points, and `0.58 mm` far moving points (up to `1.0 mm`), versus reported held-out uncertainty `0.07–0.08 mm`.
- Four moving tracks in clip 1 had large residuals (`0.6–0.8 mm`), automatic exclusion removed none, and jitter weights concentrated about 82% of weight on the clean subset.
- On identical selected tracks, the initial script and similarity agreed strongly (correlations near `0.99`), while homography disagreed on opening and rotation; similarity/initial opening showed an expected ~5 s period while homography opening was near its uncertainty floor with a different dominant period.
- Rotation is unreliable with the current short tracked span (~0.2–0.4 m versus ≥2 m segments): at 42.55 px/cm, `0.05°` is only a fraction of a millimetre across the tracked span but would correspond to about `1.7 mm` wedge difference across a 2 m segment.
- Automatic exclusion heuristics can fail when several bad points mask each other; jitter weights can downweight points with systematic or smooth disagreement.
- Extraction CSV frames are used directly; real clip 1 contained frame `0` with a negative timestamp under the current `(frame - 1) / fps` exporter formula.
