"""Run every product, then write the report and the validation execution record.

    python -m anomaly.report     # about 10 minutes on an Apple M1
"""
import hashlib
import json
import time
from datetime import datetime, timezone

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from sklearn.metrics import roc_auc_score

from anomaly import config
from anomaly.data import load_split, read_image, read_mask
from anomaly.patchcore import DEVICE, PatchCore
from anomaly.robustness import PERTURBATIONS, perturb
from anomaly.threshold import calibration_split, curve, rates, threshold_for_escape

OUT = config.REPORT_DIR
AUDIT_LOG = config.ROOT / "docs" / "validation" / "threshold_audit_log.jsonl"
CRITERIA = {   # copied from docs/validation/test-protocol.md; fixed before the first run
    "TP-01 image AUROC": (">=", 0.90),
    "TP-02 escape rate": ("<=", config.MAX_ESCAPE_RATE),
    "TP-03 false-reject rate": ("<=", 0.10),
    "TP-04 pixel AUROC": (">=", 0.90),
    "TP-05 latency ms": ("<=", 1000.0),
    "TP-06 extra false rejects at +/-10% light": ("<=", 0.05),
}


def passes(value, rule):
    op, limit = rule
    return value >= limit if op == ">=" else value <= limit


def latency_ms(model, image, runs=30):
    model.predict(image[None])                       # warm-up
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        model.predict(image[None])
        if DEVICE == "mps":
            torch.mps.synchronize()
        times.append((time.perf_counter() - start) * 1000)
    return float(np.median(times))


def run(dataset, category):
    name = f"{dataset}/{category}"
    print(f"\n== {name} ==")
    train, test = load_split(dataset, category)
    t0 = time.time()
    train_imgs = np.stack([read_image(s.path) for s in train])
    model = PatchCore().fit(train_imgs)
    fit_s = time.time() - t0
    print(f"  trained on {len(train)} good images in {fit_s:.0f} s; memory bank {len(model.bank):,} patches")

    test_imgs = np.stack([read_image(s.path) for s in test])
    defect = np.array([s.defect for s in test])
    scores, maps = model.predict(test_imgs)
    masks = np.stack([read_mask(s) for s in test])
    img_auroc = roc_auc_score(defect, scores)
    pix_auroc = roc_auc_score(masks.ravel(), maps.ravel())
    print(f"  image AUROC {img_auroc:.3f}, pixel AUROC {pix_auroc:.3f}")

    calib = calibration_split(defect)
    thr = threshold_for_escape(scores[calib], defect[calib], config.MAX_ESCAPE_RATE)
    escape, false_rej = rates(scores[~calib], defect[~calib], thr)
    print(f"  threshold {thr:.3f}: evaluation half escape {escape:.1%}, false reject {false_rej:.1%}")

    good_eval = test_imgs[~calib & ~defect]
    robust = {}
    for p in PERTURBATIONS:
        s, _ = model.predict(perturb(good_eval, p))
        robust[p] = float(np.mean(s >= thr))
    print("  false rejects of good parts under drift: " + ", ".join(f"{k} {v:.0%}" for k, v in robust.items()))
    light_extra = max(robust["10% darker"], robust["no change"]) - robust["no change"]

    lat = latency_ms(model, test_imgs[0])
    print(f"  latency {lat:.0f} ms per image on {DEVICE} -> {60000 / lat:.0f} parts per minute")

    bank_hash = hashlib.sha256(model.bank.cpu().numpy().tobytes()).hexdigest()[:16]
    with open(AUDIT_LOG, "a") as f:
        f.write(json.dumps({"time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            "product": name, "threshold": round(thr, 4), "model_bank_sha256_16": bank_hash,
                            "rule": f"escape <= {config.MAX_ESCAPE_RATE:.0%} on calibration half",
                            "changed_by": "anomaly.report (automated run)"}) + "\n")

    plot_curve(name, scores, defect, calib, thr)
    plot_examples(name, test, test_imgs, maps, scores, thr)
    return {"product": name, "train_images": len(train), "test_good": int((~defect).sum()),
            "test_defect": int(defect.sum()), "fit_seconds": fit_s, "bank": len(model.bank),
            "image_auroc": img_auroc, "pixel_auroc": pix_auroc, "threshold": thr,
            "escape": escape, "false_reject": false_rej, "robustness": robust,
            "light_extra_false_reject": light_extra, "latency_ms": lat, "model_hash": bank_hash}


def slug(name):
    return name.replace("/", "_")


def plot_curve(name, scores, defect, calib, thr):
    ts, r = curve(scores[~calib], defect[~calib])
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(ts, r[:, 0] * 100, label="escape rate (defects passed)", color="#d62728")
    ax.plot(ts, r[:, 1] * 100, label="false-reject rate (good parts rejected)", color="#1f77b4")
    ax.axvline(thr, color="black", ls="--", lw=1, label="chosen threshold")
    ax.set_xlabel("anomaly score threshold")
    ax.set_ylabel("% of parts")
    ax.set_title(f"{name}: the threshold trade-off (evaluation half)")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / f"tradeoff_{slug(name)}.png", dpi=110)
    plt.close(fig)


def plot_examples(name, test, imgs, maps, scores, thr):
    idx = [i for i, s in enumerate(test) if s.defect][:3] + [i for i, s in enumerate(test) if not s.defect][:1]
    fig, axes = plt.subplots(2, len(idx), figsize=(3.2 * len(idx), 6.4))
    vmax = np.percentile(maps, 99.5)
    for col, i in enumerate(idx):
        axes[0, col].imshow(imgs[i])
        verdict = "REJECT" if scores[i] >= thr else "pass"
        axes[0, col].set_title(f"{test[i].defect_type}: {verdict}", fontsize=10)
        axes[1, col].imshow(imgs[i])
        axes[1, col].imshow(maps[i], cmap="jet", alpha=0.5, vmin=0, vmax=vmax)
        if test[i].mask is not None:
            axes[1, col].contour(read_mask(test[i]), levels=[0.5], colors="white", linewidths=1)
    for a in axes.ravel():
        a.axis("off")
    fig.suptitle(f"{name}: top = image, bottom = anomaly map (white outline = true defect)")
    fig.tight_layout()
    fig.savefig(OUT / f"examples_{slug(name)}.png", dpi=100)
    plt.close(fig)


def write_outputs(results):
    (OUT / "results.json").write_text(json.dumps(results, indent=2))
    rows = ["| Product | Train (good) | Test good / defect | Image AUROC | Pixel AUROC | Escape | False reject | Latency |",
            "|---|---|---|---|---|---|---|---|"]
    for r in results:
        rows.append(f"| {r['product']} | {r['train_images']} | {r['test_good']} / {r['test_defect']} | "
                    f"{r['image_auroc']:.3f} | {r['pixel_auroc']:.3f} | {r['escape']:.1%} | "
                    f"{r['false_reject']:.1%} | {r['latency_ms']:.0f} ms |")
    rob = ["| Product | " + " | ".join(PERTURBATIONS) + " |", "|---|" + "---|" * len(PERTURBATIONS)]
    for r in results:
        rob.append(f"| {r['product']} | " + " | ".join(f"{r['robustness'][p]:.0%}" for p in PERTURBATIONS) + " |")
    pics = "\n".join(f"![{r['product']}](tradeoff_{slug(r['product'])}.png)\n![{r['product']}](examples_{slug(r['product'])}.png)\n"
                     for r in results)
    (OUT / "REPORT.md").write_text(f"""# Results

Generated by `python -m anomaly.report` on {DEVICE}. Numbers come from `report/results.json`.
Threshold rule: at most {config.MAX_ESCAPE_RATE:.0%} escapes on the calibration half of the test images; escape and false-reject rates below are on the other (evaluation) half.

{chr(10).join(rows)}

## False rejects of good parts when line conditions drift (same threshold)

{chr(10).join(rob)}

{pics}
""")
    # Validation execution record: each test case against its pre-set acceptance criterion.
    lines = ["# Execution record (generated)", "",
             f"Run: {datetime.now(timezone.utc).date()} on {DEVICE}. Protocol: `test-protocol.md`. "
             "Each value is compared with the acceptance criterion fixed before the first run.", "",
             "| Test | Product | Result | Criterion | Pass/Fail |", "|---|---|---|---|---|"]
    for r in results:
        values = {"TP-01 image AUROC": r["image_auroc"], "TP-02 escape rate": r["escape"],
                  "TP-03 false-reject rate": r["false_reject"], "TP-04 pixel AUROC": r["pixel_auroc"],
                  "TP-05 latency ms": r["latency_ms"],
                  "TP-06 extra false rejects at +/-10% light": r["light_extra_false_reject"]}
        for test, v in values.items():
            op, limit = CRITERIA[test]
            lines.append(f"| {test} | {r['product']} | {v:.3f} | {op} {limit} | "
                         f"{'PASS' if passes(v, CRITERIA[test]) else '**FAIL**'} |")
    (config.ROOT / "docs" / "validation" / "execution-record.md").write_text("\n".join(lines) + "\n")


def main():
    OUT.mkdir(exist_ok=True)
    results = [run(d, c) for d, c in config.CATEGORIES]
    write_outputs(results)
    print(f"\nWrote {OUT / 'REPORT.md'} and docs/validation/execution-record.md")


if __name__ == "__main__":
    main()
