"""Arsitektur penelitian, disalin tanpa perubahan perilaku dari sel 61 notebook (MODEL_SOURCE).

Nama atribut dan buffer sengaja dipertahankan supaya state_dict asli dimuat dengan strict=True.
Kesetaraan dengan sumber notebook diperiksa di tests/test_paritas.py.
"""

import torch
from torch import nn
from torch.nn import functional as F
from torchvision.models import convnext_tiny, resnet50


class SkinModel(nn.Module):
    """Proyeksi mengikuti bidang penerimaan operasi nyata, tanpa hook persisten."""

    def __init__(self, arch, guard=None):
        super().__init__()
        self.arch = arch
        self.guarded = guard is not None
        if arch == "CN":
            self.backbone = convnext_tiny(weights=None, num_classes=10)
        elif arch == "RN":
            self.backbone = resnet50(weights=None, num_classes=10)
        else:
            raise ValueError("Arsitektur harus CN atau RN.")
        mask = torch.zeros((224, 224), dtype=torch.bool) if guard is None else torch.as_tensor(guard, dtype=torch.bool)
        if mask.shape != (224, 224) or self.guarded and not mask.any():
            raise ValueError("Guard harus berupa bidang 224 × 224 dengan area aktif.")
        self.register_buffer("guard", mask[None, None].clone())
        first, pooled = self.project(self.guard)
        self.register_buffer("guard_stem", first)
        self.register_buffer("guard_pool", pooled)

    @staticmethod
    def support(mask, op):
        # ANY pada setiap footprint. Padding di luar citra tidak menambah dukungan.
        return F.max_pool2d(mask.float(), op.kernel_size, op.stride, op.padding,
                            op.dilation, ceil_mode=getattr(op, "ceil_mode", False)) > 0

    def project(self, mask):
        b = self.backbone
        if self.arch == "CN":
            first = self.support(mask, b.features[0][0])
            return first, first
        first = self.support(mask, b.conv1)
        return first, self.support(first, b.maxpool)

    def forward(self, x, train_guard=None):
        b = self.backbone
        if not self.guarded:
            return b(x)
        if train_guard is not None:
            if not self.training or train_guard.shape != (x.size(0), 1, 224, 224):
                raise ValueError("Mask dinamis hanya untuk batch latih yang selaras.")
            first, pooled = self.project(train_guard)
        else:
            first, pooled = self.guard_stem, self.guard_pool
        if self.arch == "CN":
            x = b.features[0](x).masked_fill(first, 0.)
            for block in list(b.features.children())[1:]:
                x = block(x)
            return b.classifier(b.avgpool(x))
        x = b.relu(b.bn1(b.conv1(x))).masked_fill(first, 0.)
        x = b.maxpool(x).masked_fill(pooled, 0.)
        x = b.layer4(b.layer3(b.layer2(b.layer1(x))))
        return b.fc(torch.flatten(b.avgpool(x), 1))

    def load_state_dict(self, *args, **kwargs):
        result = super().load_state_dict(*args, **kwargs)
        a, b = self.project(self.guard)
        if bool(self.guard.any()) != self.guarded or not torch.equal(a, self.guard_stem) or not torch.equal(b, self.guard_pool):
            raise ValueError("Kondisi atau proyeksi mask checkpoint tidak sesuai.")
        return result
