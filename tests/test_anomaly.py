import numpy as np
import torch

from anomaly.patchcore import greedy_coreset, nearest_distance
from anomaly.robustness import PERTURBATIONS, perturb
from anomaly.threshold import calibration_split, rates, threshold_for_escape


def test_rates_count_escapes_and_false_rejects():
    scores = [0.1, 0.2, 0.9, 0.8, 0.3]
    defect = [False, False, True, True, True]
    escape, fr = rates(scores, defect, 0.5)
    assert escape == 1 / 3          # the defect scoring 0.3 passes
    assert fr == 0.0


def test_threshold_meets_the_escape_requirement():
    rng = np.random.default_rng(0)
    scores = np.concatenate([rng.normal(0, 1, 500), rng.normal(3, 1, 200)])
    defect = np.array([False] * 500 + [True] * 200)
    thr = threshold_for_escape(scores, defect, 0.05)
    escape, _ = rates(scores, defect, thr)
    assert escape <= 0.05
    # and it is the loosest such threshold: one step higher breaks the rule
    higher = np.sort(scores[defect])[np.searchsorted(np.sort(scores[defect]), thr) + 1]
    assert rates(scores, defect, higher)[0] > 0.05


def test_calibration_split_is_half_of_each_class():
    defect = np.array([True] * 40 + [False] * 60)
    calib = calibration_split(defect)
    assert calib[defect].sum() == 20 and calib[~defect].sum() == 30


def test_coreset_covers_separate_clusters():
    torch.manual_seed(0)
    a = torch.randn(500, 8)
    b = torch.randn(500, 8) + 50     # a far-away second cluster
    bank = greedy_coreset(torch.cat([a, b]), 10)
    assert (bank[:, 0] > 25).any() and (bank[:, 0] < 25).any()


def test_nearest_distance_is_zero_for_bank_members():
    bank = torch.randn(100, 16)
    assert torch.allclose(nearest_distance(bank[:5], bank), torch.zeros(5), atol=1e-2)   # fast cdist rounds slightly


def test_perturbations_keep_image_shape():
    imgs = np.random.default_rng(0).integers(0, 255, (2, 64, 64, 3), dtype=np.uint8)
    for name in PERTURBATIONS:
        assert perturb(imgs, name).shape == imgs.shape
    assert perturb(imgs, "20% darker").mean() < imgs.mean()
