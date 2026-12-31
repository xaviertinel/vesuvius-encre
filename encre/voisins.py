"""Distance dans le rouleau entre les zones annotées des segments de Paris 4, d'après les maillages publics.

Sert à choisir des segments de test qui ne touchent pas ceux d'entraînement. Demande en plus :
pip install tifffile imagecodecs

Usage : python -m encre.voisins
"""
import argparse
import io
import itertools
import json
from pathlib import Path

import numpy as np

from . import segments as seg
from .donnees import etiquettes, lire

VOXEL_UM = 7.91
SCAN = "20230205180739-7.91um"


def points(xyz, masque, finesse):
    """Points 3D annotés, le maillage étant affiné `finesse` fois par interpolation."""
    h, l = xyz.shape[:2]
    gy, gx = np.arange((h - 1) * finesse) / finesse, np.arange((l - 1) * finesse) / finesse
    y, x = gy.astype(int), gx.astype(int)
    ok = (xyz > 0).all(-1)
    ok = ok[:-1, :-1] & ok[1:, :-1] & ok[:-1, 1:] & ok[1:, 1:]
    my, mx = (gy * masque.shape[0] / h).astype(int), (gx * masque.shape[1] / l).astype(int)
    i, j = np.nonzero(ok[y][:, x] & masque[my][:, mx])  # n'interpole que les points utiles
    a, b = (gy - y)[i, None].astype(np.float32), (gx - x)[j, None].astype(np.float32)
    y, x = y[i], x[j]
    return ((1 - a) * (1 - b) * xyz[y, x] + (1 - a) * b * xyz[y, x + 1]
            + a * (1 - b) * xyz[y + 1, x] + a * b * xyz[y + 1, x + 1])


def proches(a, b, um):
    """Part des points de `a` qui ont un point de `b` dans leur case ou une case voisine (cases de `um`)."""
    cle = lambda c: (c[..., 0] << 40) | (c[..., 1] << 20) | c[..., 2]
    cases = lambda p: (p / (um / VOXEL_UM)).astype(np.int64)
    autour = np.array(list(itertools.product((-1, 0, 1), repeat=3)))
    return float(np.isin(cle(cases(a)[:, None] + autour), np.unique(cle(cases(b)))).any(1).mean())


if __name__ == "__main__":
    import tifffile
    p = argparse.ArgumentParser()
    p.add_argument("--sortie", default="docs/etape4/voisins.json")
    a = p.parse_args()
    noms = [n for n in seg.REDUITS if n.startswith("phercparis4")]
    gros, fins = {}, {}
    for n in noms:
        ident = seg.REDUITS[n].split("/")[2]
        base = f"{seg.S3_RACINE}/PHercParis4/segments/{ident}/mesh/{ident}-on-{SCAN}.tifxyz"
        xyz = np.stack([tifffile.imread(io.BytesIO(lire(f"{base}/{c}.tif"))) for c in "xyz"], -1).astype(np.float32)
        masque = etiquettes(n, "supervision_mask", "donnees/annotations")
        gros[n], fins[n] = points(xyz, masque, 1), points(xyz, masque, 5)
    r = {f"cases_{um}um": {n: {o: round(proches(gros[n], fins[o], um), 4) for o in noms if o != n} for n in noms}
         for um in (60, 250)}
    Path(a.sortie).write_text(json.dumps(r, indent=1))
    for k, t in r.items():
        print(k)
        for n in noms:
            print(" ", n, {o.split("-")[1]: v for o, v in t[n].items()})
