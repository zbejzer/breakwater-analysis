# Changelog

All notable project changes are recorded here. Versioning policy is defined in `docs/analysis/studies/README.md`: minor bumps mark result-affecting changes, patch bumps cover non-result fixes/docs/tests/previews, and major bumps are reserved for incompatible contracts.

## [0.1.0] - 2026-12-18

- Baseline studied version of the project.
- Analysis CLI with homography/similarity camera correction, automatic exclusion, jitter weighting, summary reports, plots, and per-clip JSON config (`pixels_per_cm`, `gap_angle_deg`).
- Blender track extraction package with bundled `blender_exporter.py`.
- Pytest e2e suite: tracked clip-1 regression fixture (`tracked`, `clip01` markers) and synthetic known-truth cases (`synthetic` marker) including ideal/gap-angle cases, similarity camera shake, and a static tilted-camera perspective-bias study.
- On-demand synthetic previews (`--generate-previews`) with static PNG/GIF rendering, shared transform pipeline, and perspective grid overlays.
- Validation studies recorded in `docs/analysis/studies/` against this version.
