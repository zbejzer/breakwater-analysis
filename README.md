# Breakwater Analysis

Tools for turning tracked points in Blender `.blend` projects into CSV files and analysing the relative in-plane movement of two breakwater fragments from hand-held video.

## Scripts / commands

| Installed command | Backing script | Purpose |
| --- | --- | --- |
| `extract-tracks` | `extract_tracks.py` | Export tracks from `.blend` files to `<name>_points.csv` |
| `analyze-breakwater` | `analyze_breakwater.py` | Analyse `_points.csv` files and write plots/reports |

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

Analyse the exported CSV files:

```bash
analyze-breakwater clip01_points.csv [clip02_points.csv ...] \
    [--method homography|similarity] \
    [--exclude ref_3,mov_2] \
    [--keep-all]
```

The analysis prompts for pixels per cm and gap angle on the reference frame and writes results beside the input CSV in a `results_<name>` folder.

See `docs/` and `ARCHITECTURE.md` for the methodology and architecture notes.
