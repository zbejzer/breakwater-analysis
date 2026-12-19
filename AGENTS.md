# Agent Guidelines

Breakwater Analysis is a small Python toolkit that extracts tracked points from Blender projects and analyses relative in-plane movement of two breakwater fragments.

Detailed documentation lives in `docs/analysis/` and `docs/extraction/`; this file records repository-wide conventions and the current implementation status so future changes stay consistent.

## Repository map

- `src/breakwater_analysis/analysis/` — analysis CLI and implementation (`cli.py`, currently one main implementation file).
- `src/breakwater_analysis/extraction/` — Blender extraction package: `cli.py` (host-side CLI), `blender_exporter.py` (executed inside Blender), `__main__.py` (`python -m breakwater_analysis.extraction`).
- `tests/e2e/test_tracked_analysis.py` — regression tests against the committed tracked clip 1 fixture.
- `tests/e2e/test_synthetic_analysis.py` — known-truth synthetic e2e tests.
- `tests/fixtures/tracked/clip01/` — committed real tracked-data fixture, config, README, and expected JSON snapshots.
- `tests/fixtures/synthetic/` — Python synthetic case specifications only; no generated data.
- `tests/synthetic/generator.py` — pure synthetic data/truth generation; no visual dependencies.
- `tests/synthetic/visuals/` — shared preview rendering (`scene.py`), static PNG (`static.py`), and GIF (`animation.py`).
- `tests/conftest.py` — pytest option/fixture for `--generate-previews`.
- `tests/README.md` — detailed testing conventions; read it before modifying tests.
- `docs/analysis/theory.md` — measurement model and mathematics.
- `docs/analysis/architecture_analyze_breakwater.md` — current analysis data flow.
- `docs/analysis/output.md` — current analysis output files, input/config contract, assumptions, and limitations.
- `docs/analysis/real_world_assumptions.md` — measured real-clip assumptions (field area/scale, distances, speeds, camera and relative motion) used to configure synthetic tests.
- `docs/analysis/studies/` — one Markdown file per validation study (truth definition, setup, expectation, results, conclusion) plus study/versioning conventions in `README.md`.
- `docs/extraction/architecture_extract_tracks.md` — Blender export flow and CSV schema.
- `CHANGELOG.md` — versioned record of project changes.
- `ROADMAP.md` — currently planned developments; this is the only document describing future/not-yet-implemented work.

## Commands

```bash
uv sync
uv run pytest
uv run pytest -m synthetic
uv run pytest -m tracked
uv run pytest -m clip01
uv run pytest -m synthetic --generate-previews
uv run pytest -m synthetic -k "simple or angle_45" --generate-previews
uv run pytest -m synthetic -k camera_shake --generate-previews
uv run analyze-breakwater clip01_points.csv --config clip01_config.json
uv run extract-tracks clip01.blend
```

Generated synthetic previews/CSVs go under ignored `build/tests/synthetic/<case-id>/`; `real_data/` and `build/` are local/generated and must not be committed.

## Current implementation facts

- The analysis writes the flat layout `results_<stem>/` or `results_<stem>_similarity/` with `relative_movement.csv`, `point_report.csv`, `summary.txt`, and PNG plots; details are in `docs/analysis/output.md`.
- The config loader accepts exactly `pixels_per_cm` and `gap_angle_deg` in JSON and rejects unknown keys. It does not parse tape/crack calibration tracks or `tape_distance_cm`; that work is planned in `ROADMAP.md`.
- Default config discovery: for `clip01_points.csv`, the analysis looks for `clip01_config.json` beside the CSV; `--config PATH` overrides it for all inputs.
- The analysis consumes `ref_*` and `mov_*` tracks (minimum 6 moving points; minimum 6 reference points for homography, 3 for similarity), ignores other names, and reports movement relative to the mean over usable frames.
- Extraction writes `<blend stem>_points.csv` next to the input using Blender headless; `blender_exporter.py` must remain self-contained (standard library + `bpy` only) and is never imported by host code.

## Track and calibration conventions

- `ref_*` points belong to the reference fragment (the side containing the tape); `mov_*` points belong to the moving fragment.
- The current implementation only consumes `ref_*` and `mov_*`; other tracks are exported/ignored for analysis.
- Every clip needs its own config and measurements: orientation, gap angle, pixel scale, and fragment side can differ between clips.
- Do not treat the current homography result as universally reliable when reference points form a narrow strip far from the moving points; compare against similarity and geometry/extrapolation diagnostics before drawing conclusions.
- Planned tape/crack calibration marker conventions and config support are described in `ROADMAP.md`; they are not implemented yet.

## Testing conventions

- Use pytest markers rather than custom test-selection switches: `synthetic`, `tracked`, and `clip01`; select cases with `-m` and `-k`.
- Never redefine synthetic truth to match image-plane projection when testing tilted/perspective views; world-plane motion is the truth and projection effects are model bias to measure.
- Synthetic case specs are committed Python specs in `tests/fixtures/synthetic/`; generated CSVs, PNGs, and GIFs are never committed.
- Previews for non-flat perspective cases overlay a projected world-plane grid (100 mm, cyan) and a nominal camera-plane grid (100 mm/100 px, orange); keep both consistent with the synthetic projection math.
- Pre-register new studies before implementing/running them: create `docs/analysis/studies/NN_*.md` with `Status: Pre-registered`, assumptions, setup, and expected results/pass criteria; after running, fill observations without editing the original expectation (add an amendment note if the hypothesis changes).
- Synthetic tests generate data into pytest `tmp_path`; previews are generated only when `--generate-previews` is passed, and only once per case per pytest session.
- Keep `tests/synthetic/generator.py` pure (stdlib/math/data only) and keep visual rendering in `tests/synthetic/visuals/`; do not duplicate scene/camera geometry between static and animated previews.
- The tracked clip 1 fixture is committed real data and cannot be regenerated from code; expected JSON files are regression snapshots from the current implementation, not independent physical ground truth.
- Extraction is not covered by automated tests; do not assume it is covered.
- See `tests/README.md` for full test commands, case IDs, tolerances, and adding-new-case instructions.

## Documentation and code style

- All documentation except `ROADMAP.md` describes the current implemented state of the project. `ROADMAP.md` is the only place for planned or not-yet-implemented work; when implementing a roadmap item, update current-state docs and remove or mark the roadmap item complete.
- Program versioning: keep `pyproject.toml` and `src/breakwater_analysis/__init__.py` versions synchronized and record changes in `CHANGELOG.md`. Bump the minor version for changes that can alter numerical results, point selection, config/output contracts, or recorded study observations; bump patch for docs/tests/preview-only or non-result changes. Record the validated program version in every study and rerun affected studies before claiming they match a new version.
- Markdown paragraphs and list items should each occupy a single line; avoid hard-wrapping prose.
- Keep documentation current when behavior changes, and put detailed design rationale in `docs/` rather than bloating this file.
- Prefer small, cohesive functions and native library/pytest features over custom reimplementations.
- Keep generated/local artifacts (`build/`, `real_data/`, caches) out of git.
