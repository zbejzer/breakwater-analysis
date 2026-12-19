# Architecture Overview

Breakwater Analysis is a small, pure-Python toolkit with two command-line entry points. It turns Blender motion-tracking data into CSV files, then computes the relative in-plane movement of two breakwater fragments from that data. There are no servers, databases, or network services.

Deeper explanations live in `docs/`:

- `docs/analysis/theory.md` — measurement model and mathematics.
- `docs/analysis/architecture_analyze_breakwater.md` — analysis data flow and contracts.
- `docs/analysis/output.md` — current analysis output files, config, assumptions, and limitations.
- `docs/analysis/real_world_assumptions.md` — measured real-world scene/motion assumptions for test configs.
- `docs/analysis/studies/` — empirical validation studies and versioning policy.
- `docs/extraction/architecture_extract_tracks.md` — Blender export flow and CSV schema.
- `AGENTS.md` — repository and agent conventions.
- `CHANGELOG.md` — versioned project change history.
- `ROADMAP.md` — planned developments only (all other docs describe current state).

## 1. Project Structure

```
breakwater-analysis/
├── pyproject.toml                  # Hatchling build, dependencies, console scripts
├── uv.lock                         # UV lockfile
├── README.md                       # Install and usage guide
├── ARCHITECTURE.md                 # This document
├── AGENTS.md                       # Repository/agent conventions
├── CHANGELOG.md                    # Versioned change history
├── ROADMAP.md                      # Planned developments
├── docs/                           # Analysis/extraction methodology and current output docs
├── tests/                          # E2E tests, tracked fixtures, synthetic generator/visuals
└── src/breakwater_analysis/
    ├── __init__.py                 # Package version
    ├── analysis/                   # Relative-movement analysis
    │   ├── __init__.py
    │   ├── __main__.py             # `python -m breakwater_analysis.analysis`
    │   └── cli.py                  # CLI, reports and plots (single file for now)
    └── extraction/                 # Blender track extraction
        ├── __init__.py
        ├── __main__.py             # `python -m breakwater_analysis.extraction`
        ├── cli.py                  # Host-side CLI and Blender subprocess handling
        └── blender_exporter.py     # Script executed inside Blender
```

Console scripts defined in `pyproject.toml`:

| Command              | Module                                        |
| -------------------- | --------------------------------------------- |
| `extract-tracks`     | `breakwater_analysis.extraction.cli:main`    |
| `analyze-breakwater` | `breakwater_analysis.analysis.cli:main`        |

## 2. System Diagram

```
[.blend project]
      │
      ▼  extract-tracks (headless Blender + blender_exporter.py)
<name>_points.csv
      │
      ▼  analyze-breakwater (numpy, matplotlib Agg)
results_<name>/
  ├── relative_movement.csv
  ├── point_report.csv
  ├── summary.txt
  └── *.png plots
```

## 3. Core Components

### 3.1. `extraction/` (`extract-tracks`)

- Host-side CLI in `extraction/cli.py`; `extraction/__main__.py` also supports `python -m breakwater_analysis.extraction`.
- Runs Blender in background mode (`blender -b ... --python ... -- <target>`) with the bundled `extraction/blender_exporter.py` located via `importlib.resources` and executed inside Blender's Python.
- `extraction/blender_exporter.py` is self-contained (stdlib + `bpy` only) and never imported by host code.
- Uses the environment variable `BLENDER` if set, otherwise `blender` on `PATH`.
- Reads the first movie clip's tracking objects and writes one CSV row per unmuted marker: `frame,time_s,track,x_px,y_px`.
- Output is written next to the input `.blend` as `<stem>_points.csv`.
- Standard library only; no third-party Python dependencies on the host side.

### 3.2. `analysis/` (`analyze-breakwater`)

- Host-side CLI in `analysis/cli.py`; `analysis/__main__.py` also supports `python -m breakwater_analysis.analysis`. Currently a single-module, function-based implementation using `numpy` and `matplotlib` (forced `Agg` backend, no display required).
- Reads `ref_*` and `mov_*` tracks from one or more `_points.csv` files.
- Corrects camera motion using a homography by default (or similarity), fits weighted rigid motion for the moving fragment, and optionally excludes inconsistent points automatically.
- Reads pixels per cm and gap angle from `<blend name>_config.json` beside each CSV by default, or from the file passed with `--config`.
- Writes plots, CSVs, and `summary.txt` into `results_<stem>/` beside each input CSV (`results_<stem>_similarity/` for similarity mode).

## 4. Data Stores

All state is file-based:

- **Input:** `.blend` projects and generated `<stem>_points.csv` files.
- **Output:** `results_<stem>/` directories containing the CSV reports, summary, and PNG plots listed above.

## 5. External Integrations

- **Blender:** required by `extract-tracks` to read tracked marker positions.
- No other external services or APIs.

## 6. Development & Testing

- Install for use: `uv tool install .` (or `--editable` for development).
- Project environment: `uv sync`, then `uv run analyze-breakwater ...`.
- Python requirement: `>=3.9`.
- Automated tests use pytest (`uv run pytest`); markers are `synthetic`, `tracked`, and `clip01`. Coverage is end-to-end analysis CLI tests on the tracked clip-1 fixture plus synthetic known-truth cases (simple, gap-angle variants, and similarity camera-shake) for both homography and similarity; synthetic previews are generated with `--generate-previews`.
- Extraction is not covered by automated tests.

## 7. Project Identification

Project Name: Breakwater Analysis
Date of Last Update: 2026-12-18

## 8. Glossary

- **Reference fragment (`ref_*`):** Points treated as stationary; used to cancel camera motion.
- **Moving fragment (`mov_*`):** Points whose relative movement is measured after camera correction.
- **Homography / similarity:** Camera-correction models mapping points back to the reference-frame view.
