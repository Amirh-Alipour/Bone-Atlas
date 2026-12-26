# Bone Atlas · Lower-limb landmark transfer

**Can one rigid transform carry a landmark across a change in knee pose?** This project investigates a geometric question inspired by manual landmark annotation across standing and supine views. It combines an offline 3D workbench with two reproducible registration experiments.

[Research presentation (PDF)](docs/Bone-Atlas.pdf) / [Open the offline workbench](docs/index.html) · [Study design](docs/joint.md) · [Trial data](results/joint_trials.csv) · [Single-bone benchmark](RIGID.md)

![Bilateral atlas with eight segmented surfaces, three linked cross-sections and point-transfer errors](docs/preview.png)

### Try the experiment in 60 seconds

Download the repository, then open **docs/index.html** directly in a browser. GitHub's file viewer shows the source. The downloaded HTML contains all meshes, transformations and controls. No Python, network connection or external assets are needed for the viewer.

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

- **Sharing motion helps when the assumption holds.** With a neutral pose, pooling all four bones per leg gives the lowest median. With 30° flexion, one transformation cannot represent both segments. Fitting the tibia and fibula together stabilizes the narrow fibula.
- **Initialization matters.** At 55°, the linked solution can settle into a poor alignment. Aligning the long axes first reduced median error from 19.26 to 0.68 mm.
- **Rigid coupling can hide a mismatch.** An extra 4° rotation on the fibula raises Axis error to 4.62 mm. When the median surface residual exceeds 4 mm on either shank bone, Refit releases the constraint and refines both separately. The median drops to 0.98 mm, with a worst trial of 3.58 mm. The residual threshold is a scale-specific heuristic.

**Limits.** One bilateral atlas, known bone labels, clean target surfaces, idealized transformations and repeated simulations. The 700 comparisons are not independent patients. The 80 surface probes have no clinical names. This project tests transfer of supplied points. It does not detect anatomical landmarks or validate a medical device.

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

BodyParts3D, © The Database Center for Life Science licensed under [CC Attribution-Share Alike 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/). Geometry via [Kevin Mattheus Moerman's conversion](https://github.com/Kevin-Mattheus-Moerman/BodyParts3D). Converted data and adapted atlas displays retain the same terms. See [provenance](atlas/NOTICE.md). No institutional endorsement is implied.

This independent study was inspired by lower-limb annotation work. ChatGPT assisted with design, code, testing, visualization and writing. The methods combine established registration techniques. The repository makes no claim of clinical validation or algorithmic novelty.
