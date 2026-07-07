"""Fine-tune the LightweightOralCNN on an ImageFolder dataset (pj.md 6.3).

Expects:
    data/train/{Healthy,OPMD,OSCC}/*.jpg
    data/val/{Healthy,OPMD,OSCC}/*.jpg   (optional)

Uses class-weighted CrossEntropy to counter imbalance (OSCC is the rare class)
and the augmentation recipe from the sources. Saves weights to app/weights.pt,
which flips inference.py from DEMO to MODEL mode automatically.

Run:
    python -m train.train --epochs 15 --batch 32
"""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms

import config
from app.model import build_model, param_count

TRAIN_DIR = config.DATA_DIR / "train"
VAL_DIR = config.DATA_DIR / "val"

_norm = transforms.Normalize(config.IMAGENET_MEAN, config.IMAGENET_STD)

train_tf = transforms.Compose([
    transforms.Resize((config.INPUT_SIZE, config.INPUT_SIZE)),
    transforms.RandomRotation(15),                       # ±15°
    transforms.RandomHorizontalFlip(),
    transforms.RandomAffine(0, translate=(0.1, 0.2), scale=(0.9, 1.1)),
    transforms.ColorJitter(brightness=0.2, contrast=0.2),
    transforms.ToTensor(),
    _norm,
])
eval_tf = transforms.Compose([
    transforms.Resize((config.INPUT_SIZE, config.INPUT_SIZE)),
    transforms.ToTensor(),
    _norm,
])


def class_weights(ds: datasets.ImageFolder) -> torch.Tensor:
    counts = Counter(y for _, y in ds.samples)
    n = len(ds.samples)
    # inverse-frequency weights, normalized
    w = torch.tensor([n / (len(counts) * counts[i]) for i in range(len(counts))],
                     dtype=torch.float32)
    return w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-3)
    args = ap.parse_args()

    if not TRAIN_DIR.exists():
        raise SystemExit(
            f"No training data at {TRAIN_DIR}\n"
            f"Create data/train/<class>/*.jpg for classes: {config.CLASSES}")

    device = "cuda" if torch.cuda.is_available() else (
        "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"device: {device}")

    train_ds = datasets.ImageFolder(TRAIN_DIR, transform=train_tf)
    assert train_ds.classes == config.CLASSES, (
        f"folder classes {train_ds.classes} != {config.CLASSES}")
    train_dl = DataLoader(train_ds, batch_size=args.batch, shuffle=True, num_workers=2)

    val_dl = None
    if VAL_DIR.exists():
        val_ds = datasets.ImageFolder(VAL_DIR, transform=eval_tf)
        val_dl = DataLoader(val_ds, batch_size=args.batch, num_workers=2)

    model = build_model().to(device)
    print(f"params: {param_count(model)/1e6:.2f}M")
    weights = class_weights(train_ds).to(device)
    print(f"class weights: {weights.tolist()}")
    crit = nn.CrossEntropyLoss(weight=weights)
    opt = torch.optim.Adam(model.parameters(), lr=args.lr)

    for ep in range(1, args.epochs + 1):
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
        msg = f"epoch {ep:02d}  train_loss={loss_sum/tot:.3f} acc={correct/tot:.3f}"

        if val_dl:
            model.eval()
            vc, vt = 0, 0
            with torch.no_grad():
                for x, y in val_dl:
                    x, y = x.to(device), y.to(device)
                    vc += (model(x).argmax(1) == y).sum().item()
                    vt += x.size(0)
            msg += f"  val_acc={vc/vt:.3f}"
        print(msg)

    torch.save(model.state_dict(), config.WEIGHTS)
    print(f"saved weights -> {config.WEIGHTS}")


if __name__ == "__main__":
    main()
