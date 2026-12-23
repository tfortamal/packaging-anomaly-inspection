"""Choosing the reject threshold the way a plant engineer would.

Two kinds of mistake:
- escape: a defective part passes (score below the threshold) -> reaches the patient;
- false reject: a good part is thrown away (score above the threshold) -> costs money.
Lowering the threshold trades false rejects for fewer escapes. The requirement
("at most X% escapes") fixes the threshold; the false-reject rate is what it costs.

To keep the reported numbers honest, the test images are split in two:
the threshold is chosen on the calibration half and then checked, unchanged,
on the evaluation half.
"""
import numpy as np


def rates(scores, defect, threshold):
    scores, defect = np.asarray(scores), np.asarray(defect, bool)
    reject = scores >= threshold
    escape = float(np.mean(~reject[defect])) if defect.any() else 0.0
    false_reject = float(np.mean(reject[~defect])) if (~defect).any() else 0.0
    return escape, false_reject


def threshold_for_escape(scores, defect, max_escape):
    """Highest threshold whose escape rate is at most max_escape.
    (Highest = fewest false rejects among thresholds that meet the requirement.)"""
    scores, defect = np.asarray(scores), np.asarray(defect, bool)
    bad = np.sort(scores[defect])
    allowed = int(np.floor(max_escape * len(bad)))   # defects allowed to pass
    return float(bad[allowed])   # every defect scoring at or above this is rejected


def calibration_split(defect, seed=7):
    """Half of the good and half of the defective test images go to calibration."""
    rng = np.random.default_rng(seed)
    defect = np.asarray(defect, bool)
    calib = np.zeros(len(defect), bool)
    for cls in (True, False):
        idx = np.flatnonzero(defect == cls)
        rng.shuffle(idx)
        calib[idx[: len(idx) // 2]] = True
    return calib


def curve(scores, defect, n=200):
    """Escape and false-reject rates over a range of thresholds, for plotting."""
    ts = np.quantile(scores, np.linspace(0, 1, n))
    return ts, np.array([rates(scores, defect, t) for t in ts])
