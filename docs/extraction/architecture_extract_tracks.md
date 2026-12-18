# Architecture: extraction package

Audience: a developer or reviewing agent who needs to understand the data flow and structure of the script. For the analysis maths see `../analysis/theory.md`; for the second script see `../analysis/architecture_analyze_breakwater.md`.

## 1. Purpose and scope

Turns the motion-tracking data stored inside a Blender project (`.blend`) into a plain CSV file, without opening Blender's interface. It does **no analysis**: it only reads marker positions and writes them out in pixel units.

In scope: `src/breakwater_analysis/extraction/` (`cli.py`, `blender_exporter.py`, `__init__.py`, and `__main__.py`). Out of scope: the analysis package.

## 2. Usage

```
extract-tracks clip01.blend [clip02.blend ...]
python -m breakwater_analysis.extraction clip01.blend [clip02.blend ...]
```

- Requires the `blender` executable on `PATH`, or the environment variable `BLENDER` set to its full path.
- Requires no third-party Python packages (standard library only).
- Exit code `0` if every file succeeded, `1` if any failed. Failures do not stop the remaining files.

## 3. Data flow

```
 clip01.blend ──► extraction/cli.py (system Python)
                      │  1. locates the bundled blender_exporter.py
                      │  2. runs: blender -b clip01.blend --python-exit-code 1
                      │           --python <...>/blender_exporter.py -- <target.csv>
                      ▼
                  Blender (background, its own Python + bpy)
                      │  reads bpy.data.movieclips[0].tracking
                      │  writes <target.csv>
                      ▼
 clip01_points.csv ◄── extraction/cli.py  3. checks file exists, prints summary
```

Two Python interpreters are involved: the user's (runs `extraction/cli.py`) and Blender's embedded one (runs `blender_exporter.py`). They share no memory; the only interface is the command line (`--` argument carrying the output path) and the CSV file.

## 4. Output contract: `<blend stem>_points.csv`

Written next to the `.blend`, UTF-8, comma separated, header row always present.

| column | type | meaning |
|---|---|---|
| `frame` | int | Blender **clip** frame number, **1-based** (1 = first frame of the clip) |
| `time_s` | float, 6 decimals | `(frame - 1) / fps`, seconds from the first clip frame |
| `track` | string | Blender track name, e.g. `ref_3`, `mov_5` |
| `x_px` | float, 4 decimals | horizontal position in pixels, origin at the left edge |
| `y_px` | float, 4 decimals | vertical position in pixels, origin at the **top** edge, **y points down** |

Properties:
- One row per (track, frame). Rows are grouped by track, then in marker order (not globally sorted by frame).
- **Muted** markers (`marker.mute == True`) are skipped. A frame where a track has no (unmuted) marker simply has no row for that track.
- Position formula (inside Blender): marker coordinates `m.co` are normalised with the origin at the **bottom-left**; the script computes `x = (m.co[0] + track.offset[0]) * width`, `y = (1 - m.co[1] - track.offset[1]) * height`.
- Every track in the first tracking object set is exported, whatever its name. Name filtering (`ref_`, `mov_`) happens in the analysis script.

## 5. Program structure

| element | role |
|---|---|
| `blender_exporter.py` | Self-contained script executed **inside Blender**. Reads the first movie clip, computes `fps`, writes the CSV to the path found after `--` in `sys.argv`. |
| `export_blend(blend)` | Runs Blender headless on one file using the bundled exporter path, returns the CSV `Path`. Deletes any stale CSV first so a failed run cannot leave old data that looks fresh. Raises `SystemExit(str)` on failure. |
| `summarise(csv_path)` | Re-reads the CSV and prints counts of `ref_` / `mov_` tracks, frame range, other track names, and warnings (fewer than 6 of either group, or an empty file). |
| `main()` | Loops over command-line files, validates the suffix (`.blend` only, so `.blend1` backups are rejected) and existence, calls the two functions, collects failures. |
| `__main__.py` | Delegates to `cli.main()` so the package can be invoked with `python -m breakwater_analysis.extraction`. |

Error handling convention: functions signal user-facing failures with `sys.exit("message")`; `main()` catches `SystemExit` per file, prints the message, records the file as failed, and continues.

### Inside Blender (`blender_exporter.py`)

1. `clip = bpy.data.movieclips[0]`: **only the first movie clip** is used.
2. `width, height = clip.size`; raises `RuntimeError` if either is 0 (typically: the video file could not be found at the path stored in the project).
3. `fps = FPS or getattr(clip, "fps", 0) or render.fps / render.fps_base` (`FPS` is a constant `None` at the top of the exporter module; the clip's own rate is preferred, the scene frame rate is the fallback).
4. Iterates `clip.tracking.objects` → `obj.tracks` → `track.markers` and writes rows.

## 6. External interfaces and assumptions to verify

These are the places where behaviour depends on Blender and could not be tested here (Blender was not available; a stand-in executable that copies a prepared CSV was used to test the Python plumbing only).

1. **`clip.fps` may not exist** in every Blender version, or may be `0` for image sequences. The fallback is the *scene* frame rate. If the scene frame rate differs from the real video frame rate, the whole time axis (and every frequency/period downstream) is wrong. Nothing detects this.
2. **`clip.size` in background mode** might be `(0, 0)` until the clip has been loaded. The script raises a clear error in that case but has not been seen to succeed or fail in real Blender.
3. **`track.offset`** is added to every marker position, mirroring what Blender's own stabilisation does. For normally tracked points the offset is `(0, 0)`.
4. **`marker.frame` meaning:** treated as the clip-relative frame number (1-based), independent of the scene's frame range. `time_s` is therefore zero at the first clip frame.
5. **Multiple tracking objects:** all objects' tracks are exported into one flat namespace. Two tracks with the same name in different objects would be merged downstream (the analysis keys by name).
6. **`--python-exit-code 1`** is relied on to make Blender return a non-zero exit status when the exporter script raises. A missing CSV is also treated as failure.
7. The exporter is located via `importlib.resources` (`as_file`), so no temporary script copy is written; the stdout of Blender is captured and only the last 15 lines are shown on failure.

## 7. Known limitations

- Only the first movie clip of a project; no option to choose another.
- No validation of track names beyond the final summary and warnings.
- No check that tracks are complete (gaps are legal and handled downstream).
- Coordinates are rounded to 4 decimals (0.0001 px, far below tracker precision).
- Not run against real Blender in this environment.

## 8. Review checklist

- [ ] Does `blender_exporter.py` run unchanged in a current Blender (`blender -b file.blend --python script -- out.csv`)?
- [ ] Is `y` flipped correctly (compare a marker position against the frame in Blender's clip editor)?
- [ ] Is `time_s` correct for a known clip (last row's time ≈ clip duration)?
- [ ] What happens when the `.blend` has no movie clip (`IndexError` inside Blender)? Is the message visible to the user?
- [ ] Are non-ASCII track names or file names handled (CSV is UTF-8; file name is passed as an argument list, not through a shell)?
- [ ] Is the stale-CSV deletion safe when the output path is read-only or open elsewhere?
