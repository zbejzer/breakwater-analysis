# Roadmap

Convention: this is the only project document that describes planned or not-yet-implemented work. All other documentation describes the current implemented state of the project. When an item here is implemented, update the relevant current-state docs and remove or mark the roadmap item complete.

## 1. Clean/diagnostic output redesign

Status: planned; current flat output is documented in `docs/analysis/output.md`.

The analysis serves two audiences: a human writing a construction report needs a small set of validated, report-ready results, while a developer or reviewer needs the complete record of how results were produced and what could invalidate them.

Target layout:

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

Target clean contract:

- `clean/relative_movement.csv` contains only report-ready channels: `frame`, `time_s`, `sliding_mm`, `opening_mm`, and optionally `total_mm`.
- Rotation is excluded from clean output entirely (summary, CSV, and graphs); `movement_vs_time.png` in clean graphs has opening, sliding, and total panels only.
- `clean/summary.txt` includes source, method, scale, gap angle, reference frame, calibration provenance, used frames/duration, statistics for clean channels, and measurement uncertainty.
- Every warning or reliability qualification must appear in `clean/summary.txt`, including movement RMS within 2× uncertainty, homography/similarity disagreement, poor geometry/extrapolation risk, missing/weak calibration, questionable tracks, low coverage, and any other flag affecting confidence.
- If a channel fails a reliability check, it must not be silently omitted from clean output without an explicit statement in clean and diagnostic reports.

Target diagnostic contract:

- `diagnostic/analysis.json` is strict JSON (`null` for missing/non-finite values), schema-versioned, and a complete superset of clean output.
- It contains input/config provenance, method, reference frame, package/schema version, all per-frame values including rotation and used-frame mask, track lists/coverage/errors/jitter/weights/residuals, uncertainty details, calibration/geometry diagnostics, method comparison, reliability flags/warnings, and clean data/text.
- `diagnostic/report.txt` is the human-readable full superset of clean summary plus point details, rotation, geometry/calibration diagnostics, method comparison, and provenance.
- Clean and diagnostic outputs must be generated from the same in-memory result object so they cannot drift apart.

Rotation policy rationale:

- At `42.55 px/cm`, a `1080 × 1920` frame covers about `25 × 45 cm`, while breakwater segments are at least 2 m wide.
- In real clip 1, tracked moving points spanned only about `20–37 cm` along the gap, giving a short rotation lever arm; similarity/initial runs gave about `0.05° RMS` rotation while homography gave about `0.01° RMS`, a fivefold method-dependent difference.
- A `0.05°` rotation over the full 2 m segment would produce about `1.7 mm` wedge opening difference between the ends, comparable to the observed `1.5–2 mm` peak opening, so rotation matters for whole-segment behaviour.
- Over the tracked ~0.3 m span it is a fraction of a millimetre and close to measurement/model error, so the current setup cannot reliably distinguish small true rotation from camera-correction artefacts; rotation belongs in diagnostic output until acquisition geometry improves.

Design principles:

- One in-memory analysis result, two serialisations: clean selects validated fields; diagnostic serialises the complete result.
- Diagnostic JSON is strict, schema-versioned and machine-parseable; diagnostic TXT is readable without tooling.
- Keep output serialisation separate from calculation modules so calculations can be modularized without changing the clean/diagnostic contract.

## 2. Tape and crack calibration marker support

Status: planned; current config accepts exactly `pixels_per_cm` and `gap_angle_deg`.

Planned convention: Blender-only single-frame calibration markers on the reference frame, with per-clip JSON config (`<blend name>_config.json`):

- `tape_1`, `tape_2`: two marks on a flat, straight tape section; `"tape_distance_cm"` in config gives the measured distance between them and derives `pixels_per_cm = |tape_2 - tape_1| / tape_distance_cm`.
- `crack_ref_1`, `crack_ref_2`, `crack_mov_1`, `crack_mov_2`: two marks on each crack edge; used to derive/verify gap angle, crack location, and that `ref_*`/`mov_*` tracks are on the correct fragment side.
- Calibration track names must not start with `ref` or `mov` (the original script used `startswith("ref")`/`startswith("mov")`), so `tape_*` and `crack_*` prefixes are safe.
- Manual `pixels_per_cm` and `gap_angle_deg` remain fallbacks when calibration markers are unavailable; config validation must reject missing/invalid combos clearly.
- Calibration marks are single-frame markers at the same reference frame as the start of `ref_*`/`mov_*` tracks; tape/crack marks do not need to be tracked through the clip.
- Tape must lie flat on the same surface/plane as the fragments; avoid the raised tape reel, curled sections, or tape spanning different planes.
- Crack marks should avoid vegetation/debris/loose material and use a locally straight crack section near the tracked points; a polyline/multiple marks may be considered if curvature matters.

## 3. Reliability and geometry diagnostics

Status: planned.

- Add homography conditioning/leverage diagnostics that compare reference-point extent with moving-point extent and warn when moving points lie far outside the reference support.
- Estimate/report correction uncertainty at moving-point coordinates, not only at held-out reference points; real clip 1 showed reference-point uncertainty `0.07–0.08 mm` versus leave-one-out homography spread around `0.25 mm` near moving points and `0.58 mm` far moving points (up to `1.0 mm`).
- Compare homography and similarity results on the same input and flag disagreement in opening/rotation; real clip 1 showed opening correlation around `0.08` between methods on identical tracks while similarity matched the initial method near `0.99`.
- Report/fix cases where automatic exclusion and jitter weighting fail to surface groups of bad moving tracks; real clip 1 had four moving tracks with `0.6–0.8 mm` residuals while excluding none and placing ~82% weight on the four clean tracks.
- Make track quality/placement metrics available for automated or assisted track selection: coverage, jitter, leave-one-out/rigid residuals, crack side/distance, along-gap spread, and leverage.
- Add explicit warnings when a clip lacks usable calibration (no tape or close-up/shallow-depth-of-field views), as seen in excluded real clips 6 and 8.
- Address world-plane perspective bias under tilted static views: the current static tilted synthetic test shows both methods produce identical perspective-distorted image-plane results (about `1.58 mm` opening / `0.27 mm` sliding max error for a 20° tilt, 1000 mm camera height, 10 mm world amplitude). Rectifying the reference plane or extending the model/calibration is required to recover world-plane truth under tilt.

## 4. Analysis modularization

Status: planned while analysis implementation remains in one file.

- Split pure calculations into cohesive modules: geometry (`fit_*`, camera correction), statistics (`leave_one_out`, `rigid_motion`, `jitter_weights`, misfits, `pick_by_removal`, `spectrum`), input/config loading, and orchestration pipeline.
- Introduce narrow result DTOs/dataclasses (`AnalysisResult`, per-point diagnostics, uncertainty) at the calculation/report boundary; keep temporary arrays out of reporting.
- Move CSV, summary, and plot rendering into reporting/plotting modules consuming the DTO; keep `analysis/cli.py` as argument parsing, config resolution, per-file loop, and error collection.
- Ensure clean/diagnostic output contracts and tests are updated when modules move; keep public entry points `breakwater_analysis.analysis.cli:main` and `python -m breakwater_analysis.analysis` stable.

## 5. Synthetic test expansion

Status: planned.

- Extend synthetic camera tests with inter-frame perspective/tilt camera shake for a fronto-parallel reference frame: pre-registered in `docs/analysis/studies/07_perspective_camera_shake.md`; homography should remove the inter-frame perspective change while similarity shows documented bias. Also account for the static reference-view perspective bias above in separate tilted-reference-view tests.
- Add synthetic noise, dropouts, and deliberately bad/jittery tracks to exercise jitter weighting, automatic exclusion, frame-usability rules, and uncertainty reporting.
- Consider separate unit tests for pure analysis math as the modularization proceeds.
- Add optional deterministic visual previews for new cases (via existing `--generate-previews` flag).

## 6. Extraction tests and frame/time follow-up

Status: planned; current extraction has no automated tests.

- Add extraction CLI tests using a fake `BLENDER` executable to verify exporter resource lookup, subprocess arguments, stale CSV deletion, error reporting, and summary output without requiring Blender in CI.
- Add optional real-Blender integration test gated on an available Blender executable.
- Revisit frame/time origin edge cases: real clip export contained frame `0` with `time_s = -0.0333` from the `(frame - 1) / fps` formula; align the extraction time contract and tests with actual Blender clip frame numbering.
