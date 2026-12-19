# Test design for methodology verification fixes

Purpose: define the concrete tests to add before fixing the findings in `methodology_verification_findings.md`. Tests marked **FAILS NOW** must be written and observed failing for the stated reason before production fixes are made; tests marked **PASSES NOW** are regression guards for behavior already verified. All randomness must use fixed seeds and tests should avoid tolerances wider than the failure being detected.

## Suggested test locations and helpers

- Unit tests for pure functions can live in `tests/unit/` and import `breakwater_analysis.analysis.cli` (adjust imports if the roadmap modularization moves functions); register `unit` and `extraction` pytest markers in `pyproject.toml` if these are added as new marker groups.
- E2E contracts/noise tests can live in `tests/e2e/test_analysis_contracts.py` and `tests/e2e/test_noise_validation.py`; extraction tests in `tests/extraction/test_extraction.py` with fake `bpy`/fake Blender fixtures.
- Add a deterministic test helper `add_gaussian_noise(case, ref_sigma_px=0.0, mov_sigma_px=0.0, seed=...)` that adds independent `N(0, sigma²)` noise to both coordinates of each selected track, including the base frame; this helper is test-only and must not alter the committed synthetic generator unless noisy cases are promoted to fixture specs.
- Add a summary parser/helper for the lines under `Movement of the moving fragment`, `Measurement uncertainty`, and `WARNING:` so tests assert semantics rather than exact punctuation.
- Failing-first order: add all **FAILS NOW** tests in one commit and run them to record failures (`uv run pytest <selection>`) before changing production code; then fix one finding group at a time and rerun the mapped tests.

## Failing-first tests

### T01 — Manual exclusions remain visible in `point_report.csv` (contract)

- **Target finding:** Confirmed bug: manual `--exclude` tracks disappear from `point_report.csv` despite `output.md` saying manual exclusions are marked `excluded=yes`.
- **Location:** `tests/e2e/test_analysis_contracts.py`, marker `synthetic` (or `contract`).
- **Setup:** Generate noiseless `SIMPLE_CASE` in `tmp_path`, run the analysis CLI with `--exclude mov_1,ref_3`.
- **Expected after fix:** `point_report.csv` has 16 rows (all 8 `ref_*` and 8 `mov_*`); `mov_1` and `ref_3` are present with `group` `moving`/`reference`, `excluded == "yes"`, `frames_tracked_pct == 100.0`, `jitter_px`/`weight` empty, and a finite numeric `error_mm` residual against the final fit (matching the existing automatic-exclusion reporting convention); summary still contains `Excluded by you: mov_1, ref_3`; movement rows match the same run without those tracks.
- **Current failure:** `point_report.csv` has 14 rows and contains neither `mov_1` nor `ref_3` (confirmed by running the CLI).
- **Optional companion check:** after reporting is factored, assert the per-point series passed to `point_quality.png` includes manual excluded names (or add a diagnostic JSON list); PNG pixel comparison is not required.

### T02 — Extraction time origin for 0-based and 1-based clip frames

- **Target finding:** Confirmed bug: `blender_exporter.py` writes `time_s = (m.frame - 1)/fps` and assumes 1-based clip frames; the real raw export has first unmuted frame `0` and produces `-0.0333 s`.
- **Location:** `tests/extraction/test_blender_exporter.py`, marker `extraction`.
- **Setup:** Create a temporary fake `bpy.py` on `PYTHONPATH` and execute `blender_exporter.py -- out.csv` in a subprocess (or import and call `main()` with patched `sys.argv`). Fake movieclip A: `size=(1080,1920)`, `fps=30`, clip/scene frame origin `0` (include the Blender-appropriate origin attribute in the stub, e.g. `frame_start=0`), one tracking object with track `ref_1` markers at frames `-1` muted, `0`, `1`, `2` unmuted and `track.offset=(0,0)`. Fake movieclip B: origin `1`, markers `1`, `2`, `3`.
- **Expected after fix:** Both clips write `time_s` values `0.000000`, `0.033333`, `0.066667`; muted marker is omitted; `x_px=(co_x+offset_x)*width`, `y_px=(1-co_y-offset_y)*height`; header is exactly `frame,time_s,track,x_px,y_px`; frame numbers remain the original marker frame numbers. The fix must define and document the origin rule (prefer clip/scene first frame or explicit clip frame range rather than min tracked marker, which would shift when earlier points are muted/missing).
- **Current failure:** Clip A writes `time_s=-0.033333` for frame `0` (and clip B writes correct offset only by accident of assuming 1-based frames); the first case fails the expected `0.0`.

### T03 — Extraction must not delete an existing CSV when Blender cannot run

- **Target finding:** Lower-severity extraction robustness: `export_blend` unlinks the previous `_points.csv` before confirming Blender is runnable/export succeeds.
- **Location:** `tests/extraction/test_extraction_cli.py`, marker `extraction`.
- **Setup:** In `tmp_path`, create a dummy `clip.blend` and an existing `clip_points.csv` containing sentinel text. Set `BLENDER` to a nonexistent executable (and separately to a fake executable that exits nonzero without writing), call the extraction CLI.
- **Expected after fix:** CLI exits nonzero with a clear error and the pre-existing `clip_points.csv` contents are preserved (or, if maintainers intentionally define failure as removing stale output, the test must explicitly assert a warning and the chosen contract; preservation is recommended to avoid data loss). Also test a successful fake Blender run replaces the old CSV and prints the summary.
- **Current failure:** `target.unlink(missing_ok=True)` runs before `subprocess.run`, so the sentinel CSV is destroyed when the executable is missing/fails.

### T04 — Dropout-dependent moving exclusion cannot select a good point

- **Target finding:** Confirmed bug: `rigid_misfit`/`pick_by_removal` uses candidate-dependent frame sets (`need=MIN_MOV_POINTS`), so a candidate removal can discard frames containing bad tracks.
- **Location:** `tests/unit/test_exclusion.py`, marker `unit`.
- **Setup:** Construct a deterministic `S` (`7` template points on a noncollinear grid `T`, `20` frames) representing a clean rigid motion `a=exp(i·0.01·t)`, `b=2t+i·t`; on frames `10..19` add deterministic large noise (e.g. `5*(1+i)` or seeded Gaussian) to point index `1`, and set point index `6` to `NAN` on those frames; rest exact. Call `cli.rigid_misfit(S, T)` for the full group and each leave-one-out candidate, then `cli.pick_by_removal(list(range(7)), lambda g: cli.rigid_misfit(S[g], T[g]))`.
- **Expected after fix:** Candidate misfits are computed on a common, documented frame set (or otherwise normalized so candidate removal cannot benefit by dropping noisy frames); the selected removal is either the truly bad point `1` (preferred when common frames contain its noise) and never the good point `4`; specifically assert `result_name in (None, 1)` and that removing any good point (e.g. index `4`) does not yield an artificial near-zero misfit via frame dropping. Add an equivalent end-to-end CSV case only if the chosen fix detects the bad point from complete frames; otherwise assert no good track is marked `excluded=yes`.
- **Current failure:** Direct reproduction gives `pick_by_removal` result `(4, ...)`; removing good point `4` makes noisy frames drop below 6 points and yields misfit `~1e-14`, while bad point `1` is not selected reliably.

### T05 — Homogeneous noise must not trigger false automatic exclusions

- **Target finding:** Confirmed false-exclusion consequence of template-noise inflation in misfit formulas and heuristic thresholds.
- **Location:** `tests/e2e/test_analysis_contracts.py` or `tests/e2e/test_noise_validation.py`, marker `synthetic`/`noise`.
- **Setup:** Generate `SIMPLE_CASE` and add seeded independent Gaussian noise `0.5 px` per coordinate to both coordinates of all tracks (`seed=3` currently reproduces; generate with the test helper including base frame). Run homography CLI.
- **Expected after fix:** `Points excluded automatically: none` and every `point_report.csv` row has `excluded == "no"`; no good track is treated as an outlier solely because the whole group fits above the 0.5 px threshold. Add an ensemble requirement over e.g. 10 fixed seeds at noise levels `0.12`, `0.25`, `0.35`, `0.5 px`: zero automatic exclusions when all tracks are homogeneous good tracks (after fix, thresholds/estimator must be calibrated for two-sided base/current noise or robust to it).
- **Current failure:** With `seed=3`, the current CLI automatically excludes `ref_5` (`without it the other reference points fit 1.4x better (0.20 to 0.15 mm)`), despite all tracks being statistically identical.
- **Estimated misfit check (diagnostic/lock only after contract choice):** If the fix changes misfit estimators to estimate per-frame tracker σ under two-sided noise, add a unit test with fixed template noise σ and independent frame noise σ expecting reported σ within ±10%; current `correction_misfit`/`rigid_misfit` return ~1.43σ for similarity/rigid (and ~1.6σ on the narrow reference grid with homography) when both template and current are noisy. If the fix instead only recalibrates thresholds, assert the threshold/reason behavior rather than changing estimator output semantics.

### T06 — Reported uncertainty must be calibrated at moving-point extrapolation

- **Target finding:** Major limitation: held-out reference uncertainty underestimates homography extrapolation error at moving points (reported 0.046 mm opening vs actual 0.207 mm RMS / 0.605 mm mean max under 0.12 px reference noise in the review).
- **Location:** `tests/e2e/test_noise_validation.py`, marker `synthetic`/`noise`.
- **Setup:** `SIMPLE_CASE`, add independent Gaussian noise `σ=0.12 px` to all reference and moving coordinates for fixed seeds `0..4`; run homography and similarity CLI; compute per-frame errors against `case["expected_movement"]`; parse reported opening/sliding RMS uncertainties and the 95th-percentile error.
- **Expected after fix:** Report an uncertainty evaluated at the moving-fragment coordinates (or a clearly named propagation of reference covariance/leverage; may be a new summary/JSON field) that satisfies, for both channels and ensemble means, `actual_rms_error <= 2.0 * reported_rms_uncertainty` and `max_frame_error <= 3.0 * reported_95_uncertainty`; similarity should also remain calibrated. For the current geometry/noise, homography opening uncertainty should be materially larger than the near-gap held-out reference uncertainty (e.g. comparable to the ~0.2 mm actual error, not ~0.05 mm).
- **Current failure:** Homography mean actual RMS opening error is `~0.21 mm` vs reported opening uncertainty `~0.046 mm` (ratio ~4.6); mean max opening error `~0.61 mm` is far above `3×` the current 95% bound; no warning fires. Similarity passes at ~0.03 mm.

### T07 — Moving-fragment tracker noise must contribute to uncertainty

- **Target finding:** Major limitation: reported uncertainty only uses reference points and omits moving-point tracker noise; with noiseless reference points it reports `0.00 mm` while output movement is noisy.
- **Location:** `tests/e2e/test_noise_validation.py`, marker `synthetic`/`noise`.
- **Setup:** `SIMPLE_CASE` with noiseless reference tracks and independent Gaussian noise `σ=0.5 px` on all moving tracks (fixed seed 0); run homography and similarity CLI.
- **Expected after fix:** Reported movement uncertainty is positive and finite (`> 0.01 mm` for this noise) and the actual frame-wise movement RMS error is bounded by `2×` the reported RMS uncertainty (or the report explicitly states moving-tracker contribution separately); also verify the report does not claim zero uncertainty when moving tracks are noisy.
- **Current failure:** Both methods report `opening direction 0.00 mm RMS, sliding direction 0.00 mm RMS` when references are noiseless, while output movement has nonzero noise-induced error; no moving-fragment noise diagnostic exists.

### T08 — Warning fires when extrapolated/reference noise rivals weak signal

- **Target finding:** Major limitation: warning rule compares movement RMS only to underestimated held-out reference uncertainty; weak opening signal under reference noise gets no warning.
- **Location:** `tests/e2e/test_noise_validation.py`, marker `synthetic`/`noise`.
- **Setup:** Replace `SIMPLE_CASE` with `opening_amplitude_mm=0.2` (keep sliding 2.5 mm), add independent Gaussian `σ=0.12 px` noise to reference tracks only (seed 0), run homography CLI.
- **Expected after fix:** Summary emits a `WARNING:` naming opening/unreliable movement (e.g. matches `WARNING:.*opening`), because actual extrapolated opening uncertainty is comparable to/larger than the weak opening signal; with the current code opening RMS ~0.22 mm is compared to `2×0.05=0.10 mm`, so no warning is emitted despite ~0.2 mm error.
- **Current failure:** Confirmed current summary has no `WARNING:` line at all for this case (only uncertainty 0.05/0.12 mm and movement RMS 0.22/1.72 mm).

### T09 — Geometry/extrapolation diagnostic warns on narrow reference support

- **Target finding:** Major limitation / roadmap reliability requirement: homography extrapolation risk from reference geometry is not surfaced in summary, even on clip 1 (`Study 05`).
- **Location:** `tests/e2e/test_analysis_contracts.py` or `tests/e2e/test_geometry_diagnostics.py`, marker `tracked, clip01`.
- **Setup:** Run the homography CLI on the committed `tests/fixtures/tracked/clip01/` fixture (do not regenerate; use temp copy).
- **Expected after fix:** Summary/clean diagnostic emits an explicit geometry/extrapolation warning (regex e.g. `WARNING:.*(extrapolat|geometry|condition|reference)`), and the diagnostic reports a leverage/conditioning or moving-region uncertainty estimate showing the moving region is less constrained than the near-gap reference points; if the fix chooses not to warn on clip 1 because its metric falls below threshold, the test should instead assert the diagnostic exposes the metric and that the metric exceeds its documented threshold (define the threshold in the fix and test contract).
- **Current failure:** Current homography and similarity summaries on clip 1 contain `warnings == []` and only the near-gap held-out uncertainty line; no geometry/extrapolation metric or warning exists.

### T10 — Homography/similarity disagreement is surfaced

- **Target finding:** Major limitation: real clip 1 homography and similarity opening/rotation disagree (Study 04/05) and CLI defaults to homography with no comparison warning; roadmap clean contract requires reliability flags.
- **Location:** `tests/e2e/test_analysis_contracts.py`, marker `tracked, clip01`.
- **Setup:** Run both `--method homography` and `--method similarity` on the same clip 1 fixture copy. Compute opening/sliding/rotation correlation or peak disagreement between the two output CSVs; also inspect summary/diagnostic files.
- **Expected after fix:** The analysis surfaces a method-disagreement warning/flag when both methods are comparable (e.g. a combined diagnostic/JSON field `method_comparison.disagreement=true` and/or summary `WARNING: ... homography/similarity ...`); on clip 1 the fixture has opening correlation near zero and RMS/peak differences well above uncertainty, so the flag must be true/present for the default homography output or an explicit comparison command. The test must not rely on silently assuming similarity is ground truth; it asserts disagreement detection, not which method is right.
- **Current failure:** Neither output contains a method comparison, disagreement flag, or warning; the tracked fixture expected JSON has `"warnings": []` for both methods.

### T11 — Jitter estimator bias on known white noise

- **Target finding:** Major limitation: `jitter_weights` returns biased-low σ (~16%) because common-mode median subtraction removes part of each point's noise and pooled-MAD correction is approximate.
- **Location:** `tests/unit/test_analysis_jitter.py`, marker `unit`.
- **Setup:** For 50 fixed RNG seeds, build 8 noncollinear template points and 180 frames with exact rigid motion plus independent Gaussian coordinate noise `σ=0.12 px` on all points; call `cli.jitter_weights(S)`. Also run a smooth-noise-free rigid translation+rotation case (`0.05°` amplitude) as a control.
- **Expected after fix:** Mean estimated per-point σ over seeds is within ±5% of `0.12 px` (or if the estimator is intentionally redefined as a robust relative score rather than absolute σ, its documentation/contract and point_report label must change and the test should assert unbiasedness of the documented quantity); weights remain positive, sum to 1, and honor `MAX_WEIGHT_RATIO=10`; smooth noise-free motion yields σ at/near the documented floor/zero and equal weights.
- **Current failure:** Mean estimated σ for `0.12 px` is `~0.100 px` (`-16.6%`), outside the ±5% band (confirmed across 200 trials); smooth noise-free motion already passes and should remain guarded.

### T12 — Short-clip dominant period must be marked unresolved

- **Target finding:** Reporting issue: `SIMPLE_CASE` truth periods are 5 s and 6 s, but the 6 s clip summary prints an unqualified `dominant period 2.8 s` from the boundary/leakage of the excluded `<2/T` band.
- **Location:** `tests/e2e/test_analysis_contracts.py`, marker `synthetic`.
- **Setup:** Generate noiseless `SIMPLE_CASE` (duration ~6 s, `f_min=2/T≈0.333 Hz`, true spectral peaks at 0.167/0.2 Hz below cutoff), run homography CLI, parse summary movement lines.
- **Expected after fix:** When the full-band spectral maximum lies below `f_min` (or no peak is resolvable above cutoff), the summary must state that the dominant period is `not resolved`/`unresolved`/below cutoff and must not emit an unqualified numeric `dominant period 2.8 s`; if the implementation chooses to print a full-band indicative period, it must include an explicit below-cutoff/invalid marker (define exact acceptable token, e.g. line contains one of `not resolved`, `unresolved`, `below cutoff`, `< 2 cycles`). Test both that no numeric unqualified dominant-period line appears and that a clear resolution status appears.
- **Current failure:** Summary prints `dominant period 2.8 s` for both opening and sliding with no qualification or unresolved marker.

### T13 — Short-clip drift must be qualified or suppressed

- **Target finding:** Reporting issue: a pure 5/6 s sinusoid over 6 s produces summary `Slow drift ... sliding -2.12 mm, opening -1.90 mm` with no qualification, because a linear fit to incomplete cycles is labeled drift.
- **Location:** `tests/e2e/test_analysis_contracts.py`, marker `synthetic`.
- **Setup:** Same noiseless `SIMPLE_CASE` run as T12.
- **Expected after fix:** The summary either omits the drift statistic when the clip lacks two cycles of the dominant/full-band signal or explicitly qualifies it as unreliable/unresolved/short-clip trend (assert the drift line contains a caveat token such as `unreliable`, `unresolved`, `short clip`, or `< 2 cycles`, or is omitted); it must not present a large linear trend for the pure sinusoid as an unqualified slow drift.
- **Current failure:** Summary reports `Slow drift over the clip (linear trend): sliding -2.12 mm, opening -1.90 mm` with no caveat beyond the generic dominant-period sentence.

### T14 — Numerical guards for zero/effectively-zero misfit ratios

- **Target finding:** Lower-severity numerical robustness: `pick_by_removal` divides `base / after`; with a Python-float misfit callable returning `after=0.0` this raises `ZeroDivisionError`, and near-zero real misfits print absurd improvement ratios (e.g. `6.6e12x better`).
- **Location:** `tests/unit/test_analysis_jitter.py` or `tests/unit/test_exclusion.py`, marker `unit`; plus one e2e summary format check on a noiseless bad-point case.
- **Setup A:** Call `cli.pick_by_removal([0,1,2,3], lambda group: 1.0 if len(group) == 4 else 0.0)`. Expected after fix: no exception, returns the selected point with finite/capped metadata and a documented exact-fit representation. Current fails with `ZeroDivisionError` (or, for numpy-float real path, emits divide-by-zero warning and `inf`).
- **Setup B:** Generate noiseless `SIMPLE_CASE` with a single bad moving track ramp (e.g. `mov_1 += 5*t/6`) where after removal residual is essentially zero; run CLI and parse the automatic exclusion reason. Expected after fix: no `RuntimeWarning`/`inf`/absurd ratio; reason is finite/capped or says `exact fit` (e.g. no numeric ratio > `1e6`). Current summary prints `6695633140675.0x better (0.19 to 0.00 mm)`.
- **Current failure:** Both setups violate the guard contract (Setup A exception / Setup B huge unguarded ratio).

### T15 — Degenerate geometry guards instead of silent NaN

- **Target finding:** Lower-severity robustness: `fit_rigid` divides by `abs(a)` when `a=0` (collapsed/orthogonal point sets) and `fit_homography`/`_normalise` can divide by zero for coincident/collinear inputs; no clean failure message.
- **Location:** `tests/unit/test_analysis_geometry.py`, marker `unit`.
- **Setup:** Call `cli.fit_rigid(T, np.full_like(T, 1+1j), np.ones(len(T)))` for a noncollinear `T` (dst collapsed to one point); call `fit_homography`/`correction_misfit` with all src points identical. Capture warnings/stderr.
- **Expected after fix:** Function raises a clear `ValueError`/`SystemExit` explaining degenerate geometry (or returns a documented, finite no-fit sentinel if API chooses), with no NaN returned silently and no `divide by zero` warnings; caller/CLI reports actionable error. Test asserts exception/sentinel contract and absence of NaN warnings.
- **Current failure:** `fit_rigid` returns `nan` for `a`/`b` with a divide-by-zero RuntimeWarning; coincident homography normalization divides by zero/no guard.

## Conditional and regression tests

### T16 — Nonzero fragment rotation end-to-end (currently passes; add regression)

- **Target finding:** Validation gap: all synthetic expected truth has `rotation_deg=0`; nonzero rotation sign/unwrapping is only verified in review, not committed tests.
- **Location:** `tests/e2e/test_synthetic_analysis.py` or new `tests/e2e/test_rotation.py`, marker `synthetic`.
- **Setup:** Build a noiseless variant of `SIMPLE_CASE` where moving points undergo rigid rotation `φ(t)=0.3°·sin(2πt/5)` (clockwise positive: complex multiply by `exp(+iφ)` in y-down image coordinates) about the moving template centroid `c` combined with the existing sliding/opening centroid displacement: `S_i(t) = exp(+iφ(t))·(p_i − c) + c + (sliding_px(t) + i·(−opening_px(t)))`. Write CSV/config and run analysis.
- **Expected:** `rotation_deg` matches `degrees(φ − mean φ)` within `2e-3°` (sign positive for clockwise), sliding/opening match simple-case truth within `2e-3 mm`, no warnings/exclusions/point errors.
- **Current status:** Review-level custom check passed within `0.0005°`; add committed test to guard future refactors. This is not a failing-first test.

### T17 — Pure math and reporting regression guards (currently pass; add as unit tests if modularizing)

- **Geometry:** exact random-transform tests for `fit_similarity`, `fit_homography` (forward and inverse), weighted `fit_rigid` objective optimality, and gap-axis projections/signs for angles `0, ±45, 90`, plus rotation sign convention.
- **Spectrum:** pure coherent sinusoid (10 s, 1 Hz, amplitude 2.5 plus linear trend) peak amplitude within 1% of 2.5 and peak frequency within bin resolution; existing short-clip issue is covered by T12/T13.
- **Summary arithmetic:** recompute peak-to-peak, RMS, total max/RMS, largest pairwise distance, and drift from `relative_movement.csv` and compare to `summary.txt` within rounding on the clip 1 fixture.
- **Config validation:** reject missing/unknown keys, booleans, non-finite/negative/zero `pixels_per_cm`, non-object JSON; accept finite `gap_angle_deg`.
- **Existing suite:** keep all current synthetic/tracked tests green; update snapshots only for intentional fixes.

### T18 — Static-tilt projection camera model (deferred until convention is fixed)

- **Target finding:** Lower-severity validation-model concern: `world_projection_matrix` uses keystone coefficient `sinθ·cosθ/H` rather than a standard pinhole plane-tilt coefficient (`sinθ/H`/`tanθ/H` depending on height/focal convention); dynamic `perspective_projection_matrix` uses a standard rotation/plane construction.
- **Proposed test:** First document the canonical static pinhole convention (height definition, focal/scale at image centre, sign of tilt). Then add a unit test comparing `world_projection_matrix(WorldCameraSpec(tilt_deg=θ, height_mm=H), ...)` against an independent derivation `K · R_tilt · K0⁻¹` (including centre anchoring/anchor convention) for θ=0°, 20°, ±; assert pointwise agreement to 1e-9 px and identity at 0°, plus small-angle agreement with the dynamic pinhole model when the plane/image centre is anchored.
- **Current status:** Cannot write an unambiguous expected matrix until maintainers choose/document the physical convention; currently the test would fail if the standard `sinθ/H` convention is adopted. Do this before claiming quantitative static-tilt bias numbers; qualitative Study 03 conclusion (both methods share perspective bias) is already covered by the existing test.

## Not directly testable with current inputs (record as follow-up tests)

- **Base-view perspective rectification / world-plane recovery under static tilt:** With only 2-D tracked points on a single plane and no intrinsics/plane calibration, a static tilted view is indistinguishable from an intentionally scaled/skewed world plane from the analysis input alone; the only current test is the existing Study 03 regression documenting bias and lack of warning. A failing-first truth-recovery test becomes possible only after calibration/intrinsics/plane-normal inputs or reference-plane rectification are implemented; at that point synthesize a tilted base view with known camera intrinsics and assert world-plane sliding/opening/rotation recovery within tolerance.
- **Lens distortion, rolling shutter, out-of-plane parallax:** No model or realistic calibration data exists to define an expected correction; tests can be added only after choosing a handling approach (e.g. synthetic barrel-distortion or rolling-shutter case with known truth, or explicit diagnostic/warning contract). Until then, document as unvalidated limitations and include in uncertainty error budget, not as currently failing code tests.
- **Calibration-frame/base-frame scale tie:** Tape/crack calibration markers and config fields are not implemented (`ROADMAP.md` §2); once implemented, add a test where calibration is measured on frame A while base/first-all-tracked frame is B with camera zoom/height change and assert the analysis either uses base-frame calibration or reports a scale mismatch warning.
- **Real Blender integration:** Fake-bpy/fake-Blender tests cover host plumbing and frame/time contract without Blender; add an optional gated integration test (`skipif shutil.which("blender") is None`) that runs the exporter on a tiny .blend fixture if one is ever committed, checking time origin, y flip, mute skipping, and track offsets against the clip editor.
