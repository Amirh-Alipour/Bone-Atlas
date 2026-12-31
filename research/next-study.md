# Proposed study · Anchor accuracy and selection time

**Status — design only.** The [pilot](pilot/) used midpoint error as its primary outcome. This proposal changes the primary measure prospectively because opposite errors can cancel. No timed or randomized trials are reported here.

## Outcomes to fix before collection

- **Primary** — For each pair, average the two Euclidean distances from the first accepted marks to their simulated targets in mm. Summarize with the arithmetic mean across scheduled complete pairs. Report incomplete pairs and reasons separately. Retain each anchor distance.
- **Secondary** — Report the worst anchor error, midpoint error, each selection time, rejected clicks, revisions and the rating recorded before feedback. Preserve the original clicks alongside revisions.
- **Timing** — Use a monotonic clock. Start when the reference view is ready. Record the first accepted click and the interval from that click to the second accepted click. Include navigation and rejected clicks. Track source inspection, pauses and final verification separately. The first interval includes initial orientation.

## Sampling and order

An initial design covers four bones on both sides, three pairs per bone and side, and three simulated flexion angles (12°, 30°, 55°). This gives 72 pair trials and 144 selections per complete run. This is a feasibility target. Both sides come from one atlas. Poses and repeated pairs do not constitute independent patients. In the current simulator flexion acts differently on each bone and leaves the femur unchanged apart from the common pose.

Before starting, freeze probe identities, pose seeds and a randomized schedule. Keep A and B tied to their anatomical locations regardless of click order. Within each bone and angle, balance the six trials across both sides with three A-first and three B-first. Randomly assign the extra A-first trial to one side and the extra B-first trial to the other. Counterbalance repeated schedules across runs. Save the random seed, order and actual timestamps.

Hide reference answers from entry through the end of the session. Keep the initial camera and available controls consistent. The current viewer needs delayed feedback, order tracking and timing support before collection.

## Interpretation

Report results by bone, placement order and pose. Account for repeated observations of the same geometry. Define local visibility independently before testing any visibility hypothesis. Use held-out anatomies and additional operators before making claims about generalization or human performance.
