# Experimental protocol

## Source geometry and independence

The study uses the right [femur](https://raw.githubusercontent.com/opensim-org/opensim-models/d9b05d470b1a481c222372c85b75772faf8f7792/Geometry/femur_r.vtp), [tibia](https://raw.githubusercontent.com/opensim-org/opensim-models/d9b05d470b1a481c222372c85b75772faf8f7792/Geometry/tibia_r.vtp) and [fibula](https://raw.githubusercontent.com/opensim-org/opensim-models/d9b05d470b1a481c222372c85b75772faf8f7792/Geometry/fibula_r.vtp) from OpenSim models, revision d9b05d470b1a481c222372c85b75772faf8f7792. Keep the upstream filenames. The original VTP files remain with the provider. See upstream terms for reuse. The viewer carries sampled evaluation coordinates and transformations. No hospital or laboratory data are used.

Read ASCII triangle meshes, center at the vertex mean, then multiply meters by 1,000. Select triangles in proportion to area and draw barycentric weights from Dirichlet(1,1,1). Each seed generates independent sets of 1,800 target points, 1,200 moving points and 100 evaluation points on one surface. These evaluations estimate rigid transfer within a known geometry.

Exploratory runs used seeds 0–19 and 100–104. Seeds 200–219 are the final simulation set. All methods see the same inputs per case. Seeds are paired across methods and reused across conditions. No evaluation probes enter pose selection. The same three source meshes appear throughout.

## Simulation

Generate a unit axis from an isotropic Gaussian vector and a separate unit translation direction. Rotate source points by 10° and shift by 12 mm. Add independent 1 mm Gaussian noise per source coordinate unless specified otherwise. Shuffle point order independently. Conditions change the following factors.

| Identifier | Change |
|---|---|
| clean | No Gaussian noise. Sampling remains independent. |
| noise | Default pose and noise. |
| out10 / out20 / out30 | Add 133, 300 or 514 uniform source points inside a cube spanning ±260 mm, respectively. |
| partial | Remove the upper 20% of target samples by model Y coordinate. |
| large / stress | Rotate by 55° or 150°. |
| mixed | Rotate by 150°, crop target as above, add 514 uniform source and 160 uniform target points. Final counts are 1,714 and 1,600. |
| ghost | Rotate by 150°, crop target and append 514 duplicate noisy source samples shifted by 35 mm along the rotated X axis. |

Earlier Bone ICP experiments used a different clutter box and trial schedule. Re-run matched baselines for this study. The crop can hide the reference point itself, so the 100-point measure includes extrapolation across missing surface regions.

## Solvers

A row of source coordinates x maps to x Rᵀ + t. ICP retrieves nearest target points with a KD-tree. Centered cross-covariance is factored with SVD. Flipping the final singular direction when needed enforces a proper rotation. Compose each incremental rotation and translation with the current transform. Stop after 100 refinement updates or an absolute retained RMS change below 0.00001 mm. A small change does not certify the global optimum.

| Solver | Initialization and match selection |
|---|---|
| ICP | Identity, all matches. |
| Trim80 | Identity, 80% smallest forward distances, fixed throughout. |
| MAD | Identity, distances up to median + 3 × 1.4826 × median absolute deviation. |
| PCA4 | Filter spatially isolated points using the same gate on sixth-neighbor distances. Center and align principal axes. Choose among four proper sign combinations by median forward distance. Refine with MAD. |
| Anchored | Apply the same spatial filter. Compare robust axis spans using percentiles 1 and 99. If the target span is less than 93% of the source span, solve in reverse then invert. Score identity plus 12 roll angles in both axis directions. When spans differ by over 4% of the internal target span, try a separate translation for each end alongside centroid matching. Refine the best candidate with MAD. |
| Shortlist | Group Anchored poses by projected centroid offset rounded to the nearest 15 mm. Briefly refine the best two per group for up to 12 updates on a fixed subset, rescore against the full filtered cloud and refine the best pose. |

The initial candidate score for the last two solvers is the mean squared nearest-neighbor distance after clipping each distance at three times that pose's median. Evaluate on up to 420 moving samples chosen with seed 42. The final Shortlist ranking uses all filtered moving samples. Roll counts, gates and distances are engineering heuristics for elongated objects at this scale. Each row may change several features. Method contrasts measure whole pipelines. Additional computation is allowed.

## Metrics and verification

For a known source displacement G, recovered map T and untouched probes p, each error is the Euclidean length of T(G(p)) − p. The main value is the square root of the mean squared length. The solver receives neither the probes nor G.

- trials.csv records one row per fit. rmse and p95 summarize the 100 point errors in mm. rotation is the rotation angle of T G in degrees. translation compares translation vectors of T and the inverse of G in mm. Columns t00 through t23 form the first three rows of T in homogeneous column-vector form.
- iterations, stopped, residual and retained describe the last refinement only. Residual and retention refer to the internal direction, including reverse fits. Residuals across masks are incomparable.
- summary.csv contains per-geometry trial quartiles and 95th percentiles. over10 counts trials above a descriptive 10 mm threshold. paired_delta_trim80_mm is the median of within-seed RMSE differences against Trim80. lo95 and hi95 are 2.5% and 97.5% quantiles of 2,000 paired bootstrap medians, RNG seed 2026. These intervals describe simulated seed variation only.
- pooled.csv stacks 20 seeds × three geometries within each condition. It excludes clinical inference. The 60 observations share geometry and simulation choices.
- verify.py regenerates inputs, checks group coverage and validates stored transforms via homogeneous matrix multiplication, the Frobenius norm and a rotation trace formula. It shares the input generator. Run Python with assertions enabled.
- runtime.py times each solver once for five seeds per bone for noise and mixed, randomizing method order. CPU, system load and math libraries affect the measurements.

## Decisions after inspection

The original baseline was reproduced first. PCA centering helped with rotation but often misplaced a cropped tibia. End alignment addressed longitudinal shifts. Partial duplicate structures still defeated single-candidate scoring, motivating the short refinement stage. A count test also caught missing target clutter during development. The released results were regenerated with both clutter sources and checked for the expected point counts. Remaining risks include the nearly symmetric shaft, nearby duplicate surfaces and poor initialization of truncated clouds. One useful next experiment is a calibrated rejection rule for ambiguous poses on entirely new bone shapes.

## Reading

- Besl and McKay (1992), [A Method for Registration of 3-D Shapes](https://doi.org/10.1109/34.121791).
- Chetverikov et al. (2002), [The Trimmed Iterative Closest Point Algorithm](https://doi.org/10.1109/ICPR.2002.1047997). Trim80 here uses a fixed fraction.
