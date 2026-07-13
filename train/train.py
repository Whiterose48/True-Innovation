"""Train the oral lesion classifier (pj.md 6.3).

Default: transfer learning — ImageNet-pretrained MobileNetV3-Large with a new
3-class head. With hackathon-scale data (hundreds of images) a pretrained
backbone is the difference between coin-flip accuracy and a usable model;
the from-scratch LightweightOralCNN is still available via --arch custom.

Expects:
    data/train/{Healthy,OPMD,OSCC}/*.jpg
    data/val/{Healthy,OPMD,OSCC}/*.jpg    optional — if absent, a stratified
                                          20% split is carved from data/train

Key properties:
  - training images run through the SAME enhance (denoise+CLAHE) and
    INTER_AREA resize the server applies at inference -> no train/serve skew
  - class-weighted CrossEntropy against imbalance (OSCC is the rare class)
  - checkpoint chosen by val macro-F1, not train accuracy
  - phase 1 trains only the new head (frozen backbone), phase 2 fine-tunes
    everything at 10x lower LR
  - saves {"arch", "classes", "state_dict"} to app/weights.pt; inference.py
    flips DEMO -> MODEL automatically on next start.

Run:
    python -m train.train --epochs 20 --batch 32
"""
from __future__ import annotations

import argparse
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, transforms

import config
from app.model import build_model, param_count
from app.preprocessing import enhance_rgb, resize_rgb

_norm = transforms.Normalize(config.IMAGENET_MEAN, config.IMAGENET_STD)


class Enhance:
    """PIL -> PIL: the exact denoise+CLAHE+resize code path serving uses."""

    def __call__(self, img: Image.Image) -> Image.Image:
        rgb = enhance_rgb(np.array(img.convert("RGB")))
        return Image.fromarray(resize_rgb(rgb))


train_tf = transforms.Compose([
    Enhance(),
    transforms.RandomRotation(15),                       # ±15°
    transforms.RandomHorizontalFlip(),
    transforms.RandomAffine(0, translate=(0.1, 0.2), scale=(0.9, 1.1)),
    transforms.ColorJitter(brightness=0.2, contrast=0.2),
    transforms.ToTensor(),
    _norm,
])
eval_tf = transforms.Compose([
    Enhance(),
    transforms.ToTensor(),
    _norm,
])


def stratified_split(targets: list[int], val_frac: float = 0.2, seed: int = 42):
    """Per-class shuffled index split so tiny/rare classes appear in both sets."""
    by_class: dict[int, list[int]] = defaultdict(list)
    for i, t in enumerate(targets):
        by_class[t].append(i)
    rng = random.Random(seed)
    train_idx, val_idx = [], []
    for idxs in by_class.values():
        rng.shuffle(idxs)
        n_val = max(1, int(round(len(idxs) * val_frac)))
        val_idx += idxs[:n_val]
        train_idx += idxs[n_val:]
    return train_idx, val_idx


def class_weights(targets: list[int], num_classes: int) -> torch.Tensor:
    counts = Counter(targets)
    n = len(targets)
    return torch.tensor(
        [n / (num_classes * max(1, counts[i])) for i in range(num_classes)],
        dtype=torch.float32)


def confusion(preds: torch.Tensor, targets: torch.Tensor, k: int) -> torch.Tensor:
    cm = torch.zeros(k, k, dtype=torch.long)
    for t, p in zip(targets.tolist(), preds.tolist()):
        cm[t, p] += 1
    return cm


def macro_f1(cm: torch.Tensor) -> tuple[float, list[float]]:
    f1s = []
    for i in range(cm.size(0)):
        tp = cm[i, i].item()
        fp = cm[:, i].sum().item() - tp
        fn = cm[i, :].sum().item() - tp
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * prec * rec / (prec + rec) if prec + rec else 0.0)
    return sum(f1s) / len(f1s), f1s


def set_backbone_frozen(model: nn.Module, arch: str, frozen: bool):
    """Freeze/unfreeze everything except the classifier head."""
    if arch == "mobilenet_v3_large":
        for p in model.features.parameters():
            p.requires_grad = not frozen
    # "custom" trains end-to-end from scratch; freezing makes no sense there.


@torch.no_grad()
def evaluate(model: nn.Module, dl: DataLoader, device: str, k: int):
    model.eval()
    all_p, all_t = [], []
    for x, y in dl:
        out = model(x.to(device))
        all_p.append(out.argmax(1).cpu())
        all_t.append(y)
    cm = confusion(torch.cat(all_p), torch.cat(all_t), k)
    f1, per_class = macro_f1(cm)
    acc = cm.diag().sum().item() / max(1, cm.sum().item())
    return acc, f1, per_class, cm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", default="mobilenet_v3_large",
                    choices=["mobilenet_v3_large", "custom"])
    ap.add_argument("--epochs", type=int, default=14)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--label-smoothing", type=float, default=0.1)
    ap.add_argument("--freeze-epochs", type=int, default=3,
                    help="epochs to train only the head before full fine-tune")
    ap.add_argument("--val-frac", type=float, default=0.2)
    ap.add_argument("--data-dir", default=str(config.DATA_DIR / "train"),
                    help="ImageFolder root (a <class>/*.jpg tree)")
    ap.add_argument("--out", default=str(config.WEIGHTS),
                    help="checkpoint path to save the best model to")
    args = ap.parse_args()

    TRAIN_DIR = Path(args.data_dir)
    VAL_DIR = TRAIN_DIR.parent / (TRAIN_DIR.name.replace("train", "val")
                                  if "train" in TRAIN_DIR.name else "val")
    out_path = Path(args.out)

    if not TRAIN_DIR.exists():
        raise SystemExit(
            f"No training data at {TRAIN_DIR}\n"
            f"Build it first (prep_data.py / prep_dental.py).")

    device = "cuda" if torch.cuda.is_available() else (
        "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"device: {device}")

    # --- datasets ---
    if VAL_DIR.exists():
        train_ds = datasets.ImageFolder(TRAIN_DIR, transform=train_tf)
        val_ds = datasets.ImageFolder(VAL_DIR, transform=eval_tf)
        assert val_ds.classes == train_ds.classes
        train_targets = [y for _, y in train_ds.samples]
    else:
        # same folder twice with different transforms, disjoint indices
        full_train = datasets.ImageFolder(TRAIN_DIR, transform=train_tf)
        full_eval = datasets.ImageFolder(TRAIN_DIR, transform=eval_tf)
        targets = [y for _, y in full_train.samples]
        tr_idx, va_idx = stratified_split(targets, args.val_frac)
        train_ds = Subset(full_train, tr_idx)
        val_ds = Subset(full_eval, va_idx)
        train_ds.classes = full_train.classes  # keep the assert below working
        train_targets = [targets[i] for i in tr_idx]
        print(f"no data/val -> stratified split: "
              f"{len(tr_idx)} train / {len(va_idx)} val")

    # Train on whatever classes are actually present (prep_data may drop an
    # empty class, e.g. no OPMD data yet -> a valid 2-class Healthy/OSCC model).
    classes = list(getattr(train_ds, "classes"))
    num_classes = len(classes)
    print(f"[note] training {num_classes}-class {classes}")

    train_dl = DataLoader(train_ds, batch_size=args.batch, shuffle=True,
                          num_workers=2)
    val_dl = DataLoader(val_ds, batch_size=args.batch, num_workers=2)

    # --- model / loss / optimizer ---
    model = build_model(args.arch, num_classes=num_classes, pretrained=True).to(device)
    print(f"arch: {args.arch}  params: {param_count(model)/1e6:.2f}M")
    weights = class_weights(train_targets, num_classes).to(device)
    print(f"class weights: {[round(w, 3) for w in weights.tolist()]}")
    # label_smoothing calibrates confidence: without it the model saturates to
    # 100%/0% on tiny data (a meaningless, dangerous number on a screening UI).
    crit = nn.CrossEntropyLoss(weight=weights, label_smoothing=args.label_smoothing)

    frozen = args.arch == "mobilenet_v3_large" and args.freeze_epochs > 0
    set_backbone_frozen(model, args.arch, frozen)
    opt = torch.optim.AdamW(
        (p for p in model.parameters() if p.requires_grad),
        lr=args.lr, weight_decay=1e-4)

    best_f1 = -1.0
    for ep in range(1, args.epochs + 1):
        if frozen and ep == args.freeze_epochs + 1:
            frozen = False
            set_backbone_frozen(model, args.arch, False)
            opt = torch.optim.AdamW(model.parameters(), lr=args.lr * 0.1,
                                    weight_decay=1e-4)
            print(f"epoch {ep:02d}  unfroze backbone, lr -> {args.lr * 0.1:g}")

        model.train()
        tot, correct, loss_sum = 0, 0, 0.0
        for x, y in train_dl:
            x, y = x.to(device), y.to(device)
            opt.zero_grad()
            out = model(x)
            loss = crit(out, y)
            loss.backward()
            opt.step()
            loss_sum += loss.item() * x.size(0)
            correct += (out.argmax(1) == y).sum().item()
            tot += x.size(0)

        acc, f1, per_class, cm = evaluate(model, val_dl, device, num_classes)
        star = ""
        if f1 > best_f1:
            best_f1 = f1
            ckpt = {"arch": args.arch, "classes": classes,
                    "state_dict": {k: v.cpu() for k, v in model.state_dict().items()}}
            torch.save(ckpt, out_path)
            star = "  * saved"
        print(f"epoch {ep:02d}  train_loss={loss_sum/tot:.3f} "
              f"acc={correct/tot:.3f}  val_acc={acc:.3f} "
              f"val_macroF1={f1:.3f}{star}")

    print(f"\nbest val macro-F1: {best_f1:.3f} -> {out_path}")
    print("per-class F1 at last epoch:",
          {c: round(v, 3) for c, v in zip(classes, per_class)})
    print("confusion matrix (rows=true, cols=pred):")
    print("            " + "  ".join(f"{c:>8s}" for c in classes))
    for i, c in enumerate(classes):
        print(f"  {c:>8s}  " + "  ".join(f"{cm[i, j].item():8d}"
                                         for j in range(num_classes)))


if __name__ == "__main__":
    main()
