# Study 06: Real clip first-frame calibration review

**Status:** Validated (manual observation)
**Program version validated:** 0.1.0 (manual observational review; no automated test)

## Question

Which real clips appear suitable for the planned Blender-only calibration convention (tape marks for scale and crack-edge marks for gap geometry/side checks), and what tracking layout is advisable?

## Assumptions and conventions

- Calibration marks are single-frame Blender tracks on the reference frame: two marks on a flat tape section (`tape_*`, config distance in cm) and two marks per crack edge (`crack_ref_*`, `crack_mov_*`).
- Reference fragment is the side containing the tape; calibration names must not start with `ref` or `mov` because current track filtering uses those prefixes.
- Ideal clips have a visible readable tape lying flat on the same surface/plane, approximate parallel to a locally straight gap, strong non-repeating aggregate/paint features, and limited frame-edge/corner placement.

## Setup and input

Manual review of the eight first-frame images supplied in ignored local `real_data/` for clips 1–8, with overlay of tracked points for clip 1. No calibration tracks were added and no code was changed.

## Expectation

Clips with visible flat tape, clear crack edges, and good-quality features should support the calibration convention; clips missing tape or displaying non-planar/out-of-focus geometry should be excluded or handled with fallback config.

## Observed results

| Clip | Orientation / gap | Tape and crack observations | Assessment |
|---|---|---|---|
| 1 | Portrait, vertical gap | Tape left of curved crack, readable flat section; clear concrete aggregate; some debris | Usable; choose local straight crack segment and tape marks away from reel |
| 2 | Portrait, vertical gap | Tape left of crack, readable; crack narrow/irregular with plants/debris upper part | Usable with careful mark placement |
| 3 | Landscape, horizontal gap | Tape flat/readable parallel below crack; irregular edges with vegetation/debris | Usable with care; avoid vegetation on crack marks |
| 4 | Landscape, horizontal gap | Tape flat/readable; straight crisp dark crack, clean edges | Excellent fit for calibration convention |
| 5 | Portrait, vertical gap | Tape right of crack (reference side mirrored), readable; yellow paint gives strong texture; clear gap | Excellent fit |
| 6 | Landscape, horizontal gap | No tape visible in frame; straight crack, yellow stripe texture | Excluded from tape-calibration workflow; manual scale fallback needed if ever used |
| 7 | Landscape, horizontal gap | Tape readable/flat parallel near crack; clear edges, paint stripe | Good fit |
| 8 | Portrait, close-up | Tape across top of gap, short readable section (~9 cm), shallow depth of field/blurred background, questionable plane/focus | Excluded from calibration workflow as provided |

- Orientation differs across clips (portrait vs landscape; gap vertical vs horizontal) and reference/tape side can be mirrored, so each clip needs its own config and track selection.
- Plain aggregate clips have weaker features and more edge-noise risk; painted clips 5 and 7 provide stronger contrast.
- Recommended tracking practice: choose 8–12 candidate points per fragment spread along the gap near the crack, avoid outer frame corners/edges, and let future automated filtering select final subsets.

## Interpretation

Clips 1–5 and 7 fit the proposed calibration and tracking assumptions with varying care; clips 6 and 8 do not fit as-is and were excluded from the analysis workflow. This review motivates the planned tape/crack marker parsing in `ROADMAP.md` but does not implement or validate that parser.

## Conclusion and follow-up

Proceed with clips 1, 2, 3, 4, 5, and 7; require tape visibility, flat same-plane placement, clear local crack marks, and careful selection of features. Clips 6 and 8 require re-setup or fallback manual calibration before use.
