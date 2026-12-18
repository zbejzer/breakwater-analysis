# Study 04: Real clip 1 — homography vs similarity vs initial reference

**Status:** Validated
**Program version validated:** 0.1.0

## Question

On real clip 1, do the current homography and similarity methods agree with each other and with the earlier reference script when run on the same tracks? Does track-subset selection change the conclusion?

## Assumptions and conventions

- Real clip 1 tracks come from the Blender export in `real_data/` (ignored local data): 778 frames, 8 `ref_*` + 8 `mov_*` tracks, pixel scale `42.55 px/cm`, gap angle `-87.67°`.
- World-plane truth is unknown in real data. The initial reference script (first commit) is treated as a historical comparison method, not physical ground truth.
- Same-input comparisons feed the exact same track CSV to both implementations; manual subset tests drop explicit tracks in both.

## Setup and input

- Committed regression fixture `tests/fixtures/tracked/clip01/` is a trimmed (2 s removed from each end) copy of the tracked export; expected JSON snapshots record current method outputs.
- Full 778-frame raw export was used to re-run current `homography` and `similarity` and the initial script's `analyze_breakwater.py` logic on identical all-track and selected-track inputs.
- Selected subset `mov_2,mov_3,mov_5,mov_6,mov_7,mov_8` drops the two highest-jitter moving tracks; a diagnostic clean set `mov_2,mov_3,mov_5,mov_7` was also tested with the analysis's minimum moving-point threshold temporarily relaxed from 6 to 4 (not a default CLI configuration).

## Expectation

If both methods and the geometric assumptions are valid, their results should agree within estimated uncertainty. Track-selection changes should not flip the comparison between camera-correction models.

## Observed results

Full raw clip, current outputs compared with the initial reference on the same input:

| Comparison | Sliding corr | Opening corr | Rotation corr |
|---|---:|---:|---:|
| Initial script vs current `similarity` | 0.9982 | 0.9848 | 0.9985 |
| Initial script vs current `homography` | 0.9596 | 0.0965 | 0.7213 |

Full raw clip summary metrics (current program):

| Method | Opening p2p / RMS | Sliding p2p / RMS | Rotation p2p / RMS | Opening dominant period |
|---|---:|---:|---:|---:|
| `homography` | 0.84 / 0.14 mm | 2.25 / 0.38 mm | 0.10 / 0.01° | 8.3 s |
| `similarity` | 0.92 / 0.20 mm | 2.34 / 0.44 mm | 0.30 / 0.05° | 4.8 s |

- Historical result files (`_old` homography vs `_initial` earlier script) showed the same pattern: sliding correlation 0.961, opening 0.079, rotation 0.723; opening dominant period 8.3 s (homography) vs 4.9 s (initial); rotation RMS 0.01° vs 0.06°.
- Same-input 6-track subset (drop `mov_1,mov_4`): initial vs similarity correlations 0.9982 / 0.9931 / 0.9976; initial vs homography 0.9380 / 0.1960 / 0.7340.
- Clean 4-track diagnostic (threshold relaxed to 4): initial vs similarity ~0.999 for sliding/opening/rotation; initial vs homography 0.938 / 0.250 / 0.476. Homography opening RMS dropped to 0.12 mm and triggered the `within 2x uncertainty` warning; similarity opening remained ~0.22 mm RMS with a ~4.8 s period.

## Interpretation

- Sliding is the only channel where both methods agree reasonably (correlation ~0.96 on all tracks, ~0.94–0.96 across subsets).
- Opening and rotation are strongly method-dependent; homography is the outlier and suppresses rotation by roughly fivefold relative to similarity and the initial method.
- The discrepancy is not caused by track selection: it persists on all tracks, the 6-track subset, and the 4-track clean diagnostic.
- Similarity matches the historical reference closely, but this is evidence of implementation/behavioral consistency, not proof that similarity is physically correct under unmodeled camera tilt.
- Homography opening is near its reported uncertainty and has a different dominant period; on this dataset the homography opening/rotation result should not be treated as reliable without independent validation.

## Conclusion and follow-up

For clip 1, prefer similarity for stable opening/sliding reporting and treat homography opening/rotation as unreliable pending geometry diagnostics and/or plane rectification. Track carefully in `ROADMAP.md`; rotation remains diagnostic-only (`docs/analysis/output.md`).
