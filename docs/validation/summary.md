# Validation summary and deviations

**Run:** 23 Dec 2026, Apple M1 (MPS), protocol v1.0. Results: `execution-record.md` (generated) and `../../report/results.json`.
**Overall:** the system meets the URS for the **bottle** only. Capsule, pill and capsule trays each fail at least one acceptance criterion. Per the protocol, no criterion was changed after seeing the results; each FAIL is explained below with the corrective action a site would take.

| Product | TP-01 AUROC | TP-02 escape | TP-03 false reject | TP-04 pixel AUROC | TP-05 latency | TP-06 light | TP-07 audit log | Status |
|---|---|---|---|---|---|---|---|---|
| Bottle (MVTec) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | **Meets URS** |
| Capsule (MVTec) | PASS | **FAIL** (7.3%) | PASS | PASS | PASS | PASS | PASS | Not released |
| Pill (MVTec) | PASS | PASS | **FAIL** (38.5%) | PASS | PASS | PASS | PASS | Not released |
| Capsules on tray (VisA) | **FAIL** (0.719) | PASS | **FAIL** (93.3%) | PASS | PASS | PASS | PASS | Not released |

TP-07 was checked by reading `threshold_audit_log.jsonl`: one entry per product, each with UTC time, product, threshold, model hash and author. PASS.

**Sample size warning.** The evaluation half is small: 10 to 30 good units and 32 to 71 defective units per product. One unit moves a rate by 2 to 10 percentage points (capsule: 4 of 55 defects escaped; pill: 5 of 13 good units rejected). A real PQ would use hundreds of units per product.

## DEV-01: Capsule escape rate 7.3% (limit 5%)

- **What happened:** the threshold met the 5% rule on the calibration half, but 4 of 55 defects passed on the evaluation half. Image AUROC is 0.995, so the model ranks defects well; the threshold set on about 55 defects did not carry over exactly to another 55.
- **Likely cause:** too few defect samples to set a threshold this close to the limit.
- **Corrective action:** set the threshold with a safety margin (for example, target 2% escapes to guarantee 5%), and calibrate on more defect samples, including seeded defects made on purpose.

## DEV-02: Pill false-reject rate 38.5% (limit 10%)

- **What happened:** to keep escapes at or below 5%, the threshold has to be low enough that 5 of 13 good pills are rejected. The trade-off curve in `report/tradeoff_mvtec_pill.png` shows there is no threshold that meets both limits.
- **Likely cause:** the hardest pill defects (small colour specks and faint imprint faults) score about as high as normal variation in the red speckle pattern of good pills.
- **Corrective action:** higher image resolution on the pill face, colour-specific features, or a second, defect-specific check for the hardest defect types. The model is not fit for release on pill as configured.

## DEV-03: Capsules on tray (VisA) image AUROC 0.719 and false-reject rate 93.3%

- **What happened:** each image shows several capsules in random positions. The memory bank learns "capsules somewhere on a tray", and a new arrangement of good capsules looks unusual, so the model cannot separate good from bad trays. Pixel AUROC is still 0.973, so where it looks, it points at defects; the image score (the single most unusual patch) is the problem.
- **Likely cause:** one model for a scene with a variable number and position of parts.
- **Corrective action:** inspect one capsule at a time (locate each capsule, crop it, then score it), which turns the problem into the single-capsule case that works well.

## Observations that are not deviations (but matter for a real line)

- **Drift sensitivity (report: "False rejects of good parts when line conditions drift").** A 10% darker image changed nothing for any product, so TP-06 passes. But a 20% brighter image made 92% of good capsules fail, slight blur made 92-100% of good capsules and pills fail, and a 5-degree rotation made every good capsule fail. The model learns the exact appearance and pose of the training parts. A site would need fixed lighting with monitored intensity, fixed focus, and mechanical fixturing (or software alignment) of each unit, and would re-qualify after any lamp or lens change.
- **Right decision, wrong reason.** In one capsule example (`report/examples_mvtec_capsule.png`, first column), the crack was rejected, but the hottest spot was a speck on the background, not the crack. A region-of-interest mask around the part would stop background dust from driving decisions.
