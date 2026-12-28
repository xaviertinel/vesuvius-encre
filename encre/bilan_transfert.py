"""Rassemble les mesures de l'étape 3 : tableau par rouleau, chiffres bruts et figure.

Usage : python -m encre.bilan_transfert --entree sorties/colab/encre-c --sortie docs/etape3
"""
import argparse
import json
from pathlib import Path

import numpy as np

from . import segments as seg

ROULEAUX = {"pherc0139": "PHerc. 0139\n(même rouleau)", "pherc1667": "PHerc. 1667",
            "phercparis4": "PHerc. Paris 4", "pherc0814": "PHerc. 0814"}
FAMILLES = ("natif", "reduit", "reduit-final", "clarte", "vierge")


def rassembler(entree):
    vus = {}
    for f in sorted(Path(entree).rglob("mesures/*__*.json")):
        r = json.loads(f.read_text())
        cle = (r["segment"], r["modele"])
        if vus.setdefault(cle, r) != r:
            raise ValueError(f"deux mesures différentes pour {cle}")
    return vus


def par_rouleau(vus, graines=(0, 1, 2)):
    """Moyenne simple des segments, d'abord par graine, puis entre graines. Tout manque arrête."""
    lignes = []
    for r in ROULEAUX:
        noms = [n for n in seg.TESTS_REDUITS if n.split("-")[0] == r]
        ligne = {"rouleau": r, "segments": len(noms), "cm2": round(sum(vus[n, "clarte"]["cm2"] for n in noms), 2)}
        for f in FAMILLES:
            cles = [f] if f in ("clarte", "vierge") else [f"{f}_g{g}" for g in graines]
            ligne[f] = [round(float(np.mean([vus[n, c]["auc"] for n in noms])), 4) for c in cles]
        ligne["passe"] = min(ligne["reduit"]) > max(0.55, ligne["clarte"][0])
        lignes.append(ligne)
    return lignes


def dessiner(lignes, chemin):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4.4), dpi=160)
    styles = (("clarte", "clarté du scan seule", "#8a8a8a", "s"),
              ("natif", "entraîné sur l'autre type de scan", "#c98a2b", "o"),
              ("reduit", "entraîné sur le même type de scan", "#2f5d8a", "o"))
    for k, (f, nom, couleur, forme) in enumerate(styles):
        for i, l in enumerate(lignes):
            x = i + (k - 1) * 0.2
            ax.scatter([x] * len(l[f]), l[f], color=couleur, marker=forme, s=26, alpha=0.55, zorder=3,
                       label=nom if i == 0 else None)
            ax.plot([x - 0.07, x + 0.07], [np.mean(l[f])] * 2, color=couleur, lw=2.2, zorder=2)
    ax.axhline(0.5, color="#bbbbbb", lw=1)
    ax.text(len(lignes) - 0.52, 0.503, "hasard", color="#8a8a8a", fontsize=8, ha="right", va="bottom")
    ax.set_xticks(range(len(lignes)), [ROULEAUX[l["rouleau"]] for l in lignes])
    ax.set_xlim(-0.5, len(lignes) - 0.5)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.2f}".replace(".", ","))
    ax.set_ylabel("AUC (un point = un entraînement)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=9)
    fig.tight_layout()
    fig.savefig(chemin)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--entree", default="sorties/colab")
    p.add_argument("--sortie", default="docs/etape3")
    a = p.parse_args()
    vus = rassembler(a.entree)
    l = par_rouleau(vus)
    d = Path(a.sortie)
    d.mkdir(parents=True, exist_ok=True)
    (d / "resultats.json").write_text(json.dumps({"par_rouleau": l, "mesures": list(vus.values())}, indent=1, ensure_ascii=False))
    dessiner(l, d / "transfert.png")
    for x in l:
        print(x)
