"""Rassemble les mesures de l'étape 4. Le point « 0 cm² » vient de l'étape 3 (mêmes réglages).

Usage : python -m encre.bilan_ajout --entree sorties/colab/encre-d --sortie docs/etape4
"""
import argparse
import json
from pathlib import Path

import numpy as np

from . import segments as seg
from .bilan_transfert import rassembler

BRAS = ("mixte-0", "mixte-0.5", "mixte-2", "seul-2", "mixte-8", "mixte-tout")


def bilan(vus, surfaces, graines=(0, 1, 2)):
    """Moyenne simple des segments pour chaque graine. Une mesure manquante arrête tout."""
    lignes = []
    for b in BRAS:
        a = np.array([[vus[n, f"{b}_g{g}"]["auc"] for n in seg.TESTS_AJOUT] for g in graines])
        lignes.append({"bras": b, "cm2": round(float(np.mean([surfaces[b, g] for g in graines])), 2),
                       "auc_par_graine": a.mean(1).round(4).tolist(), "auc_moyenne": round(float(a.mean()), 4),
                       "par_segment": dict(zip(seg.TESTS_AJOUT, a.mean(0).round(4).tolist()))})
    zero = lignes[0]["auc_par_graine"]
    for l in lignes:
        l["aide"] = all(x > z for x, z in zip(l["auc_par_graine"], zero))
        l["atteint_080"] = min(l["auc_par_graine"]) >= 0.80
    return lignes


def dessiner(lignes, clarte, chemin):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7.5, 4.4), dpi=160)
    mixtes = [l for l in lignes if l["bras"].startswith("mixte")]
    ax.plot(range(len(mixtes)), [l["auc_moyenne"] for l in mixtes], color="#2f5d8a", lw=2, zorder=2)
    for i, l in enumerate(mixtes):
        ax.scatter([i] * 3, l["auc_par_graine"], color="#2f5d8a", s=28, alpha=0.6, zorder=3,
                   label="PHerc. 0139 + Paris 4" if i == 0 else None)
    seul = next(l for l in lignes if l["bras"] == "seul-2")
    ax.scatter([2.12] * 3, seul["auc_par_graine"], color="#c98a2b", s=28, alpha=0.8, zorder=3, label="Paris 4 seul")
    ax.axhline(clarte, color="#8a8a8a", ls="--", lw=1.2, label="clarté du scan seule")
    ax.set_xticks(range(len(mixtes)), [f"{l['cm2']:.1f}".replace(".", ",") for l in mixtes])
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.2f}".replace(".", ","))
    ax.set_xlabel("Surface annotée de Paris 4 ajoutée (cm²)")
    ax.set_ylabel("AUC sur 4 segments de Paris 4 jamais vus")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=9)
    fig.tight_layout()
    fig.savefig(chemin)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--entree", required=True)
    p.add_argument("--etape3", default="docs/etape3/resultats.json")
    p.add_argument("--sortie", default="docs/etape4")
    a = p.parse_args()
    vus = rassembler(a.entree)
    anciens = {(m["segment"], m["modele"]): m for m in json.loads(Path(a.etape3).read_text())["mesures"]}
    for g in range(3):
        for n in (*seg.TESTS_AJOUT, *seg.AUTRES_AJOUT):
            vus[n, f"mixte-0_g{g}"] = {**anciens[n, f"reduit-final_g{g}"], "modele": f"mixte-0_g{g}"}
    surfaces = {("mixte-0", g): 0.0 for g in range(3)}
    for f in Path(a.entree).rglob("surface.json"):
        s = json.loads(f.read_text())
        surfaces[s["bras"], s["graine"]] = s["cm2_paris4"]
    l = bilan(vus, surfaces)
    clarte = float(np.mean([anciens[n, "clarte"]["auc"] for n in seg.TESTS_AJOUT]))
    autres = {n: {b: [vus[n, f"{b}_g{g}"]["auc"] for g in range(3)] for b in ("mixte-0", "mixte-tout")} for n in seg.AUTRES_AJOUT}
    d = Path(a.sortie)
    d.mkdir(parents=True, exist_ok=True)
    (d / "resultats.json").write_text(json.dumps({"bras": l, "clarte": round(clarte, 4), "autres_rouleaux": autres,
                                                  "mesures": list(vus.values())}, indent=1, ensure_ascii=False))
    dessiner(l, clarte, d / "ajout.png")
    for x in l:
        print(x)
    print("clarté", round(clarte, 4))
    for n, x in autres.items():
        print(n, x)
