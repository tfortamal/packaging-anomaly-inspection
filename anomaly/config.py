"""Paths and settings in one place."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASETS = Path(os.environ.get("DATASETS", "/Volumes/Tamal-T7/Portfolio-Projects/datasets"))
MVTEC = DATASETS / "mvtec_ad"
VISA = DATASETS / "visa"
REPORT_DIR = ROOT / "report"
CACHE_DIR = ROOT / "data"
os.environ.setdefault("TORCH_HOME", str(CACHE_DIR / "torch"))   # backbone weights live on the SSD

# Pharma-like products: a bottle, capsules and pills.
CATEGORIES = [("mvtec", "bottle"), ("mvtec", "capsule"), ("mvtec", "pill"), ("visa", "capsules")]

IMAGE_SIZE = 256       # every image is resized to 256 x 256
FEATURE_DIM = 384      # patch features are averaged down to this many numbers
CORESET_RATIO = 0.10   # keep 10% of training patches in the memory bank
MAX_BANK = 20000       # ...but never more than this (memory on an 8 GB laptop)
SEED = 7

# Requirement used to pick the reject threshold (see docs/validation/URS.md).
MAX_ESCAPE_RATE = 0.05   # at most 5% of defective parts may pass
