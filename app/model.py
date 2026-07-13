"""Lightweight Oral CNN — VGG-style blocks + ResNet shortcuts (pj.md 6.1).

Design target from the source paper's custom model:
~4M params, small memory footprint, fast inference — suited for
low-resource / mobile screening. Beats ResNet-50 in the cited study.
"""
from __future__ import annotations

import torch
import torch.nn as nn

import config


class ResidualBlock(nn.Module):
    """Two 3x3 convs (VGG-style) with a residual shortcut (ResNet-style)."""

    def __init__(self, in_ch: int, out_ch: int, stride: int = 1):
        super().__init__()
        self.conv1 = nn.Conv2d(in_ch, out_ch, 3, stride=stride, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(out_ch)
        self.conv2 = nn.Conv2d(out_ch, out_ch, 3, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(out_ch)
        self.act = nn.ReLU(inplace=True)

        # project shortcut when shape changes
        if stride != 1 or in_ch != out_ch:
            self.short = nn.Sequential(
                nn.Conv2d(in_ch, out_ch, 1, stride=stride, bias=False),
                nn.BatchNorm2d(out_ch),
            )
        else:
            self.short = nn.Identity()

    def forward(self, x):
        out = self.act(self.bn1(self.conv1(x)))
        out = self.bn2(self.conv2(out))
        out = out + self.short(x)
        return self.act(out)


class LightweightOralCNN(nn.Module):
    def __init__(self, num_classes: int = config.NUM_CLASSES):
        super().__init__()
        self.stem = nn.Sequential(
            nn.Conv2d(3, 32, 3, stride=2, padding=1, bias=False),  # 224 -> 112
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
        )
        self.layer1 = ResidualBlock(32, 64, stride=2)    # 112 -> 56
        self.layer2 = ResidualBlock(64, 128, stride=2)   # 56 -> 28
        self.layer3 = ResidualBlock(128, 256, stride=2)  # 28 -> 14
        self.layer4 = ResidualBlock(256, 384, stride=2)  # 14 -> 7
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.drop = nn.Dropout(0.3)
        self.fc = nn.Linear(384, num_classes)

    def forward(self, x):
        x = self.stem(x)
        x = self.layer1(x)
        x = self.layer2(x)
        x = self.layer3(x)
        x = self.layer4(x)
        x = self.pool(x).flatten(1)
        return self.fc(self.drop(x))


def build_model(arch: str = "custom", num_classes: int = config.NUM_CLASSES,
                pretrained: bool = False) -> nn.Module:
    """Build a classifier by architecture name.

    "custom"             : the from-scratch LightweightOralCNN above.
    "mobilenet_v3_large" : ImageNet-pretrained backbone with a new head —
                           the right choice when training data is scarce
                           (hundreds of images), still fast on CPU.
    """
    if arch == "custom":
        return LightweightOralCNN(num_classes)
    if arch == "mobilenet_v3_large":
        from torchvision import models
        weights = models.MobileNet_V3_Large_Weights.DEFAULT if pretrained else None
        m = models.mobilenet_v3_large(weights=weights)
        m.classifier[3] = nn.Linear(m.classifier[3].in_features, num_classes)
        return m
    raise ValueError(f"unknown arch: {arch!r}")


def param_count(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters())


if __name__ == "__main__":
    m = build_model()
    n = param_count(m)
    dummy = torch.randn(1, 3, config.INPUT_SIZE, config.INPUT_SIZE)
    out = m(dummy)
    print(f"params: {n:,} ({n/1e6:.2f}M)")
    print(f"output shape: {tuple(out.shape)}")
