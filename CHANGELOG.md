# Bone Atlas project history

The study uses commit snapshots. As of 28 December 2026, the repository has no tagged release. Dates refer to Git commits in UTC.

## Pair review and follow-up experiments

[Pair Review](https://github.com/Amirh-Alipour/Bone-Atlas/pull/5) added independent anchor placement and midpoint inspection. The [pilot](research/pilot/) reports the median across 12 individual clicks (12.66 mm) separately from the median across six midpoints (9.20 mm). The [sampling audit](research/density/) checks the existing Refit rule. The [next study](research/next-study.md) proposes timing and balanced order. The original solver and benchmark tables are unchanged.

## 29 December 2026 · Inspecting each leg

[PR #2](https://github.com/Amirh-Alipour/Bone-Atlas/pull/2) added a [CSV report](inspect_refit.py) for the two median surface distances on each leg. The solver and the report share the same strict 4 mm rule. In the offset case, seed 46 triggers a separate fit on the left only, and seed 51 triggers it on both sides. The published benchmark tables are unchanged.

## 28 December 2026 · Testing the cutoff

[The regression test](https://github.com/Amirh-Alipour/Bone-Atlas/commit/cfd996b105a27b35f4e4648bc3875d05a30a494a) checks two right-leg trials with the same simulated 4° fibular offset. In trial 46, both median surface distances stay below 4 mm and the fit stays shared. In trial 51, the fibula crosses the threshold and the two bones get separate fits.

This check preserves the behavior of the published solver. A larger study would need to vary surface density and anatomy before choosing a new threshold.

## 26–27 December 2026 · From one rigid body to a bent knee

| Step | What changed | Evidence |
| --- | --- | --- |
| Rigid alignment | The [solver](https://github.com/Amirh-Alipour/Bone-Atlas/commit/17d7d9b21e54eee13fd29223388bae55f4e4ed09) estimates rotation and translation from point pairs. A [benchmark](https://github.com/Amirh-Alipour/Bone-Atlas/commit/2daefaca0ffbd9530e299ca1a2d373aaf3be3698) adds clutter, cropping and large rotations. | [Rigid protocol](docs/protocol.md) |
| Simulated motion | [Eight labelled surfaces](https://github.com/Amirh-Alipour/Bone-Atlas/commit/501a1eac67eeb22b4175f66e1d94e2f8b9587d77) support a separate transform for each bone. The [paired study](https://github.com/Amirh-Alipour/Bone-Atlas/commit/eb541ab99ce3fb59c0f41c8b30da15b0f9990d8c) compares five methods on seven scenarios and 20 seeds. | [Trial records](results/joint_trials.csv) |
| Inspection | The [offline viewer](https://github.com/Amirh-Alipour/Bone-Atlas/commit/6fcea528470d70ec014578ee3e9417577cc195af) shows point transfers and cross-sections. The [presentation and workflow](https://github.com/Amirh-Alipour/Bone-Atlas/commit/4ac0ad7013d8eaca246db771bb6d712e17c431d4) document the study and run automated checks. | [Presentation](docs/Bone-Atlas.pdf) |
| Interpretation | The [results walkthrough](https://github.com/Amirh-Alipour/Bone-Atlas/commit/b15b21c74a02d24dff3c18fb812c5ebb383326ea) separates a poor starting alignment from a failure of the shared-motion assumption. | [Joint protocol](docs/joint.md) |

## Reproduce the comparison

Use the [study snapshot](https://github.com/Amirh-Alipour/Bone-Atlas/tree/cfd996b105a27b35f4e4648bc3875d05a30a494a) and Python 3.12. Install the pinned requirements, then run these commands from the repository root.

~~~sh
python -m pytest -q tests/test_joint.py -k refit_gate
python study.py --jobs 3 --out reproduced
~~~

Compare the generated summary with [the recorded medians](results/joint_summary.csv). All 700 method runs reuse one bilateral atlas. The points are geometric probes, and the inputs already include bone labels.
