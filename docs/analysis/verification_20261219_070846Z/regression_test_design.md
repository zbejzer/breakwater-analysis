# Collateral-regression test design (pre-fix safety net)

Purpose: define tests to add **before** implementing any production fix from `methodology_verification_findings.md`, so currently working behavior is protected while the failing-first tests in `test_design.md` are addressed. These tests should pass on the pre-fix baseline; any post-fix failure must be either fixed or explicitly justified as an intended change mapped to a finding and recorded/revalidated.

## Rules for this suite

- Two categories are used: **invariant tests** (physical/mathematical/contract properties that must never change; failing one after a fix means the fix is wrong) and **characterization snapshots** (lock current behavior on existing fixtures; may be updated only when a finding explicitly requires changed behavior, with the diff reviewed and the affected studies/version updated).
- Add this suite and run it to green **before** starting fixes; record the baseline commit. Existing tests (`uv run pytest`, 25 passing) are the first layer; new tests fill coverage gaps around code paths the fixes will touch.
- Do not weaken tolerances to make a fix pass. If an intended fix changes a protected output, update the specific snapshot/allowlist entry and document the reason in the test diff and study/CHANGELOG as required by the versioning policy.
- Each test below uses fixed seeds, no network/Blender dependency (fake `bpy`/fake Blender where needed), and no pixel comparisons except PNG signature/non-empty checks already used by the tracked fixture test.

## Regression test catalog

### R01 — Existing synthetic known-truth cases remain exact

- **Protects:** geometry, homography/similarity camera correction, rigid motion, gap-angle signs, CSV output, point-report zero-error behavior, frame/time semantics for synthetic inputs.
- **Location:** existing `tests/e2e/test_synthetic_analysis.py` parametrized cases (`SIMPLE_CASE`, `ANGLE_CASES`, `CAMERA_SHAKE_CASES`), plus retain the dedicated static-tilt and perspective tests.
- **Invariants:** For all ideal and similarity-shake cases and both methods, movement rows match `expected_movement` within `2e-3 mm/deg` and `1e-4 s`, exactly 180 rows, zero automatic exclusions, all 16 points present with `excluded=no`, `error_mm≈0` (`abs=2e-3`), coverage `100%`, required output files exist. For perspective realistic/stress cases, homography remains at CSV rounding (`max error≤2e-3`), similarity stress error/ratio ranges in Study 08 remain satisfied, and frame/centre-anchoring properties hold.
- **Warning adjustment rule:** if a fix intentionally adds a geometry/extrapolation warning to `SIMPLE_CASE` (T09), change the existing `"WARNING:" not in summary` assertion to allow only that named warning class while still forbidding uncertainty, exclusion, and numerical warnings; do not disable warning assertions globally.
- **Snapshot rule:** if T18 changes the static-tilt camera convention, update Study 03/test thresholds only after pre-registration/justification; all non-static-tilt cases must remain within the existing tolerances.

### R02 — Core geometry and camera-correction invariants

- **Protects:** fixes to exclusion/uncertainty/jitter must not alter math primitives or transform direction.
- **Location:** `tests/unit/test_analysis_geometry_regression.py`, marker `unit`.
- **Tests:** `fit_similarity` recovers exact random complex similarity transforms (`<1e-12`); `fit_homography` recovers exact random projective maps and their inverses (`<1e-9`), including the normalized DLT direction `frame → template`; applying the fitted homography to reference points maps them to template and applying the same mapping to moving points matches an independently composed homography; `fit_rigid` exact weighted Procrustes reproduces known rotation/translation for equal and very unequal weights and beats/equals perturbed solutions in the weighted objective; complex rotation sign is positive clockwise for y-down image coordinates; gap-axis projections recover signs/values for angles `0, ±45, 90, -90` including the `across_axis` flip toward the moving centroid.
- **Currently:** passes on baseline; add before touching `fit_*`, `camera_correction`, or gap-axis code.

### R03 — Statistics, CSV schema, and summary consistency remain intact

- **Protects:** report/stats changes for T12/T13/T06 must not break CSV contracts or silent-line assembly.
- **Location:** `tests/e2e/test_analysis_contracts.py` or `tests/unit/test_analysis_reporting.py`, markers `synthetic`/`unit`.
- **Invariants:** `relative_movement.csv` header is exactly `frame,time_s,sliding_mm,opening_mm,total_mm,rotation_deg`; only used frames appear in chronological order; for every row `total_mm == hypot(sliding_mm, opening_mm)` within CSV rounding; means of sliding/opening/rotation over used rows are zero within rounding; summary peak-to-peak/RMS/total-max/total-RMS/largest-pair-distance/drift recomputed from CSV match summary within displayed rounding on `SIMPLE_CASE` and clip 1 fixture; rotation is unwrapped before mean subtraction; summary always contains source/method/config/base-frame/frames-used/exclusions/uncertainty/movement sections (including the total-distance line; guard the previously fixed silent zip truncation); output file set/layout and PNG signatures/nonempty sizes match contract for both methods; result directory overwrite behavior is idempotent.
- **Currently:** passes on baseline; summary wording/period/drift lines may gain qualifications for T12/T13, but numeric CSV/stat invariants must remain.

### R04 — Spectrum math remains unchanged by reporting fixes

- **Protects:** T12/T13 changes should affect period resolution/drift reporting, not FFT normalization/interpolation.
- **Location:** `tests/unit/test_analysis_spectrum_regression.py`, marker `unit`.
- **Tests:** pure 10 s, 1 Hz, amplitude 2.5 sinusoid plus linear trend yields peak frequency 1.0 Hz and amplitude within 1% of 2.5 (current 2.5001); Hann/8× zero-padding grid has expected length/frequency spacing; linear detrending removes a pure slope; NaN gap interpolation matches a direct `np.interp`/FFT reference within tolerance and still peaks at the known tone; a signal with true 5 s period over 6 s has full-band spectral peak near 0.2 Hz while the `f >= 2/T` search band peaks near the boundary (documenting why T12 reporting must change, without altering `spectrum()` math).
- **Currently:** passes on baseline (short-clip full-band observation is the pre-fix diagnostic for T12).

### R05 — Weighting scheme structural invariants

- **Protects:** T11 bias correction must not break weighting normalization/cap/fallback or smooth-motion detection.
- **Location:** `tests/unit/test_analysis_weights_regression.py`, marker `unit`.
- **Tests:** weights are finite, positive, sum to 1 for normal inputs; `max(weight)/min(weight) <= MAX_WEIGHT_RATIO=10`; noiseless rigid translation+rotation yields floor/equal weights within numerical tolerance; synthetic heteroscedastic noise preserves ordering (true clean group receives more total weight than true noisy group) and floor cap engages; inputs with fewer than ~100 pooled finite second-difference samples return the documented equal-weight fallback and sigma array containing NaNs; unused frames (`NaN` columns) do not crash the estimator; smooth common-mode motion is removed by median subtraction (noiseless case).
- **Currently:** passes on baseline; do not lock the biased absolute `sigma` values here (T11 covers unbiasedness separately).

### R06 — Automatic exclusion and frame-usability behavior on normal cases

- **Protects:** T04/T05/T14/T15 fixes must preserve intended exclusion behavior, caps, and frame rules.
- **Location:** `tests/unit/test_analysis_exclusion_regression.py` and `tests/e2e/test_analysis_contracts.py`.
- **Tests:** clean noiseless cases have zero exclusions; a single time-varying bad reference track (ramp over all frames) is excluded and the recovered moving motion matches truth; a single time-varying bad moving track is excluded with the bad track marked `excluded=yes`; two equally bad moving tracks are not silently replaced by a good-point exclusion (current masking behavior may improve but must never exclude a good point; assert any excluded name is among the known bad tracks); `--keep-all` yields zero automatic exclusions even with the bad track; `--exclude` removes named tracks from the fit and movement result must equal a run where those tracks are absent from the CSV; excluded points remain at most `MAX_EXCLUDED=2` per fragment and active counts never drop below `MIN_REF_POINTS`/`need_ref` for homography/similarity or `MIN_MOV_POINTS=6`; frames missing an active reference or having fewer than 6 active moving points are absent from `relative_movement.csv`; a reference exclusion loop error for too few common frames still exits cleanly with the documented message; natural sorting (`ref_10` after `ref_9`) and ignored non-`ref_`/`mov_` track names unchanged.
- **Currently:** passes on baseline (single-bad exclusion confirmed; two-bad masking was reproduced as current behavior and should be guarded against regressing to good-point exclusions).

### R07 — Held-out uncertainty and clean-case warning invariants

- **Protects:** T06/T07/T08 changes must not fabricate uncertainty/warnings on exact data or change held-out selection semantics unexpectedly.
- **Location:** `tests/unit/test_analysis_uncertainty_regression.py` and e2e.
- **Tests:** noiseless synthetic cases report zero (rounded) held-out deviation/uncertainty and no uncertainty warnings; the held-out set is the 1–2 active reference points furthest toward the moving centroid (test with a contrived reference layout where near-gap points are known); held-out prediction uses the same fit mapping and mean-removes each held point's deviation; with 6 active reference points homography holds out 1 and with 8 holds out 2; `uncertainty` summary remains present and labels direction/95% values; adding moving-point uncertainty for T07 must leave exact/noiseless cases at zero (or explicitly noise-floor-free) and must not change the CSV movement columns.
- **Currently:** passes on baseline; expected intentional change is added non-zero uncertainty/warnings on noisy/blind-spot cases, not on noiseless control cases.

### R08 — Tracked clip 1 characterization baseline

- **Protects:** fixing findings must not silently change real-data movement results or fixture contracts; any numerical change must be visible and justified.
- **Location:** existing `tests/e2e/test_tracked_analysis.py` plus new `tests/e2e/test_clip01_regression.py`, markers `tracked, clip01`.
- **Invariants:** For both methods on the committed trimmed fixture, all 658 movement rows match baseline within existing `2e-3` tolerances; output files match exact list; summary metadata/config/reference frame remain correct; summary statistic lines still equal values recomputed from CSV (R03); point-report rows remain 16 with same ordering/group/coverage/exclusion states; weights sum to 1 and respect cap; all jitter/weight/error values remain within the existing snapshot tolerance **unless a finding explicitly targets that field** (T05/T11 may change jitter/weights; T06/T09/T10 may add warnings/uncertainty diagnostics). Record a baseline copy of `relative_movement.csv` hashes/aggregate metrics before fixes; after fixes, any movement difference beyond tolerance must be reviewed and tied to a documented algorithmic change and revalidated study version, not silently accepted by loosening tolerance.
- **Currently:** passes on baseline; expected intentional changes are limited to warning/diagnostic/uncertainty/jitter fields identified by findings; movement values should ideally stay unchanged.

### R09 — CLI, config, and failure-path contracts

- **Protects:** report/error handling changes (T01/T03/T14/T15) must not alter normal CLI behavior.
- **Location:** `tests/e2e/test_analysis_cli_contracts.py`, marker `synthetic`/`contract`.
- **Tests:** default config path resolution (`clip01_points.csv -> clip01_config.json`, stripping only trailing `_points`); `--config` overrides all input files; missing/unknown/missing-key/non-object/bool/non-finite/non-positive config values fail with readable message and exit code 1; `.blend` input is rejected with extract-tracks hint; missing file/wrong extension fail cleanly; unknown `--exclude` names fail; too few `ref_`/`mov_` tracks fail for homography (`ref<6` or `mov<6`) and similarity (`ref<3`/`mov<6`); no frame all points, fewer than 10 common reference frames, and fewer than 10 usable output frames produce the documented clean errors; multi-file run continues after one failure and final exit status is 1; successful runs print summary and write expected result folder; `--keep-all`/`--exclude`/`--method` flags remain accepted.
- **Currently:** code-review/pass baseline; add as explicit tests before changing CLI/reporting paths.

### R10 — Extraction host and exporter regression (excluding T02 time-origin fix)

- **Protects:** T02/T03 changes must not alter coordinate conversion, CSV schema, track export selection, or host failure behavior.
- **Location:** `tests/extraction/test_blender_exporter_regression.py` and `test_extraction_cli_regression.py`, marker `extraction`.
- **Fake-`bpy` exporter tests:** `x_px=(co_x+offset_x)*width` and `y_px=(1-co_y-offset_y)*height` with nonzero `track.offset`; muted markers omitted; all tracks in all tracking objects of the first movie clip exported, extra movie clips ignored (current behavior); header/column order and 4-decimal coordinate formatting unchanged; `clip.fps` used when nonzero and scene `render.fps/render.fps_base` fallback when clip fps is 0/absent; `clip.size==0` raises clean RuntimeError; missing `--` output argument fails cleanly; frame numbers preserved in output (time values only updated by T02).
- **Host fake-Blender tests:** `BLENDER` env override and PATH lookup; command uses `-b <blend> --python-exit-code 1 --python <bundled exporter> -- <target>`; nonzero Blender exit or missing output causes readable failure with last stdout/stderr lines; successful fake Blender writes next to `.blend` as `<stem>_points.csv`, replaces stale CSV (guard after T03 error-path change), prints summary with ref_/mov_ counts, frame range, ignored track names, and warnings for fewer than 6 tracks/empty file; `.blend` suffix filter rejects `.blend1`; multiple input files continue after failure and exit 1.
- **Currently:** passes baseline for normal paths (some behavior newly tested); T02 will intentionally change only `time_s` expectation in the failing-first exporter test, not these coordinate/format invariants.

### R11 — Deterministic randomized property checks (fronto-parallel plane)

- **Protects:** future refactors/method fixes must not break general planar geometry beyond the committed cases.
- **Location:** `tests/unit/test_planar_properties.py`, marker `unit`/`synthetic`.
- **Tests:** For several fixed RNG seeds, generate random noncollinear planar point layouts in a plausible image region, random gap angles, random world-plane rigid translation+rotation of moving points (small enough to stay in frame), and either (a) identity static camera or (b) a random similarity camera transform (translation/rotation/zoom) or (c) a random fronto-parallel planar homography camera transform (reference frame identity at t=0, later frames project through random homographies with all points in front of horizon). Assert homography/similarity recovers world-plane truth within tight tolerance in cases (a)/(b), and homography recovers truth in (c) while similarity may show bias; assert no automatic exclusions/warnings for clean data (except any intentionally added geometry warning if its condition is triggered; choose well-spread layouts that should not trigger geometry warnings). This guards refactors of `fit_homography`/`fit_similarity`/`camera_correction`/`rigid_motion` without relying only on hand-designed fixtures.
- **Currently:** should pass baseline on well-conditioned layouts; verify before adding to suite and keep tolerances at CSV-rounding level.

### R12 — Input-order and ignored-track invariance

- **Protects:** fixes to reporting/exclusion/loading must not depend on CSV row ordering or ignored tracks.
- **Location:** `tests/e2e/test_analysis_contracts.py`, marker `synthetic`.
- **Setup:** Take `SIMPLE_CASE` CSV, shuffle all rows with a fixed permutation, add extra ignored tracks (`check_1`, `tape_1`, `crack_ref_1`) with arbitrary values, rewrite CSV; run analysis.
- **Expected:** movement CSV values identical to the unshuffled baseline within exact CSV rounding (or tiny float tolerance), same frames/points, ignored tracks listed in summary/absent from point_report, no extra exclusions/warnings; manual `--exclude` of an ignored/nonexistent name fails only when name absent (existing behavior).
- **Currently:** passes baseline by code inspection; add before modifying loader/track selection/report assembly.

## Intended-change allowlist for fixes

| Fix test in `test_design.md` | Allowed output/behavior changes | Regression tests that must remain green / snapshot updates |
|---|---|---|
| T01 manual exclusion report | `point_report.csv` gains manual rows; `point_quality` panels/series include manual tracks | R03, R06, R09, R12; default-run snapshots (R01/R08) unchanged |
| T02 extraction time origin | `time_s` values in exporter output/CSV contract for 0/1-based clips | R10 coordinate/schema/format invariants; synthetic generator times unchanged; fixture CSV data not regenerated unless intentional |
| T03 extraction preserve CSV on failure | Error path only; successful export behavior unchanged | R10 host tests |
| T04 dropout exclusion frame handling | Exclusion decisions on dropout/bad-track data | R06 normal-case exclusions and caps; R01/R08 clean runs unchanged |
| T05 template-noise false exclusions | Exclusion thresholds/formula and noisy-run decisions | R06 clean/bad-track behavior; R01/R08 clean snapshot exclusions stay none; R08 snapshot update only for allowed fields |
| T06/T07/T08 uncertainty/warnings | Summary uncertainty values/warnings on noisy/low-signal cases; possible new diagnostic fields | R03 arithmetic/schema; R07 noiseless/clean controls; R01 clean tests remain warning-free except allowlisted geometry warning; R08 snapshot warnings/uncertainty updated intentionally |
| T09/T10 geometry/method diagnostics | New warning/diagnostic fields and possibly warning line in tracked fixture summaries | R03 summary sections/CSV invariants; R01 warning-assertion allowlist; R08 warnings snapshot explicit update |
| T11 jitter bias | `jitter_px`/weight values where estimator changes | R05 structural/cap/fallback invariants; R01 point errors/exclusions unchanged; R08 point-report snapshot update reviewed |
| T12/T13 short-clip reporting | Summary period/drift wording or omission/qualification only | R03 CSV/stat arithmetic; R04 spectrum math; R01 movement truth unchanged |
| T14/T15 numerical guards | Error messages/no warnings/clean failure on degenerate or exact-fit inputs | R06 normal exclusions; R09 error-path contracts; R01/R08 normal outputs unchanged |
| T16 nonzero rotation test | None (regression guard) | Added alongside R01/R02; must pass pre-fix |
| T18 static-tilt convention | Only if maintainers decide current projection is wrong: static-tilt study/test numbers change | R01 all other synthetic cases unchanged; Study 03 pre-registration/version update required |

## Baseline and post-fix execution protocol

- Write the R01–R12 tests (where implementation allows) before production changes and commit them only after they pass on the unmodified baseline; record the commit hash in the verification folder.
- After each fix group, run the corresponding failing-first tests (`test_design.md`) and all collateral regression tests; any unexpected diff in CSV values, point ordering, schema, file set, CLI error behavior, extraction coordinates, or clean-case warnings is treated as a regression.
- Run `uv run pytest` after each group and update study observations/`CHANGELOG.md`/package version according to `AGENTS.md` and `docs/analysis/studies/README.md` when behavior changes; never regenerate tracked fixture snapshots solely to silence a regression test without reviewing and documenting the numeric diff.
