"""Rassemble les résultats de l'étape 2 : tableau, fichier résumé et courbe.

Usage : python -m encre.courbe --entree sorties/colab --sortie docs/etape2
"""
import argparse
import json
from pathlib import Path

import numpy as np


def rassembler(entree):
    """Un résultat par (graine, part). Un doublon identique est ignoré, un désaccord arrête tout."""
    vus = {}
    for f in sorted(Path(entree).rglob("graine*_part*/resultat.json")):
        r = json.loads(f.read_text())
        cle = (r["graine"], r["part"])
        if vus.setdefault(cle, r) != r:
            raise ValueError(f"deux résultats différents pour {cle}")
    return [vus[c] for c in sorted(vus)]


def resume(resultats):
    lignes = []
    for part in sorted({r["part"] for r in resultats}, reverse=True):
        g = [r for r in resultats if r["part"] == part]
        a = np.array([r["meilleur"]["auc"] for r in g])
        lignes.append({"part": part, "essais": len(g), "cm2": round(float(np.mean([r["cm2"] for r in g])), 3),
                       "auc_moyenne": round(float(a.mean()), 3), "auc_min": round(float(a.min()), 3),
                       "auc_max": round(float(a.max()), 3),
                       "auc_final": round(float(np.mean([r["final"]["auc"] for r in g])), 3),
                       "auc_validation": round(float(np.mean([r["auc_validation"] for r in g])), 3)})
    return lignes


def dessiner(resultats, lignes, chemin):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7.5, 4.4), dpi=160)
    ax.plot([l["cm2"] for l in lignes], [l["auc_moyenne"] for l in lignes], color="#2f5d8a", lw=2, label="moyenne", zorder=2)
    ax.scatter([r["cm2"] for r in resultats], [r["meilleur"]["auc"] for r in resultats],
               color="#2f5d8a", s=28, alpha=0.55, label="un entraînement", zorder=3)
    ax.axhline(0.534, color="#8a8a8a", ls="--", lw=1.2, label="clarté du scan seule")
    ax.set_xscale("log")
    x = [l["cm2"] for l in lignes]
    ax.set_xticks(x, [f"{v:.2f}".replace(".", ",") for v in x])
    ax.minorticks_off()
    ax.set_ylim(0.5, 0.95)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.2f}".replace(".", ","))
    ax.set_xlabel("Surface annotée pour l'entraînement (cm², échelle log)")
    ax.set_ylabel("AUC sur w035, jamais vu")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(chemin)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--entree", default="sorties/colab")
    p.add_argument("--sortie", default="docs/etape2")
    a = p.parse_args()
    r = rassembler(a.entree)
    l = resume(r)
    d = Path(a.sortie)
    d.mkdir(parents=True, exist_ok=True)
    (d / "resultats.json").write_text(json.dumps({"resume": l, "essais": r}, indent=1, ensure_ascii=False))
    dessiner(r, l, d / "courbe.png")
    for x in l:
        print(x)
