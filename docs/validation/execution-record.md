# Execution record (generated)

Run: 2026-12-23 on mps. Protocol: `test-protocol.md`. Each value is compared with the acceptance criterion fixed before the first run.

| Test | Product | Result | Criterion | Pass/Fail |
|---|---|---|---|---|
| TP-01 image AUROC | mvtec/bottle | 1.000 | >= 0.9 | PASS |
| TP-02 escape rate | mvtec/bottle | 0.031 | <= 0.05 | PASS |
| TP-03 false-reject rate | mvtec/bottle | 0.000 | <= 0.1 | PASS |
| TP-04 pixel AUROC | mvtec/bottle | 0.986 | >= 0.9 | PASS |
| TP-05 latency ms | mvtec/bottle | 63.336 | <= 1000.0 | PASS |
| TP-06 extra false rejects at +/-10% light | mvtec/bottle | 0.000 | <= 0.05 | PASS |
| TP-01 image AUROC | mvtec/capsule | 0.995 | >= 0.9 | PASS |
| TP-02 escape rate | mvtec/capsule | 0.073 | <= 0.05 | **FAIL** |
| TP-03 false-reject rate | mvtec/capsule | 0.000 | <= 0.1 | PASS |
| TP-04 pixel AUROC | mvtec/capsule | 0.990 | >= 0.9 | PASS |
| TP-05 latency ms | mvtec/capsule | 61.315 | <= 1000.0 | PASS |
| TP-06 extra false rejects at +/-10% light | mvtec/capsule | 0.000 | <= 0.05 | PASS |
| TP-01 image AUROC | mvtec/pill | 0.949 | >= 0.9 | PASS |
| TP-02 escape rate | mvtec/pill | 0.028 | <= 0.05 | PASS |
| TP-03 false-reject rate | mvtec/pill | 0.385 | <= 0.1 | **FAIL** |
| TP-04 pixel AUROC | mvtec/pill | 0.983 | >= 0.9 | PASS |
| TP-05 latency ms | mvtec/pill | 61.211 | <= 1000.0 | PASS |
| TP-06 extra false rejects at +/-10% light | mvtec/pill | 0.000 | <= 0.05 | PASS |
| TP-01 image AUROC | visa/capsules | 0.719 | >= 0.9 | **FAIL** |
| TP-02 escape rate | visa/capsules | 0.020 | <= 0.05 | PASS |
| TP-03 false-reject rate | visa/capsules | 0.933 | <= 0.1 | **FAIL** |
| TP-04 pixel AUROC | visa/capsules | 0.973 | >= 0.9 | PASS |
| TP-05 latency ms | visa/capsules | 61.865 | <= 1000.0 | PASS |
| TP-06 extra false rejects at +/-10% light | visa/capsules | 0.033 | <= 0.05 | PASS |
