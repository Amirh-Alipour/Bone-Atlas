# What can midpoint error hide?

In trial 3, both anchors missed their targets by more than 17 mm. The midpoint missed by 9.55 mm. An accurate midpoint alone offers limited evidence that either anchor was identified correctly.

[Original protocol](protocol.txt) · [Six viewer exports](raw) · [Session notes](observations.txt) · [Computed results](summary.csv) · [Next study](../next-study.md)

## What was measured

OpenAI Codex operated the [offline viewer at 28f396c](https://github.com/Amirh-Alipour/Bone-Atlas/tree/28f396c5f202aae0e7269e487f61ccf522bdb6bb) through screenshots and mouse clicks. The session used a single simulated left tibia, 30° flexion, seed 54 and Refit. These measurements describe an AI operator interacting with a viewer. No human results, patient records or clinical landmarks enter the analysis.

The operator inspected two geometric probes in the moved pose and then marked A followed by B in the reference pose. Pair Review hid answers during placement. The operator rated the pair before revealing the scores and retained the first accepted clicks. Feedback appeared between trials. The viewer can show all targets outside the review mode, so this was only partially masked. Timing was unavailable.

## Reading the errors

Each distance below is from a mark to its known simulated target in mm. M is the straight 3D midpoint. The original primary measure was M error. Mean and worst refer to the two anchor distances within each trial.

| Trial | A–B | A | B | Mean | Worst | M |
|---|---|---:|---:|---:|---:|---:|
| [1](raw/T1.csv) | 01–02 | 0.07 | 6.93 | 3.50 | 6.93 | 3.44 |
| [2](raw/T2.csv) | 07–08 | 12.46 | 12.86 | 12.66 | 12.86 | 12.17 |
| [3](raw/T3.csv) | 11–12 | 17.03 | 19.57 | 18.30 | 19.57 | 9.55 |
| [4](raw/T4.csv) | 05–06 | 0.76 | 17.88 | 9.32 | 17.88 | 8.85 |
| [5](raw/T5.csv) | 03–04 | 0.39 | 13.49 | 6.94 | 13.49 | 6.61 |
| [6](raw/T6.csv) | 09–10 | 10.85 | 13.98 | 12.41 | 13.98 | 10.99 |

**The median of the 12 individual anchor errors was 12.66 mm.** The median of six midpoint errors was 9.20 mm. The six pair means had a mean of 10.52 mm and a median of 10.87 mm. Calculations use unrounded coordinates.

![How the same two error vectors combine in trials two and three](vectors.svg)

If the anchor error vectors are **u** and **v**, the midpoint error is ‖**u** + **v**‖ / 2. In trial 2 the vectors were 32° apart and largely reinforced each other. In trial 3 they were 118° apart and partially cancelled. These angles were examined after the session.

## Does the regional pattern survive a change of metric?

The protocol used height rank as an approximate grouping. Ranks 05–10 formed the middle group. Ranks 01–04 and 11–12 formed the outer group. Each group had three pairs. The idea that visual distinctiveness might matter is an exploratory hypothesis. The grouping does not directly measure visibility or curvature.

| Summary across pairs (mm) | Outer | Middle |
|---|---:|---:|
| Median midpoint error | 6.61 | 10.99 |
| Mean of pair means | 9.58 | 11.47 |
| Median of pair means | 6.94 | 12.41 |
| Median worst anchor error | 13.49 | 13.98 |

The relative difference drops from about 66% for median midpoint error to 3.7% for median worst anchor error. The sample is too small to establish a regional effect. Viewing angle, occlusion and anchor spacing varied. B had larger errors in all six trials, but B was always second and lower in the height ordering. Those factors cannot be separated here. Two ratings per category cannot establish calibration.

## Recompute the table

From the repository root, run the following with Python 3.12.

```bash
python -m research.pilot.analyze > pilot_check.csv
python -m pytest -q tests/test_research.py
```

The [analysis](analyze.py) checks the three distances and four midpoint coordinates per trial and prints aggregate statistics to stderr. The raw files preserve the original viewer exports. Recomputing the scores does not repeat the visual choices. The Refit columns refer to registration of the same simulation and are separate from click errors.

Geometry and derived coordinates © The Database Center for Life Science, BodyParts3D, [CC BY-SA 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/). See [atlas provenance and modifications](../../atlas/NOTICE.md).
