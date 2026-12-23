"""Find the images for one product and read them.

Both datasets follow the same idea: training images are all good parts,
test images are good or defective, and defective test images have a mask
showing where the defect is.
"""
import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from anomaly import config


@dataclass
class Sample:
    path: Path
    defect: bool                 # True = defective part
    defect_type: str             # "good", "crack", ...
    mask: Path | None = None     # pixel mask of the defect, if any


def mvtec(category):
    root = config.MVTEC / category
    train = [Sample(p, False, "good") for p in sorted((root / "train" / "good").glob("*.png"))]
    test = []
    for folder in sorted((root / "test").iterdir()):
        for p in sorted(folder.glob("*.png")):
            if folder.name == "good":
                test.append(Sample(p, False, "good"))
            else:
                mask = root / "ground_truth" / folder.name / f"{p.stem}_mask.png"
                test.append(Sample(p, True, folder.name, mask))
    return train, test


def visa(category):
    train, test = [], []
    with open(config.VISA / "split_csv" / "1cls.csv") as f:
        for row in csv.DictReader(f):
            if row["object"] != category:
                continue
            defect = row["label"] == "anomaly"
            s = Sample(config.VISA / row["image"], defect, "anomaly" if defect else "good",
                       config.VISA / row["mask"] if row["mask"] else None)
            (train if row["split"] == "train" else test).append(s)
    return train, test


def load_split(dataset, category):
    return mvtec(category) if dataset == "mvtec" else visa(category)


def read_image(path, size=config.IMAGE_SIZE):
    return np.asarray(Image.open(path).convert("RGB").resize((size, size), Image.BILINEAR))


def read_mask(sample, size=config.IMAGE_SIZE):
    if sample.mask is None:
        return np.zeros((size, size), dtype=bool)
    m = Image.open(sample.mask).convert("L").resize((size, size), Image.NEAREST)
    return np.asarray(m) > 0
