# When does the 4 mm rule fire?

The joint benchmark samples 1,400 femur, 1,050 tibia, 650 fibula and 450 patella points per side in each pose. The [STL loader](../../transfer.py) uses 2,000 per bone. Both use the same [decision rule](../../articulated.py). Either shank bone must have a median nearest-neighbor distance strictly above 4 mm for independent refinement.

Codex repeated two scenarios with both sampling schemes on the public atlas. In the offset scenario, the rule triggered on 34 of 40 simulated legs with the study counts and **zero of 40** at the higher density.

| 30° bend | Points | Legs triggering | Axis | Refit | Always refine |
|---|---|---:|---:|---:|---:|
| Extra 4° on fibula | Study counts | 34/40 | 4.62 | 0.98 | 0.86 |
| Extra 4° on fibula | 2,000 each | 0/40 | 4.55 | 4.55 | 0.41 |
| Shared motion | Study counts | 0/40 | 0.64 | 0.64 | 0.75 |
| Shared motion | 2,000 each | 0/40 | 0.34 | 0.34 | 0.36 |

Values are median bilateral RMSE in mm over seeds 40–59. For each seed the calculation averages two leg MSEs (40 probes each) before taking the square root. Always refine starts from Axis and releases both shank bones on every leg. It helped under offset and slightly increased median error under shared motion.

Denser sampling can reduce nearest-neighbor distances even when landmarks drift. Changing the counts also changes random samples, noise draws and the relative weight of the two bones. This exploratory comparison cannot isolate those effects or establish a replacement cutoff.

## Reproduce from the repository root

```bash
python -m research.density.sweep > density_check.csv
python -m research.density.summarize_density density_check.csv
python -m research.density.check_stl
```

Compare the [160 leg records](trials.csv) and [four summaries](summary.csv). Residuals and RMSE are in mm, MSE in mm². The [sweep](sweep.py) temporarily overrides sampling counts and forces the always-refine control within its own process. It does not modify the solver.

The [separate STL check](check_stl.py) exports noiseless binary meshes for offset seed 51 and invokes the actual CLI. In the [recorded run](stl.txt), the left fibula point 06 missed by 15.15 mm with both methods. The CLI samples these serialized surfaces independently from the noisy benchmark. The distinction matters when interpreting the main viewer example.

[Atlas source and license](../../atlas/NOTICE.md) · [Joint protocol](../../docs/joint.md)
