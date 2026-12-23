# User Requirement Specification (URS)

**System:** automated visual inspection of pharmaceutical packaging and solid-dose products (bottles, capsules, tablets) using an anomaly-detection model.
**Document status:** portfolio exercise modelled on GMP practice; not a controlled document of any real site.
**Version:** 1.0, written before the first test run.

## Purpose

Reject defective units (cracks, contamination, faulty imprint, wrong colour, broken parts) on the line, without needing a library of every defect type, because new defect types appear and real defect samples are rare.

## Requirements

| ID | Requirement | Why | Verified by |
|---|---|---|---|
| URS-01 | The system shall separate defective from good units with an image AUROC of at least 0.90 for each product. | Basic ability to tell good from bad. | TP-01 |
| URS-02 | At the operating threshold, no more than 5% of defective units shall pass (escape rate <= 5%). | Patient safety; escapes reach the market. | TP-02 |
| URS-03 | At the same threshold, no more than 10% of good units shall be rejected. | Cost: false rejects are scrapped product and line stoppages. | TP-03 |
| URS-04 | The system shall show where on the unit the defect is (pixel AUROC at least 0.90). | Operators and QA must see why a unit was rejected. | TP-04 |
| URS-05 | The system shall inspect one unit in at most 1,000 ms on the inspection PC (at least 60 units per minute). | Line speed. | TP-05 |
| URS-06 | A 10% drop in illumination shall not raise the false-reject rate by more than 5 percentage points. | Lamps age and dim between maintenance visits. | TP-06 |
| URS-07 | Every change of threshold shall be recorded with time, product, value, model version and who made it, in an append-only log. | Data integrity (21 CFR Part 11 / EU GMP Annex 11 thinking: audit trail). | Audit log review |
| URS-08 | The model version in use shall be identifiable (a hash of the trained memory bank). | Change control: know exactly which model made each decision. | Audit log review |

## Out of scope

Camera, lens and lighting qualification (IQ), reject-mechanism timing, integration with the line PLC, and user access control. A real system would need all of them.
