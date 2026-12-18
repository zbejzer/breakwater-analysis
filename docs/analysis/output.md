# Analysis output design

Status: target output contract for `analyze-breakwater`. The current script still writes the older flat `results_<stem>/` layout; this document records the intended split into clean and diagnostic outputs and the reasoning behind it.

## 1. Purpose

The analysis serves two different audiences: a human writing a construction report needs a small set of validated, report-ready results, while a developer or reviewer needs the complete record of how those results were produced and what could invalidate them.

Every analysis run should therefore produce two clearly separated output kinds:

- **clean**: minimal, stable, report-ready data and graphs that are at least semi-reliable.
- **diagnostic**: complete machine-readable and human-readable records that are a superset of the clean data plus all reliability evidence, warnings, and internal diagnostics.

The clean output must never hide a warning that affects how much confidence a reader should place in the result.

## 2. Target output layout

```text
results_<stem>/
├── clean/
│   ├── relative_movement.csv
│   ├── summary.txt
│   └── graphs/
│       ├── movement_vs_time.png
│       └── path.png
└── diagnostic/
    ├── analysis.json
    └── report.txt
```

The exact file names may change during implementation, but the clean/diagnostic boundary and the rule that diagnostic output is a superset of clean output should remain stable.

## 3. Clean output contract

`clean/relative_movement.csv` contains only the primary relative-motion channels that are useful in a construction report:

- `frame`: input clip frame number.
- `time_s`: frame time in seconds from the input CSV.
- `sliding_mm`: projection along the gap axis, in millimetres, minus its mean over used frames.
- `opening_mm`: projection across the gap axis, positive when the gap opens, in millimetres, minus its mean over used frames.
- `total_mm`: `hypot(sliding_mm, opening_mm)`, the distance from the average position, when useful for the report.

Rotation is excluded from clean output entirely: it is not in `clean/summary.txt`, not a column in `clean/relative_movement.csv`, and not in the clean graphs.

`clean/summary.txt` is the concise report for a human reader. It should include the source name, method, scale, gap angle, reference frame, calibration provenance, number of used frames and duration, peak-to-peak/RMS/drift/dominant-period statistics for the clean channels, and the measurement uncertainty. It must also include every warning or piece of information that could change confidence in the report, including at minimum:

- movement RMS within 2× measurement uncertainty;
- disagreement between homography and similarity results;
- poor reference or moving point geometry and extrapolation risk;
- missing or weak calibration markers;
- tracks excluded manually or automatically, or tracks with questionable residuals/jitter;
- low frame coverage or long gaps;
- any other flag that makes a clean result only semi-reliable.

If a channel fails a reliability check, the warning must still appear in `clean/summary.txt` rather than being silently omitted.

`clean/graphs/` contains only report-ready graphs:

- `movement_vs_time.png`: opening, sliding, and total-distance panels over time, with no rotation panel.
- `path.png`: sliding versus opening path of the moving fragment's centre.

## 4. Diagnostic output contract

`diagnostic/analysis.json` is strict JSON (`null` for non-finite or missing values), carries a schema version, and contains a complete superset of clean results plus everything needed to diagnose the script:

- input and configuration provenance: source name, method, pixels per cm, gap angle, reference frame, tape/crack calibration values, package/schema version;
- all per-frame movement values, including rotation and the used-frame mask;
- track lists: reference/moving/active/excluded/manual/ignored tracks, frame coverage, per-point errors, jitter, weights, residuals, and per-point quality;
- uncertainty calculation: held-out points, fit-on points, opening/sliding RMS uncertainty, 95th percentile error;
- calibration and geometry diagnostics: tape distance and derived scale, crack marks/angle/edges, point distances to the crack, side checks, reference/moving spatial extent, extrapolation and conditioning metrics;
- method comparison: homography versus similarity agreement on the same input;
- reliability flags, warnings, and any failed checks;
- the clean summary text and clean per-frame data as well.

`diagnostic/report.txt` is the human-readable counterpart. It contains everything in `clean/summary.txt` plus the full point table, rotation, geometry/calibration diagnostics, method comparison, warnings, and file/output provenance. Diagnostic output is generated from the same in-memory result object as clean output so the two cannot drift apart.

## 5. Rotation policy

Rotation is computed and retained in diagnostic output for inspection, but it is excluded from clean outputs because its current reliability is low for this acquisition setup.

The reasoning comes from real clip 1:

- at `42.55 px/cm`, a `1080 × 1920` frame covers only about `25 × 45 cm`, while each breakwater segment and gap is at least 2 m wide;
- the tracked moving points span only about `20–37 cm` along the gap, so rotation has a short lever arm;
- similarity/initial runs gave rotation about `0.05° RMS` (`0.3° peak-to-peak`), while homography gave about `0.01° RMS` (`0.1° peak-to-peak`), a fivefold method-dependent difference;
- a `0.05°` rotation over the full 2 m segment would produce about `1.7 mm` of wedge opening difference between the ends, comparable to the observed `1.5–2 mm` peak opening, so rotation is physically relevant for the whole segment;
- however, over the tracked 0.3 m span that same rotation is only a fraction of a millimetre and is near measurement/model error, so the current setup cannot reliably distinguish small true rotation from camera-correction artefacts.

The consequence is that construction-report conclusions are limited to the tracked region; whole-segment wedge behaviour cannot be concluded reliably without a much wider tracking baseline or multiple views/stations.

## 6. Assumptions and conventions

- The tracked points lie on a roughly planar horizontal surface and each breakwater fragment behaves as a rigid body in that plane during the analysed movement.
- The **reference fragment** is the side containing the tape measure; its points are named `ref_*`. The opposite fragment is the moving one; its points are named `mov_*`.
- Gap angle and gap axes are defined per clip on the reference frame; `opening_mm` is positive when the moving fragment moves away from the reference fragment, and `sliding_mm` is parallel to the gap.
- Reported movements are relative to the average position over usable frames, not to an absolute rest state.
- Image coordinates use pixels with y pointing down; the CSV contract is `frame,time_s,track,x_px,y_px`.
- Scale is measured in the plane of the reference frame using the tape; uniform pixel scale is assumed across the frame.
- The calibration convention is currently being finalised around Blender-only markers on the first/reference frame:
  - `tape_1`, `tape_2`: two marks on a flat tape section; `"tape_distance_cm"` in the per-clip JSON gives the manual distance between them, from which `pixels_per_cm` is derived;
  - `crack_ref_1`, `crack_ref_2`, `crack_mov_1`, `crack_mov_2`: two marks on each crack edge; used to derive/verify gap angle, crack location, and that `ref_*`/`mov_*` points are on the correct side;
  - fixed names should not start with `ref_` or `mov_` so current track filtering ignores calibration markers during motion fitting;
  - manual `pixels_per_cm` and `gap_angle_deg` in `<blend name>_config.json` remain fallbacks when calibration marks are unavailable;
  - every clip needs its own config; orientation (portrait/landscape), gap angle, pixel scale, and fragment side can differ between clips.
- Calibration marks are single-frame markers on the same reference frame as the start of the `ref_*`/`mov_*` tracks; they do not need to be tracked through the video.
- The tape must lie flat on the same surface/plane as the fragments; raised/curled tape, tape reel surfaces, or tape spanning different planes bias scale.
- The concrete aggregate surface is rough; tracked features are stones/patches at slightly different heights, and lens distortion, rolling shutter, shadows, vegetation/debris, and motion blur are not explicitly modelled.
- Frame usability follows the current rule: all active reference points must be tracked and at least `MIN_MOV_POINTS` active moving points must be tracked on a frame; unusable frames stay missing, never interpolated.
- Automatic exclusion uses misfit heuristics and jitter weights; those heuristics are sensitive to reference/moving geometry and can suppress or fail to flag groups of bad tracks.
- Homography is the default camera correction but extrapolates perspective from the reference points to the moving points; when the reference strip is narrow and far from the moving cloud, its extrapolation uncertainty can greatly exceed the reported reference-point uncertainty.
- Similarity is the lower-variance comparison method; it ignores perspective/tilt and can leak tilt into opening/rotation, so agreement between similarity and the initial method is not proof of ground truth either.

## 7. Reliability findings that motivate the design

These observations from real clip 1 justify the separation and the explicit warning policy:

- Reference points occupied `x ≈ 87–235 px` while moving points occupied `x ≈ 586–928 px`; homography leave-one-out variability was about `0.03 mm` at reference points, `0.25 mm` near moving points, and `0.58 mm` at far moving points (up to `1.0 mm`), while the reported held-out uncertainty was only `0.07–0.08 mm`.
- Four moving tracks were relatively clean (`mov_2`, `mov_3`, `mov_5`, `mov_7`), while four had large residuals (`mov_1`, `mov_4`, `mov_6`, `mov_8`, roughly `0.6–0.8 mm`); automatic exclusion excluded none, and the jitter weights concentrated about 82% of total weight on the clean subset.
- On identical selected tracks, the initial script and current similarity method agreed strongly (sliding/opening/rotation correlations near `0.99`), while homography disagreed strongly on opening and rotation; similarity/initial opening showed the expected ~5 s wave period, while homography opening was near its uncertainty floor with a different dominant period.
- Clips with no tape in the frame or close-up/shallow-depth-of-field views do not satisfy the scale/planarity assumptions and should not be treated as clean calibration inputs.

## 8. Design principles

- One in-memory analysis result, two serialisations: clean files select validated report fields; diagnostic JSON/TXT serialise the complete result.
- Every clean number must have an explicit reliability status and any warning that could alter interpretation must be duplicated into `clean/summary.txt`.
- Diagnostic JSON is strict, schema-versioned, and machine-parseable; diagnostic TXT is readable without tooling and contains the clean report plus all diagnostics.
- Do not silently discard a channel when it fails a check; either flag it clearly in clean output or withhold it from clean and state why in both clean and diagnostic reports.
- Keep the output contract separate from the implementation modules so the analysis calculations can later be split without changing the clean/diagnostic interface.
