# Validation studies

This folder records empirical studies of the analysis pipeline. Each study is a separate Markdown file so its history and revalidation status are easy to review. All files here describe current observations unless a study explicitly records a historical comparison or an outdated-version note.

## Real-world assumptions

- `../real_world_assumptions.md` records measured real clip-1 field size, distances, reference-track camera motion, sliding-vs-opening dominance, and the configuration targets used by synthetic tests.

## Truth definition

Synthetic ground truth is always the **real world-plane rigid movement of the two fragments in millimetres**. Camera similarity motion, gap rotation, and perspective projection are observation transforms, not truth. A static tilted camera therefore exposes perspective bias in the image-plane analysis instead of changing world truth.

## Study template

Each study uses the following structure:

- **Question** — what was investigated.
- **Status** — `Pre-registered`, `Validated`, `Stale/pending revalidation`, or `Validated (manual observation)`.
- **Program version validated** — the version of the package used for validation.
- **Assumptions and conventions** — model and data assumptions.
- **Setup and input** — case specs, fixtures, or real clips used.
- **Expectation** — expected outcome stated before interpreting results.
- **Observed results** — measured numbers/tables from the current program.
- **Interpretation** — what the results mean and what they do not prove.
- **Conclusion and follow-up** — current conclusion and any open questions (planned work belongs in `ROADMAP.md`).
- **History and rationale** — brief bullets explaining superseded choices, why the current form was chosen, and honest deviations from expectations; detailed chronology belongs in git history and `CHANGELOG.md`, with no commit IDs in docs.

## Pre-registration workflow

1. **Before implementing or running a new study**, add `NN_name.md` with `Status: Pre-registered`, `Question`, `Assumptions and conventions`, `Setup and input`, and `Expected results and pass criteria`. Commit this expectation before observing data where practical.
2. Implement/run the test, then fill `Observed results`, `Interpretation`, and `Conclusion` without rewriting the pre-registered expectation.
3. If results contradict the expectation or the configuration/hypothesis changes, record the revision and deviation succinctly in the study History and rationale note; detailed chronology is available from git history. Do not silently rewrite current expected criteria to match unexpected results.
4. Update `Status`, `Program version validated`, the study index, `CHANGELOG.md`, and package version according to the versioning policy.

## Program versioning policy

- The package version lives in both `pyproject.toml` and `src/breakwater_analysis/__init__.py`; keep them synchronized and record user-visible changes in `CHANGELOG.md`.
- While the project is pre-1.0, apply semantic versioning pragmatically:
  - **MINOR** (`0.x.0`): any change that can alter numerical analysis results, point filtering/exclusion, camera correction, config defaults/keys, output files/schemas, or observations recorded in these studies.
  - **PATCH** (`0.x.y`): documentation, tests, preview-rendering fixes, refactors, or bug fixes that do not change numerical results or observable contracts.
  - **MAJOR** (`1.0.0`+): incompatible data/config/output/CLI contract changes once the project reaches a stable contract.
- Every study records `Program version validated`. When a result-affecting change is made, bump the minor version, rerun the relevant tests/studies, and update the study's validated version (or explicitly mark it stale/pending revalidation).
- Version bumps do not replace revalidation: passing tests are required before claiming a study matches a new version.

## Current study index

| File | Scope | Status | Program version validated |
|---|---|---|---|
| `01_ideal_synthetic_baseline.md` | Simple and gap-angle synthetic cases, native 1080p 16:9 landscape horizontal-gap scene | Validated | 0.2.0 |
| `02_similarity_camera_shake.md` | Simplified real-proportion similarity camera-shake synthetic cases | Validated | 0.2.0 |
| `03_static_tilted_camera.md` | Static tilted camera perspective bias on native 1080p 16:9 landscape horizontal-gap scene | Validated | 0.2.0 |
| `04_real_clip01_method_comparison.md` | Real clip 1: homography vs similarity vs initial reference | Validated | 0.1.0 |
| `05_real_clip01_geometry_and_track_quality.md` | Real clip 1: extrapolation, residuals, weights, track quality | Validated | 0.1.0 |
| `06_real_clip_calibration_and_frame_review.md` | Manual review of real clip first frames and calibration fit | Validated (manual observation) | 0.1.0 |
| `07_perspective_camera_shake.md` | Fronto-parallel reference with native 1080p 16:9 landscape horizontal-gap centre-anchored realistic perspective shake | Validated | 0.2.0 |
| `08_perspective_tilt_stress.md` | 20× stronger-tilt perspective stress case (originally 10×) and error-scaling data | Validated | 0.2.0 |

## Reproduction

```bash
uv run pytest -q tests
uv run pytest -m synthetic -k "static_tilt" --generate-previews
uv run pytest -m synthetic -k camera_shake --generate-previews
uv run pytest -m synthetic -k perspective_camera_shake --generate-previews
```

Generated previews and CSVs are written under ignored `build/tests/synthetic/<case-id>/`.
