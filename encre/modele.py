"""Petit modèle : une entrée 3D qui résume la profondeur, puis un U-Net 2D.

L'idée de l'entrée 3D vient de la recette officielle `hybrid_3d2d` (villa, licence MIT).
"""
import torch
from torch import nn

PROFONDEUR = 17


def bloc(a, b):
    return nn.Sequential(
        nn.Conv2d(a, b, 3, padding=1, bias=False), nn.GroupNorm(8, b), nn.SiLU(),
        nn.Conv2d(b, b, 3, padding=1, bias=False), nn.GroupNorm(8, b), nn.SiLU())


class Lecteur(nn.Module):
    def __init__(self, base=32, tige=16):
        super().__init__()
        self.tige = nn.Sequential(
            nn.Conv3d(1, tige, 3, padding=1, bias=False), nn.GroupNorm(4, tige), nn.SiLU(),
            nn.Conv3d(tige, tige, 3, padding=1, bias=False), nn.GroupNorm(4, tige), nn.SiLU())
        self.poids = nn.Conv3d(tige, 1, 1)
        nn.init.zeros_(self.poids.weight)
        nn.init.zeros_(self.poids.bias)
        c = [base, base * 2, base * 4, base * 8]
        self.bas = nn.ModuleList([bloc(2 * tige, c[0]), bloc(c[0], c[1]), bloc(c[1], c[2]), bloc(c[2], c[3])])
        self.monte = nn.ModuleList([nn.ConvTranspose2d(c[i + 1], c[i], 2, 2) for i in (2, 1, 0)])
        self.haut = nn.ModuleList([bloc(2 * c[i], c[i]) for i in (2, 1, 0)])
        self.fin = nn.Conv2d(c[0], 1, 1)

    def forward(self, x):
        """x : (lot, 17, Y, X) normalisé. Rend un score d'encre (lot, Y, X)."""
        f = self.tige(x[:, None])
        attention = torch.softmax(self.poids(f).float(), 2).to(f.dtype)
        x = torch.cat([(f * attention).sum(2), f.amax(2)], 1)
        sauts = []
        for i, b in enumerate(self.bas):
            x = b(x if i == 0 else nn.functional.max_pool2d(x, 2))
            sauts.append(x)
        for monte, haut, saut in zip(self.monte, self.haut, reversed(sauts[:-1])):
            x = haut(torch.cat([monte(x), saut], 1))
        return self.fin(x)[:, 0]


def normaliser(x):
    """Centre et réduit chaque carré, sans mélanger les carrés entre eux."""
    x = x.float()
    dims = (1, 2, 3)
    return ((x - x.mean(dims, keepdim=True)) / (x.std(dims, keepdim=True) + 1e-3)).clamp(-5, 5)


def natif(ou):
    """Vrai si le GPU gère le bfloat16. Le T4 l'émule très lentement."""
    return ou.type == "cuda" and torch.cuda.is_bf16_supported(including_emulation=False)


def calcul(ou):
    """Calcul allégé : bfloat16 si le GPU le gère, sinon float16 (à entraîner avec un GradScaler)."""
    return torch.autocast(ou.type, torch.bfloat16 if natif(ou) else torch.float16, enabled=ou.type == "cuda")
