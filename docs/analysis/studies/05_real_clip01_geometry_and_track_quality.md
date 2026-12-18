# Study 05: Real clip 1 — geometry, extrapolation, and track quality

**Status:** Validated
**Program version validated:** 0.1.0

## Question

Why do the methods diverge on real clip 1, and what do track residuals/weights and reference-point geometry reveal about reliability?

## Assumptions and conventions

- Same real clip 1 export as Study 04: 778 frames, 8 `ref_*`, 8 `mov_*`, `42.55 px/cm`, gap angle `-87.67°`; truth is unknown.
- Reference-frame geometry and leave-one-out fits are evaluated on the raw template; correction spread at a location estimates how sensitive the estimated camera mapping is to reference-point noise.
- Errors reported in millimetres use `10 / 42.55 = 0.235 mm/px`.

## Setup and input

- Track positions from the full real clip 1 raw export; e2e regression fixture is the trimmed clip.
- Leave-one-out homography/similarity spread calculated at reference points, near-moving points (`mov_2,3,5,7`), and far-moving points (`mov_1,4,6,8`) across frames.
- Current program outputs point reports and summaries for both methods; manually inspected first-frame images informed geometric interpretation (also see Study 06).

## Expectation

- If the reference-point layout supports the camera model, leave-one-out correction spread should stay comparable across the region containing moving points.
- Well-tracked points should have small residuals and consistent weights; bad tracks should be excluded or clearly flagged.
- Method divergence should be explainable by geometry or track quality.

## Observed results

Reference/moving geometry on the reference frame:

- Reference points occupy a narrow left strip `x ≈ 87–235 px`; moving points occupy `x ≈ 586–928 px`.
- The reference strip spans a large vertical range but only ~148 px in x; moving points require extrapolating perspective across a much wider x gap.

Leave-one-out correction spread (current version 0.1.0):

| Method | Location | Mean spread | Max spread |
|---|---|---:|---:|
| Homography | Reference points | 0.028 mm | 0.050 mm |
| Homography | Near moving points | 0.248 mm | 0.431 mm |
| Homography | Far moving points | 0.579 mm | 1.040 mm |
| Similarity | Reference points | 0.026 mm | 0.112 mm |
| Similarity | Near moving points | 0.034 mm | 0.144 mm |
| Similarity | Far moving points | 0.051 mm | 0.225 mm |

The reported held-out reference-point uncertainty was about `0.07–0.08 mm`, far below the homography spread at moving-point locations.

Current moving-point residuals (`error_mm`) and homography jitter weights on the full clip:

| Point | Homography error | Homography jitter px / weight | Similarity error |
|---|---:|---:|---:|
| `mov_1` | 0.827 mm | 0.359 px / 0.025 | 0.559 mm |
| `mov_2` | 0.127 mm | 0.077 px / 0.248 | 0.128 mm |
| `mov_3` | 0.241 mm | 0.086 px / 0.196 | 0.165 mm |
| `mov_4` | 0.789 mm | 0.412 px / 0.025 | 0.732 mm |
| `mov_5` | 0.209 mm | 0.081 px / 0.223 | 0.081 mm |
| `mov_6` | 0.689 mm | 0.307 px / 0.025 | 0.555 mm |
| `mov_7` | 0.238 mm | 0.098 px / 0.153 | 0.110 mm |
| `mov_8` | 0.638 mm | 0.117 px / 0.106 | 0.713 mm |

- Automatic exclusion removed no tracks in either method.
- In homography, `mov_2,3,5,7` receive about 82% of total weight while `mov_1,4,6` sit at the weight floor; `mov_8` has a large residual despite moderate jitter.
- High-error moving points are generally near frame periphery/corners; clean points cluster nearer the gap/centre. Rough concrete aggregate and edge tracking noise are plausible contributors.
- Clean 4-track diagnostic still showed homography/similarity disagreement; this indicates noisy tracks are not the sole cause.

## Interpretation

Homography is poorly conditioned for this reference layout: a narrow, distant reference strip makes perspective extrapolation across the gap unstable in x, and the held-out reference-point uncertainty does not measure that extrapolated region. Jitter weighting suppresses four high-residual tracks but can hide systematic/model errors rather than removing them. The large residual group and edge location also point to real tracking-quality limitations (edge noise, rough surface, possible optical effects), reinforcing the need for geometry diagnostics and careful track selection.

## Conclusion and follow-up

- Compare homography and similarity on the same input; do not rely on homography opening/rotation when reference support is narrow and far from moving points.
- Add conditioning/extrapolation diagnostics and uncertainty evaluated near moving points (planned in `ROADMAP.md`).
- Prefer reference markers spread toward the gap and clean moving tracks away from frame corners; keep track-quality reporting.
