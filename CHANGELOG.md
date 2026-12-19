# Changelog

All notable project changes are recorded here. Versioning policy is defined in `docs/analysis/studies/README.md`: minor bumps mark result-affecting changes, patch bumps cover non-result fixes/docs/tests/previews, and major bumps are reserved for incompatible contracts.

## [0.2.1] - 2026-12-19

- Adjusted synthetic preview rendering: world grid lines are now 4 px cyan and layered under 2 px orange camera grid lines; added camera translation/tilt path and camera-parameter time-series panels to `preview.png` for dynamic camera cases.
- Preview-only change; no production analysis behavior or study results changed, so existing studies remain validated against `0.2.0`.

## [0.2.0] - 2026-12-18

- Added `docs/analysis/real_world_assumptions.md` from real clip-1 raw reference-track analysis: portrait `1080 × 1920 px` at `42.55 px/cm`, `~25 × 45 cm` field, `~15 cm` fragment separation, sliding-dominant relative motion (~2.6–3.3× opening), and measured camera translation/rotation/zoom/perspective ranges.
- Reconfigured synthetic tests to simplified real-proportion assumptions: horizontal base gap `0°`, standard landscape 16:9 `1920 × 1080 px` at `40 px/cm` (`4 px/mm`, field `48 × 27 cm`), compact real-proportion template, rounded motion `opening 1.0 mm / 6 s` and `sliding 2.5 mm / 5 s` (sliding/opening ratio 2.5, ~2× real peak-to-peak), rounded similarity shake (`3/3 mm`, `0.3°`, `1%`), and realistic perspective tilt `0.2° / 0.1°` with a `>0.01 mm` perspective-bias criterion. Static 20° tilt remains a stress case.
- Fixed synthetic generation/preview scaling for non-10 px/cm configs: camera translation mm→px conversion, static/dynamic projection pixel scale, fragment mm→px displacement, preview aspect/resolution scaling, and physical zoom/grid rendering.
- Revalidated Studies 01, 02, 03, and 07 against `0.2.0`; historical observations retained in the study records. Tracked clip-1 fixture already used real data and needed no config change.
- Added separate stronger-tilt perspective stress case (`tilt_x=4.0°`, `tilt_y=2.0°`, 20× realistic; originally 10× and increased, case ID `perspective_camera_shake_stress`) with preview and error-scaling e2e test: similarity max error `0.778 mm` scales `16.5–22.0×` while homography stays at `0.000564 mm` max error (Study 08).
- Centre-anchored dynamic perspective tilt so stronger-tilt stress keeps fixed framing/raw apparent motion (~`2.9 mm` max total, previously `±40 mm` global shift) while preserving method errors and adding explicit centre-fixed test assertions.
- Anonymized real data source references to "clip 1" in documentation and fixture notes.

## [0.1.1] - 2026-12-18

- Added dynamic perspective camera support for synthetic tests (`PerspectiveCameraSpec`, `perspective_projection_matrix`, shared preview pipeline) and `PERSPECTIVE_CAMERA_SHAKE_CASE` for Study 07.
- Added e2e test and preview generation for fronto-parallel-reference projective camera shake; homography recovers world-plane truth to CSV rounding while similarity shows a large perspective bias.
- Updated synthetic preview headers/overlays/grid rendering for dynamic perspective cameras and updated testing/study docs and ROADMAP.
- No production analysis behavior changed; existing studies remain validated against `0.1.0`.

## [0.1.0] - 2026-12-18

- Baseline studied version of the project.
- Analysis CLI with homography/similarity camera correction, automatic exclusion, jitter weighting, summary reports, plots, and per-clip JSON config (`pixels_per_cm`, `gap_angle_deg`).
- Blender track extraction package with bundled `blender_exporter.py`.
- Pytest e2e suite: tracked clip-1 regression fixture (`tracked`, `clip01` markers) and synthetic known-truth cases (`synthetic` marker) including ideal/gap-angle cases, similarity camera shake, and a static tilted-camera perspective-bias study.
- On-demand synthetic previews (`--generate-previews`) with static PNG/GIF rendering, shared transform pipeline, and perspective grid overlays.
- Validation studies recorded in `docs/analysis/studies/` against this version.
