# Methodology and code verification plan

Purpose: independent review of the analysis/extraction methodology, theory, implementation, and validation tests. Findings are recorded in `methodology_verification_findings.md`; this plan tracks the subtasks and status.

## Scope and method

Review all production code (`analysis/cli.py`, `extraction/cli.py`, `extraction/blender_exporter.py`), theory/architecture/output docs, studies, synthetic generator/visuals, and tests. Split the review into small verification tasks, prefer analytical derivation plus small deterministic or Monte Carlo experiments, and separate confirmed bugs from documented limitations or heuristic concerns.

## Verification tasks

| ID | Task | Status |
|---|---|---|
| V01 | Map repository, read all docs/code/tests/studies; inventory claimed contracts and validation claims. | Complete |
| V02 | Verify frame/time conventions and extraction CSV contract, including real fixture/raw export evidence. | Complete |
| V03 | Re-derive and numerically test complex geometry conventions: gap axes/signs, similarity fit, normalized DLT homography direction, weighted Procrustes, rotation sign. | Complete |
| V04 | Verify degrees-of-freedom accounting, misfit definitions, leave-one-out/held-out calculations, exclusion rule, and edge cases (zero denominator, NaNs, missing frames). | Complete |
| V05 | Verify jitter estimator math (second difference, median subtraction, MAD scaling, weight cap), including bias and failure modes. | Complete |
| V06 | Verify derived statistics/report/plot consistency: means, RMS, peak-to-peak, total, largest pair distance, drift, rotation unwrap, spectrum normalization and dominant period. | Complete |
| V07 | Audit output/config contract, manual/automatic exclusion reporting, CLI edge cases, point_report contents, warnings, config validation. | Complete |
| V08 | Verify synthetic generator/projection math and test coverage claims (noise/dropouts/bad points/uncertainty/weights not covered; camera parameterizations; truth definition). | Complete |
| V09 | Analyze measurement-model assumptions: planar homography vs world-plane rigid motion, reference-frame fronto-parallelism, scale/calibration frame tie, out-of-plane/distortion/rolling shutter, uncertainty interpretation. | Complete |
| V10 | Run targeted Monte Carlo/experiments for noise, dropouts, single/multiple bad points, weighted vs unweighted Procrustes, homography leverage/uncertainty, spectral accuracy; quantify failure modes. | Complete |
| V11 | Consolidate findings into a prioritized report with confirmed bugs, documentation mismatches, methodological risks, and recommended fixes/validation. | Complete |

## Evidence rules

- A finding is **confirmed** only with a derivation and/or reproducible command/experiment.
- Distinguish implementation bugs, documentation/contract mismatches, heuristic fragility, and known/documented limitations.
- Do not modify production results during the review; write findings and verification evidence.
