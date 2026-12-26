# Experimental design · joint motion

## Question

A point identified in a reference pose has a known correspondence under a simulated movement. Can a registration solver recover its location from two independent samples of each labelled surface? Segmentation and bone identity are supplied. The input includes no probe correspondences.

## Geometry

Use the eight [BodyParts3D surfaces](../atlas/NOTICE.md) in a common frame. On each bone start with 4,000 area-uniform triangle samples from RNG seed 42. Choose the most superior sample and greedily add points farthest from the selected set. Sort by descending Z. Each leg contributes 16 femur, 12 tibia, 6 fibula and 6 patella probes. The counts preserve a 40-per-side workflow. Correspondence is known from simulation, and these locations have no diagnostic meaning.

Sample the moving and fixed surfaces independently, using 1,400, 1,050, 650 and 450 points respectively per bone on each side. Global seeds 40–59 map to 2s on the right and 2s+1 on the left. Pilot seeds 0–2 are excluded. Methods share the same inputs. Seeds vary pose and sampling on a single atlas.

## Motion and contamination

Right and left pivots in model millimeters are (−80, −74, 410) and (80, −74, 410). Apply the scenario's rotation about X to the tibia and fibula, half that angle to the patella and none to the femur. Add a shared per-leg rotation about the pivot with rotation-vector components sampled independently in ±0.06 radians, and translation components in ±6 mm. Add independent Gaussian noise to the moving surface with standard deviation 0.6 mm per coordinate.

Neutral, 12°, 30° and 55° use the default settings. Three additional 30° cases each change one factor. Crop removes the lower fifth of fixed samples by Z on each shank bone. Noise raises the source standard deviation to 2.5 mm. Offset adds 4° to the fibula alone. These choices stress-test assumptions. The joint pivots and patellar motion are illustrative, with no attempt to model loads, soft tissues or contact mechanics.

## Estimation

1. Restrict nearest-neighbor searches to each bone label. Reject distances above the per-bone median plus 3 × 1.4826 × median absolute deviation. Pool retained pairs within each group. Fit proper rigid updates by SVD. Stop at 60 updates or RMS update below 0.002 mm.
2. Whole has one group per side. Separate has one per bone. Linked groups tibia with fibula. All three start from identity.
3. Axis uses the Linked groups. Initialize with principal-axis alignment of the femur and tibia separately. Resolve sign by assuming less than 90° axis rotation and translate by centroids. When the target span is below 92% of the moving span, use the superior 99th percentile as the longitudinal anchor. The patella uses centroid translation. This procedure assumes superior is positive Z and cropping is distal.
4. Refit starts from Axis. If either shank median nearest-neighbor residual exceeds 4 mm, run a separate MAD-gated ICP on both shank bones, initialized from the shared result. Use up to 60 additional updates per bone and a retained residual change tolerance of 0.00001 mm. The heuristic is sensitive to sample density. It costs extra computation.

## Metrics and audit trail

For bone b, let G map its clean reference coordinates into the moving frame. T estimates the reverse transformation. Point error is the Euclidean distance between T(G(p)) and p. The moving surface has additive noise, but probes use the exact G. The experiment isolates registration error from manual annotation variability.

- joint_poses.csv contains the top three rows of **T times G**, stored row-major as m0 through m11, and per-bone RMSE. These composite matrices measure return-to-reference error. Applying them to an already moved coordinate would be incorrect. The separate transfer CLI saves T itself.
- joint_trials.csv pools squared distances over the same 80 reference locations and reports the square root of the mean, the 95th percentile of point distances and the maximum. The reference summary is based on 20 trials per scenario and method.
- joint_summary.csv includes the median, quartiles and maximum of trial RMSE, in mm. Pairing across conditions and shared anatomy preclude interpreting trials as patients.
- The standalone viewer uses the stored transforms for every placement. Clicking a moved surface first applies the known inverse simulation transform, then the composite transform. Placement uses a projected depth buffer and is limited by pixel resolution. Extra markers are excluded from aggregate metrics. Slice contours are direct intersections with the ideal full surface. Cropping affects only the sampled data supplied to registration.

## What remains open

A strong baseline would test different individuals and anatomically verified landmarks with independent annotations, assess errors from segmentation and compare calibration on withheld shapes. Clinical use would require a separate validation process. Only approved, appropriately governed data should be used in such studies.
