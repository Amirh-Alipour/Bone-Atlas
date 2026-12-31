# Bone Atlas

**How accurately can a point marked on a bone be transferred when the knee bends?**

Bone Atlas measures point transfer on labelled 3D bone surfaces under simulated knee motion. Five methods estimate the return pose. The solver never sees the 80 test points or their destinations.

**Try [Pair review](#review-a-point-with-no-visible-tip)** in the [offline viewer](docs/index.html). In one trial, two points on the same bone kept their exact separation while their midpoint missed its target by **16.33 mm**.

The benchmark uses public geometry and geometric probes. It contains no patient scans or lab annotations and does not evaluate diagnosis or automatic landmark detection.

[Contributions](#project-background-and-contributions) · [Study design](docs/joint.md) · [Trial data](results/joint_trials.csv) · [Research presentation (PDF)](docs/Bone-Atlas.pdf) · [Offline viewer](docs/index.html) · [Single-bone study](RIGID.md) · [Project history](CHANGELOG.md)

![Bilateral atlas with eight segmented surfaces, three linked cross-sections and point-transfer errors](docs/preview.png)

## Research record

| Question | Evidence | Status |
|---|---|---|
| Can the midpoint hide two large placement errors? | [Six viewer trials, raw clicks and analysis](research/pilot/) | AI-operated pilot on one tibia |
| Does sampling affect the 4 mm rule? | [Sampling study and STL check](research/density/) | 160 simulated leg records |
| How should we measure accuracy and time? | [Proposed study design](research/next-study.md) | Planned, no results yet |

## Review a point with no visible tip

Some annotation tasks define a point halfway between two bony prominences. The midpoint can lie inside the bone. To find it in a second pose, identify both anchors again on that bone, check them from several angles and take their 3D average. This optional exercise uses geometric examples. The sections show mesh intersections without CT intensities.

1. Download [the standalone HTML](https://raw.githubusercontent.com/Amirh-Alipour/Bone-Atlas/main/docs/index.html) and open it locally. Select **30° · offset**, seed **46**, then **Pair review**.
2. Choose **R Fibula**, A **05** and B **06**. Inspect A, B and M in the moved pose. Rotate the model or hide other layers to see the surface.
3. Click **Mark on reference**. Pick A and B in order on the same bone. Switch back to **Moved pose** to check the original marks. Use **Undo** to revise a pick.
4. Inspect the three sections and optionally rate how sure you are. Click **Reveal errors**, compare methods and **Save review CSV** before exiting. Your marks stay outside the fit and the 80-point score.

The table separates fit error and manual error against the simulated target from the gap between the two estimates. Equal and opposite marking errors can cancel at M. Identical shifts move M by the full shift. A rating records the reviewer's judgement. The viewer provides no calibrated probability of correctness.

| Right fibula 05–06, extra 4° | Change in fitted separation | Midpoint error |
|---|---:|---:|
| Seed 46 · Refit | 0.000 mm | 16.329 mm |
| Seed 51 · Axis | 0.000 mm | 14.087 mm |
| Seed 51 · Refit | 0.000 mm | 0.849 mm |

Every rigid transform preserves separation and maps the midpoint to the average of the transformed endpoints. Checking only that separation will miss a shared slip. Re-identifying the anchors in the target pose gives an independent check. The table uses exact simulated targets, so the values do not depend on your clicks. Reproduce them with `python -m pytest -q -s tests/test_pairs.py -k midpoint_despite`.

## Follow one point near the ankle

Download the repository and open **docs/index.html** in a browser. The meshes and controls are inside the file. The viewer works offline.

1. Choose **30° · offset**, seed **51**, and **Reference**. In this simulation the fibula rotates an extra 4°.
2. Select **Axis**, then **Worst**. The viewer selects **L Fibula · 06**. Click **Focus** and look at the gap between the marked point and the orange ring. The axial, coronal and sagittal sections follow the selected point.
3. Switch to **Refit** without pressing **Worst** again. This keeps the same point selected. Compare its error with the score across both legs.

| Seed 51, 30° with offset | Axis | Refit |
|---|---:|---:|
| Distance from the target at L Fibula · 06 | 15.27 mm | 0.41 mm |
| [RMSE across all 80 points](results/joint_trials.csv#L660-L661) | 4.62 mm | 0.76 mm |

The overall score hides how far this particular mark missed its target. To check the numbers, use **Export CSV** once per method and compare `error_mm` for `L_fibula`, point `06`. The [study presentation](docs/Bone-Atlas.pdf) shows the same point on slide 8.

Use **Moved pose** and **Side** to see how the thigh and shin move. **Place point** adds a probe to a visible surface. New probes persist during the session and stay out of the benchmark.

The sections show intersections with a mesh. The viewer contains no patient scans and runs without Mimics or 3-matic.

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

The best fit depends on how the bones move. **Whole** gives the lowest median error in the neutral pose (0.33 mm). At 30°, the same model gives 38.36 mm.

- **Shared motion.** At 30° in seed 40, the narrow right fibula can slide along its long axis when fitted alone. Linking it to the tibia reduces the [RMSE over its six probes](results/joint_poses.csv#L1608-L1612) from 30.04 to 0.42 mm.
- **Starting alignment.** At 55°, Linked and Axis keep the same bones together. Aligning the long axes first reduces median error from 19.26 to 0.68 mm.
- **Extra rotation.** When the fibula rotates an extra 4°, the shared fit can pull the two bones in different directions. Refit allows separate fits after the initial alignment. Across 20 seeds, median error falls from 4.62 to 0.98 mm. The worst Refit trial still reaches 3.58 mm.

All 700 comparisons reuse one bilateral atlas with known bone labels. The probes are geometric points. Locating named anatomical landmarks in patient scans would require separate validation.

## What happens near the 4 mm cutoff?

Try the 30° offset case with seeds 46 and 51. On the right leg, the [refit rule](articulated.py#L172-L195) checks the median distance from each aligned bone to the nearest target points. Either median must exceed 4 mm to trigger separate fits for both bones.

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

**Sampling matters.** The STL loader uses 2,000 samples per bone. In the [offset simulation at this density](research/density/), Refit never triggered. Check transfers against independent landmarks.

[transfer.py](transfer.py) accepts one leg at a time. Use four labelled surfaces in both source and target folders, named femur, tibia, fibula and patella. Each surface must be a triangle STL or headerless XYZ CSV in millimeters. The points directory holds one or more matching bone CSVs in the source frame, one XYZ point per row. Preserve orientation, handedness and units. Do not mix sides. Use a fresh output directory.

```bash
python transfer.py local/source local/target local/points local/output --method Refit
```

Outputs include per-bone 4×4 source-to-target matrices and transferred coordinates in input order. The workbench export is a separate, labelled audit table. The CLI has no direct MCS or DICOM reader. Keep private geometry and outputs outside any shared repository. Before interpreting errors, check orientation and compare with independent reference annotations.

### Review a pair from independent target marks

Add `--review-pairs local/pairs.csv` to the transfer command. Use a header of `bone,a,b,ax,ay,az,bx,by,bz`. Each row identifies two distinct source points by their 1-based row numbers in one bone's CSV and supplies their separately marked XYZ coordinates in the target frame (mm). The viewer exports a separate audit format.

`pair_review.csv` preserves the independent marks and transferred estimates, both midpoints, the three Euclidean gaps and the change in separation (marked minus predicted). These gaps measure disagreement. Neither input is assumed correct. The optional review runs after registration.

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

## Research at the University of Tehran

Since March 2025, I have worked as an undergraduate research assistant in the AI Laboratory at the University of Tehran’s Faculty of Mechanical Engineering, under the supervision of Dr. Kashani and a PhD student in the lab.

I built a dataset from CT scans of both legs of 200 patients. Using Mimics Research and 3-matic Research, I segmented and reconstructed the femur, tibia, fibula and patella in 3D. I annotated 80 anatomical landmarks per patient and manually matched each landmark between the standing and supine scans. These paired annotations support an ongoing deep learning study on detecting genu varum and genu valgum.

## Project background and contributions

I proposed the point-transfer question based on my work reconstructing bones and pairing landmarks across scans. The lab’s 80 landmarks per patient inspired the number of probes in the [simulation protocol](docs/joint.md).

AI helped design the experiments and generated substantial parts of the registration and simulation code, tests, 3D viewer, figures and documentation. The [rigid study](RIGID.md#credits), [refit diagnostics](https://github.com/Amirh-Alipour/Bone-Atlas/pull/2) and [annotation walkthrough](https://github.com/Amirh-Alipour/Bone-Atlas/pull/4) document that work. The [study slides](docs/Bone-Atlas.pdf) summarize the method and credits.

The [initial series of commits](https://github.com/Amirh-Alipour/Bone-Atlas/commits/4ac0ad7013d8eaca246db771bb6d712e17c431d4) groups the solver, experiments and viewer by topic. The timestamps reflect publication in a batch. The simulation has no clinical validation and does not measure annotation time.

## Data credits

BodyParts3D, © The Database Center for Life Science licensed under [CC Attribution-Share Alike 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/). Geometry via [Kevin Mattheus Moerman's conversion](https://github.com/Kevin-Mattheus-Moerman/BodyParts3D). Converted data and adapted atlas displays retain the same terms. See [provenance](atlas/NOTICE.md).
