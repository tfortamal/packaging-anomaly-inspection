"""PatchCore (Roth et al., CVPR 2022), written out in about 100 lines.

Idea: a network pre-trained on ImageNet already describes small image patches
well. Collect the descriptions of every patch in the GOOD training images
(the "memory bank"). At test time, a patch that is far from every good patch
is unusual. The image score is the score of its most unusual patch.

Steps:
1. Features: WideResNet-50 layers 2 and 3, each patch smoothed with its
   3x3 neighbours, layer 3 upsampled to layer 2's 32x32 grid, joined, and
   averaged down to FEATURE_DIM numbers.
2. Coreset: keep a small subset of training patches that still covers all of
   them (greedy farthest-point selection), so the search stays fast.
3. Score: distance from each test patch to its nearest memory-bank patch.
"""
import numpy as np
import torch
import torch.nn.functional as F
from scipy.ndimage import gaussian_filter
from torchvision.models import Wide_ResNet50_2_Weights, wide_resnet50_2

from anomaly import config

DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)


class FeatureExtractor(torch.nn.Module):
    def __init__(self):
        super().__init__()
        net = wide_resnet50_2(weights=Wide_ResNet50_2_Weights.IMAGENET1K_V1)
        self.stem = torch.nn.Sequential(net.conv1, net.bn1, net.relu, net.maxpool, net.layer1)
        self.layer2, self.layer3 = net.layer2, net.layer3
        self.eval()

    @torch.no_grad()
    def forward(self, images):
        """images: uint8 array (N, H, W, 3) -> patch features (N, 32, 32, FEATURE_DIM)."""
        x = torch.as_tensor(images).permute(0, 3, 1, 2).float() / 255.0
        x = ((x - MEAN) / STD).to(DEVICE)
        f2 = self.layer2(self.stem(x))
        f3 = self.layer3(f2)
        f2 = F.avg_pool2d(f2, 3, stride=1, padding=1)
        f3 = F.avg_pool2d(f3, 3, stride=1, padding=1)
        f3 = F.interpolate(f3, size=f2.shape[-2:], mode="bilinear", align_corners=False)
        f = torch.cat([f2, f3], dim=1).permute(0, 2, 3, 1)            # N, 32, 32, 1536
        n, h, w, c = f.shape
        f = F.adaptive_avg_pool1d(f.reshape(-1, 1, c), config.FEATURE_DIM)
        return f.reshape(n, h, w, config.FEATURE_DIM)


def greedy_coreset(features, n_keep, seed=config.SEED):
    """Pick n_keep rows so that every row is close to at least one picked row.
    A random projection to 128 numbers makes the distance computations cheaper.

    The picked indices stay on the GPU: reading each one back to Python (int(...))
    forced a GPU sync on every one of the up to 20,000 iterations (about 26 ms
    each on Apple MPS). Squared distances are computed as |z|^2 - 2 z.q + |q|^2,
    which ranks rows exactly as cdist does."""
    g = torch.Generator().manual_seed(seed)
    proj = torch.randn(features.shape[1], 128, generator=g).to(features.device)
    z = features @ proj
    zz = (z * z).sum(dim=1)
    picked = torch.empty(n_keep, dtype=torch.long, device=z.device)
    first = int(torch.randint(len(z), (1,), generator=g))
    picked[0] = first
    q = z[first]
    min_d2 = zz - 2 * (z @ q) + (q * q).sum()
    for k in range(1, n_keep):
        nxt = torch.argmax(min_d2)
        picked[k] = nxt
        q = z[nxt]
        min_d2 = torch.minimum(min_d2, zz - 2 * (z @ q) + (q * q).sum())
    return features[picked]


def nearest_distance(queries, bank, chunk=4096):
    out = []
    for i in range(0, len(queries), chunk):
        out.append(torch.cdist(queries[i:i + chunk], bank).min(dim=1).values)
    return torch.cat(out)


class PatchCore:
    def __init__(self):
        self.extractor = FeatureExtractor().to(DEVICE)
        self.bank = None

    def features(self, images, batch=16):
        return torch.cat([self.extractor(images[i:i + batch]) for i in range(0, len(images), batch)])

    def fit(self, images):
        f = self.features(images).reshape(-1, config.FEATURE_DIM)
        n_keep = min(int(len(f) * config.CORESET_RATIO), config.MAX_BANK)
        self.bank = greedy_coreset(f, n_keep)
        return self

    def predict(self, images, batch=16):
        """Returns image scores (N,) and anomaly maps (N, IMAGE_SIZE, IMAGE_SIZE)."""
        scores, maps = [], []
        for i in range(0, len(images), batch):
            f = self.extractor(images[i:i + batch])
            n, h, w, c = f.shape
            d = nearest_distance(f.reshape(-1, c), self.bank).reshape(n, 1, h, w)
            scores.append(d.flatten(1).max(dim=1).values.cpu())
            up = F.interpolate(d, size=images.shape[1:3], mode="bilinear", align_corners=False)
            maps.append(up[:, 0].cpu())
        maps = torch.cat(maps).numpy()
        maps = np.stack([gaussian_filter(m, sigma=4) for m in maps])
        return torch.cat(scores).numpy(), maps
