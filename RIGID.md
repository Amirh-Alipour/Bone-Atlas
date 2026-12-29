# Bone ICP · Transferring points across rigid poses

**How much does an alignment error move a point that was never used to fit the transformation?**

Manually matching anatomical landmarks between standing and supine CT scans at the [University of Tehran](README.md#research-at-the-university-of-tehran) motivated this separate experiment on public bone models. If the same rigid bone is observed from two poses, how well can the recovered transformation transfer unseen points when a surface is missing or contaminated?

![Four projected views of tibia registration showing an initial pose, two baselines and the final method](results/alignment.png)

**Explore the results** · Download [explorer.html](docs/explorer.html) and open it locally. Rotate the 100 probe pairs, change the geometry or method, and inspect the worst seed. Everything runs offline in the browser.

## Where the methods differ

Three OpenSim meshes × ten conditions × twenty paired seeds × six pipelines = **3,600 fits**. Each cell below is the median of 60 probe RMSE values in mm across the three bones. Lower is better.

| Condition | ICP | Trim80 | MAD | PCA4 | Anchored | Shortlist | Shortlist above 10 mm |
|---|---:|---:|---:|---:|---:|---:|---:|
| Clean | 0.51 | 0.63 | 0.53 | 0.56 | 0.56 | 0.55 | 0/60 |
| Noise | 0.68 | 0.65 | 0.57 | 0.57 | 0.57 | 0.57 | 0/60 |
| 10% clutter | 9.06 | 0.66 | 0.67 | 0.58 | 0.57 | 0.63 | 0/60 |
| 20% clutter | 13.50 | 0.68 | 0.59 | 0.58 | 0.57 | 0.58 | 0/60 |
| 30% clutter | 17.40 | 7.27 | 0.66 | 0.58 | 0.59 | 0.59 | 0/60 |
| Cropped target | 22.02 | 1.34 | 1.47 | 30.31 | 1.33 | 1.10 | 1/60 |
| 55° rotation | 0.66 | 0.92 | 0.67 | 0.50 | 0.51 | 0.50 | 0/60 |
| 150° rotation | 216.88 | 217.83 | 216.87 | 0.60 | 0.60 | 0.55 | 0/60 |
| Mixed | 196.90 | 201.66 | 195.71 | 29.80 | 1.09 | 0.99 | 1/60 |
| Shifted copy | 133.71 | 217.95 | 133.69 | 254.54 | 42.56 | 1.33 | 16/60 |

[Trial transforms](results/trials.csv) · [Per-bone quartiles and paired intervals](results/summary.csv) · [Pooled results](results/pooled.csv) · [Timings](results/timing.csv)

### What went wrong and what changed

1. **Distant points can dominate least squares.** A fixed 20% trim loses accuracy at 30% source contamination. A median-based gate adapts to the distribution of match distances.
2. **A better gate cannot always escape a bad pose.** Under 150° rotation, the median error of the local MAD solver was 216.87 mm. Four PCA orientations reduced that to 0.60 mm. Centroid alignment then failed with incomplete surfaces.
3. **Cropping moves the centroid.** Anchored tests both ends of a long bone and changes the matching direction when the target is shorter. Shortlist lets several initial guesses refine briefly before choosing one. This costs computation. Across 15 mixed cases, the observed median times were 76 ms for ICP, 112 ms for Anchored and 177 ms for Shortlist. Timing depends on CPU and system load.
4. **Similar structures can deceive every stage.** In the shifted-copy experiment the Shortlist median was 1.33 mm, yet the 95th percentile reached 239.32 mm. Open the explorer at fibula, Ghost, seed 216. The error exceeds 240 mm. For an easier case, try tibia, Mixed, seed 200 and switch between PCA4 and Shortlist.

![Median errors for all three geometries, ten simulations and six methods](results/matrix.png)

## Run locally

Tested on Python 3.12 and Linux, CPU only. The setup commands below also work from Windows PowerShell with Python 3.12 on PATH. Use a fresh environment. Replace the first activation command with the Windows one when applicable.

```bash
python -m venv .venv
source .venv/bin/activate
```

```powershell
.\.venv\Scripts\Activate.ps1
```

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python benchmark.py --jobs 2 --seeds 1 --out smoke
python verify.py --out smoke
```

Tests operate offline. On the first benchmark run, the loader downloads the three public geometry files and checks their SHA-256 digests. For offline setup, copy the files linked in [the protocol](docs/protocol.md) into data/ with original bytes. Use fewer workers on small machines.

### Recreate the release

These commands regenerate files in results/ and docs/. Use a working copy to preserve the original outputs.

```bash
python benchmark.py --jobs 4
python verify.py
python pooled.py
python viewer.py
python runtime.py
```

The main run uses seeds 200–219. For an independent sweep use e.g. `python benchmark.py --start 300 --seeds 10 --out local/sweep`. Keep the committed results for comparison. Numerical details can vary across platforms.

### Transfer your own points

Use three-column headerless CSV files with X, Y, Z coordinates in millimeters in a common handedness. Each cloud should cover a single rigid object.

```bash
python align.py source.csv target.csv --probes landmarks.csv --method Shortlist --out local/example
```

The output contains the homogeneous source-to-target transform, the aligned cloud, the final refinement residual history and the transferred source probes. The output folder must be empty or new. The optional landmarks file never participates in fitting. Keep private geometry outside the repository. Never publish sensitive inputs or derived coordinates.

## Scope

These are synthetic transformations of three generic geometries. One mesh per bone and repeated random poses cannot measure variation between patients. The evaluation points are sampled surface locations with known correspondence. Anatomical landmark detection, joint articulation, segmentation, tissue deformation and clinical validation remain outside this experiment. The 10 mm cutoff is a descriptive benchmark flag. This is a geometric registration project with no trained network, patient records or institutional endorsement.

[Protocol and implementation](docs/protocol.md) · [Tests](tests) · [Solver](registration.py) · [Input generation](experiment.py) · [Independent checks](verify.py)

### Credits

Geometry from [OpenSim models](https://github.com/opensim-org/opensim-models). The project uses NumPy, SciPy and Matplotlib. AI helped design the experiments and generated substantial parts of the implementation, tests and documentation. See [project background and contributions](README.md#project-background-and-contributions) for the annotation workflow behind the study. No claim of a new ICP algorithm is made.
