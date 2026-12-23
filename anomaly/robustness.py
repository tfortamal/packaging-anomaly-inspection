"""What happens to GOOD parts when the line conditions drift.

On the steel plant, glare and dust changed what the camera saw far more than
any model change did. Here the good test images are altered the way a line
drifts (lamp ageing, focus, part position) and we count how many of them the
unchanged threshold now rejects.
"""
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

PERTURBATIONS = {
    "no change": lambda im: im,
    "10% darker": lambda im: ImageEnhance.Brightness(im).enhance(0.9),
    "20% darker": lambda im: ImageEnhance.Brightness(im).enhance(0.8),
    "20% brighter": lambda im: ImageEnhance.Brightness(im).enhance(1.2),
    "slight blur": lambda im: im.filter(ImageFilter.GaussianBlur(1.0)),
    "strong blur": lambda im: im.filter(ImageFilter.GaussianBlur(2.5)),
    "rotated 5 degrees": lambda im: im.rotate(5, resample=Image.BILINEAR, fillcolor=tuple(
        int(c) for c in np.asarray(im)[0, 0])),   # fill with the corner (background) colour
}


def perturb(images, name):
    fn = PERTURBATIONS[name]
    return np.stack([np.asarray(fn(Image.fromarray(im))) for im in images])
