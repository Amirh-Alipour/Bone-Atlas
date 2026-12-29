# Bone Atlas

Bone Atlas compares five ways to transfer 3D points between simulated knee poses. It starts with labelled bone surfaces and a known point on each surface. The challenge is to recover that point after the thigh and shin move by different amounts.

The experiment separates two sources of error. A large bend can give the registration algorithm a poor starting position. A small rotation of the fibula can break the assumption that it moves with the tibia. The offline viewer lets you inspect both failure modes on the same pair of legs.

[Study design](docs/joint.md) · [Trial data](results/joint_trials.csv) · [Research presentation (PDF)](docs/Bone-Atlas.pdf) · [Offline viewer](docs/index.html) · [Single-bone study](RIGID.md) · [Project history](CHANGELOG.md)

![Bilateral atlas with eight segmented surfaces, three linked cross-sections and point-transfer errors](docs/preview.png)

## Try a 30° bend

Download the repository and open **docs/index.html** in a browser. The meshes and controls are inside the file. The viewer works offline.

1. Choose **30° bend**, **Moved pose**, then **Side**. The thigh and shank rotate differently. Switch to **Reference** and **Front**.
2. Select **Whole**, then **Refit**. Orange rings mark the returned points. Click a dot to inspect three intersecting sections. **Worst** focuses on the largest error among the original 80 probes.
3. Choose **30° · offset**, seed **51**. Compare **Axis** and **Refit**. The extra fibular rotation challenges the shared-motion assumption.
4. Use **Place point** on a colored surface. Change the method, inspect the coordinates, and export a CSV. New points persist across scenarios during the session. They are excluded from the fixed benchmark.

The surfaces come from a public anatomy atlas. Sections show geometric intersections. There is no patient CT, intensity reconstruction or diagnostic output. A simulated knee rotation only approximates one aspect of a change in posture.

## Findings

Median RMSE in mm over 20 paired seeds per condition. Each trial measures 80 held-out geometric points across two legs. The five methods share the same sampled inputs.

| Condition | Whole | Separate | Linked | Axis | Refit |
|---|---:|---:|---:|---:|---:|
| Neutral | **0.33** | 0.88 | 0.70 | 0.63 | 0.63 |
| 12° | 15.53 | 1.04 | 0.69 | 0.61 | 0.61 |
| 30° | 38.36 | 11.84 | 0.69 | 0.64 | 0.64 |
| 55° | 70.13 | 32.66 | 19.26 | 0.68 | 0.68 |
| 30° + crop | 38.84 | 13.34 | 1.33 | 1.00 | 1.00 |
| 30° + noise | 38.34 | 10.59 | 0.81 | 0.78 | 0.78 |
| 30° + offset | 40.83 | 13.99 | 4.65 | 4.62 | **0.98** |

![Median and interquartile ranges for five registration methods](results/joint.png)

## When to fit two bones together

I'd start with **Whole** for the neutral pose. It gave the lowest median error at 0.33 mm. At 30°, that same fit was off by 38.36 mm. Letting each bone move independently helped, but the narrow fibula was still hard to align. Fitting it together with the tibia brought the median down to 0.69 mm.

Two experiments helped me separate the reasons a fit can go wrong.

- **A poor starting position.** At 55°, I kept the two bones linked and changed how the fit started. Aligning their long axes first reduced the median error from 19.26 to 0.68 mm.
- **A bad assumption about motion.** I gave the fibula an extra 4° of rotation. Now even a good starting position left the two bones pulling the fit in different directions. In this case, letting them move separately after the initial alignment reduced the median from 4.62 to 0.98 mm. The worst trial still reached 3.58 mm.

That last step is **Refit**. It fits the two bones separately if the median distance to the target surface exceeds 4 mm on either bone. I would recheck that cutoff on a different atlas.

All 700 comparisons reuse one bilateral atlas with known bone labels and clean target surfaces. The 80 test points are geometric probes. These results tell me how well a method transfers a supplied point under simulated motion. Finding a named landmark in a patient scan would require a separate study.

## What happens near the 4 mm cutoff?

Try the 30° offset case with seeds 46 and 51. On the right leg, the [refit rule](articulated.py#L172-L182) checks the median distance from each aligned bone to the nearest target points. Either median must exceed 4 mm to trigger separate fits for both bones.

| Seed | Tibia median | Fibula median | Separate fits? | Right fibula probe RMSE after Axis | After Refit |
|---|---:|---:|---|---:|---:|
| 46 | 3.695 mm | 3.942 mm | No | 11.298 mm | 11.298 mm |
| 51 | 3.862 mm | 4.003 mm | Yes | 9.769 mm | 0.871 mm |

A point can slide along the bone while remaining close to the surface. The two examples show why nearest-surface distance alone can miss a large transfer error. These are selected examples from the same atlas. They cannot establish a better cutoff.

Run `python -m pytest -q tests/test_joint.py -k refit_gate` to check the branch taken for each seed. The [per-bone records](results/joint_poses.csv) contain the probe errors. The main table above pools all 80 probes and reports the median over 20 seeds.

Run `python inspect_refit.py offset30 46 51` to print the median surface distances for both legs as CSV. The last column indicates whether either bone crossed the strict 4 mm cutoff, before rounding. These distances drive the decision. Measuring transfer error separately requires the known probe locations in the simulation. The command writes to standard output and leaves the study files untouched.

## Reproduce the joint study

Use Python 3.12. Dependencies are pinned. The eight converted surfaces are included.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python study.py --jobs 3
python joint_plot.py
python atlas_view.py
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1`. For a quick separate run, use `python study.py --jobs 2 --seeds 1 --out smoke`. The full commands overwrite generated results. The [rigid study](RIGID.md) uses a separate OpenSim dataset and 3,600 fits.

## Transfer points from segmented geometry

[transfer.py](transfer.py) accepts one leg at a time. Use four labelled surfaces in both source and target folders, named femur, tibia, fibula and patella. Each surface must be a triangle STL or headerless XYZ CSV in millimeters. The points directory holds one or more matching bone CSVs in the source frame, one XYZ point per row. Preserve orientation, handedness and units. Do not mix sides. Use a fresh output directory.

```bash
python transfer.py local/source local/target local/points local/output --method Refit
```

Outputs include per-bone 4×4 source-to-target matrices and transferred coordinates in input order. The workbench export is a separate, labelled audit table. The CLI has no direct MCS or DICOM reader. Keep private geometry and outputs outside any shared repository. Before interpreting errors, check orientation and compare with independent reference annotations.

## Project map

| Path | Purpose |
|---|---|
| [articulated.py](articulated.py) | Pose generation, surface sampling, joint fitting and transfer |
| [study.py](study.py) | Paired experiments, consistency checks and per-trial metrics |
| [results/joint_summary.csv](results/joint_summary.csv) | Medians, quartiles and worst-trial errors |
| [results/joint_poses.csv](results/joint_poses.csv) | Composed evaluation transforms for each bone |
| [web](web) | Offline rendering, linked planes, selection and CSV export |
| [registration.py](registration.py) | Rigid SVD solver and robust ICP variants |
| [tests](tests) | Numerical, data integrity and CLI checks |
| [docs/explorer.html](docs/explorer.html) | Offline viewer for the earlier rigid experiments |

## Data and contributions

BodyParts3D, © The Database Center for Life Science licensed under [CC Attribution-Share Alike 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/). Geometry via [Kevin Mattheus Moerman's conversion](https://github.com/Kevin-Mattheus-Moerman/BodyParts3D). Converted data and adapted atlas displays retain the same terms. See [provenance](atlas/NOTICE.md).
