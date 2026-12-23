# Test protocol (performance qualification style)

**Version:** 1.0. Acceptance criteria were fixed **before** the first run and are copied into `anomaly/report.py` (`CRITERIA`). They must not be changed after seeing results; a change needs a new protocol version and a reason.

## Test material

| Product | Source | Training (good only) | Test |
|---|---|---|---|
| Bottle | MVTec AD `bottle` | train/good | test (good + broken_large, broken_small, contamination) |
| Capsule | MVTec AD `capsule` | train/good | test (good + crack, faulty_imprint, poke, scratch, squeeze) |
| Pill | MVTec AD `pill` | train/good | test (good + 7 defect types) |
| Capsules (tray) | VisA `capsules` | official 1cls split, train | official 1cls split, test |

The test images are split once, at random but stratified (seed 7), into a **calibration half** (used only to set the threshold) and an **evaluation half** (used for TP-02, TP-03 and TP-06).

## Test cases

| ID | Requirement | Method | Acceptance criterion |
|---|---|---|---|
| TP-01 | URS-01 | Image AUROC of the anomaly score on all test images | >= 0.90 |
| TP-02 | URS-02 | Set threshold on calibration half for escape <= 5%; measure escape rate on evaluation half | <= 0.05 |
| TP-03 | URS-03 | False-reject rate on the evaluation half at that threshold | <= 0.10 |
| TP-04 | URS-04 | Pixel AUROC of the anomaly map against the ground-truth defect masks | >= 0.90 |
| TP-05 | URS-05 | Median time for one image, 30 runs after warm-up, on the inspection PC (Apple M1) | <= 1000 ms |
| TP-06 | URS-06 | Darken good evaluation images by 10%; extra false-reject rate versus unchanged images | <= 0.05 |
| TP-07 | URS-07, URS-08 | Check `threshold_audit_log.jsonl` has one entry per product with time, value, model hash and author | All fields present |

## Deviations

Any FAIL is recorded in the execution record and explained in `summary.md`, with the likely cause and the corrective action a site would take. A FAIL is not hidden by changing the criterion.
