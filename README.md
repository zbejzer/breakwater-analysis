# Breakwater Analysis

Tools for turning tracked points in Blender `.blend` projects into CSV files and analysing the relative in-plane movement of two breakwater fragments from hand-held video.

## Scripts / commands

| Installed command | Backing script | Purpose |
| --- | --- | --- |
| `extract-tracks` | `extraction/cli.py`, `extraction/blender_exporter.py` | Export tracks from `.blend` files to `<name>_points.csv` |
| `analyze-breakwater` | `analysis/cli.py` | Analyse `_points.csv` files and write plots/reports |

## Install with uv

From the project directory:

```bash
uv tool install .
```

This installs the package in an isolated environment and puts the `extract-tracks` and `analyze-breakwater` commands on your `PATH`, so they can be run from any directory.

For development, install in editable mode instead:

```bash
uv tool install --editable .
```

Alternatively, work inside the project environment:

```bash
uv sync
uv run analyze-breakwater ...
```

## Usage

Extract tracks (requires Blender on `PATH`, or set `BLENDER` to the Blender executable):

```bash
extract-tracks clip01.blend [clip02.blend ...]
```

The same command can also be run as `python -m breakwater_analysis.extraction`.

### Config JSON template

Create a JSON config file next to the exported CSV, named after the `.blend` file with a `_config` suffix (`clip01.blend` -> `clip01_config.json`):

```json
{
  "pixels_per_cm": 43.5,
  "gap_angle_deg": -12.0
}
```

- `pixels_per_cm`: pixels per cm from the tape, at full video resolution (must be greater than zero).
- `gap_angle_deg`: gap direction in degrees: `0` = horizontal, `90` = vertical, `"/"` = `45`, `"\"` = `-45`.

Analyse the exported CSV files:

```bash
analyze-breakwater clip01_points.csv [clip02_points.csv ...] \
    [--config config.json] \
    [--method homography|similarity] \
    [--exclude ref_3,mov_2] \
    [--keep-all]
```

By default the analysis loads `<blend name>_config.json` beside each CSV (for `clip01_points.csv`, that is `clip01_config.json`); pass `--config` to use a different file for all inputs. Results are written beside the input CSV in a `results_<name>` folder. The analysis can also be run as `python -m breakwater_analysis.analysis`.

See `docs/` and `ARCHITECTURE.md` for methodology and architecture notes, `docs/analysis/real_world_assumptions.md` for measured real-world test assumptions, `docs/analysis/studies/` for validation studies, `AGENTS.md` for contributor/agent conventions, `CHANGELOG.md` for version history, and `ROADMAP.md` for planned work.

## Tests

Run the test suite with UV:

```bash
uv run pytest
```

The current end-to-end tests run the analysis CLI on a tracked real-data fixture and synthetic known-truth cases (simple, gap-angle variants, similarity camera-shake, and the static tilted-camera case) for both `homography` and `similarity` methods. Extraction is not covered by automated tests yet.

Synthetic case specs live in `tests/fixtures/synthetic/`; tests are parametrized per case with IDs such as `simple`, `angle_30`, `angle_45`, and `camera_shake_0`. Generated data and visual previews are not committed.

Tests are grouped with pytest markers: `synthetic` for generated known-truth cases, `tracked` for real tracked-data fixtures, and `clip01` for tests using the clip 1 tracked fixture.

Generate previews for all synthetic test cases with:

```bash
uv run pytest -m synthetic --generate-previews
```

Use pytest selection to generate previews only for selected cases, for example:

```bash
uv run pytest -m synthetic -k "simple or angle_45" --generate-previews
uv run pytest -m synthetic -k camera_shake --generate-previews
```

Run the tracked clip 1 regression tests with:

```bash
uv run pytest -m clip01
```

Outputs are written under the ignored `build/tests/synthetic/<case-id>/` directory with `synthetic_points.csv`, `synthetic_config.json`, `preview.png`, and `preview.gif`.
