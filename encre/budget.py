"""Étape 2 : quel score obtient-on avec moins d'encre annotée ?

Le même modèle est entraîné sur une part des annotations, tirée par blocs de 2,4 mm.
Pour une graine donnée, les petites parts sont incluses dans les grandes.
Chaque graine change à la fois les blocs tirés et l'initialisation du modèle.

Usage : python -m encre.budget --config colab/etape2.json --graines 0 1
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

from . import segments as seg
from .entrainer import appareil, charger, entrainer
from .mesure import resumer
from .modele import Lecteur
from .predire import carte


def reduire(encres, masques, part, graine, bloc=256):
    """Garde environ `part` de la surface annotée. Rend les nouveaux masques."""
    if part >= 1:
        return [m.copy() for m in masques]
    blocs = [(k, y, x) for k, m in enumerate(masques) for y in range(0, m.shape[0], bloc)
             for x in range(0, m.shape[1], bloc) if m[y:y + bloc, x:x + bloc].any()]
    but = part * sum(int(m.sum()) for m in masques)
    sortie, surface = [np.zeros_like(m) for m in masques], 0
    a_encre = a_fond = False
    for i in np.random.default_rng(graine).permutation(len(blocs)):
        k, y, x = blocs[i]
        c = np.s_[y:y + bloc, x:x + bloc]
        sortie[k][c] = masques[k][c]
        surface += int(masques[k][c].sum())
        a_encre |= bool((masques[k][c] & encres[k][c]).any())
        a_fond |= bool((masques[k][c] & ~encres[k][c]).any())
        if surface >= but and a_encre and a_fond:
            break
    return sortie


def serie(cfg, graines):
    ou = appareil()
    brut = [charger(n, cfg["donnees"]) for n in seg.ENTRAINEMENT]
    volumes = [torch.from_numpy(v).to(ou) for v, _, _ in brut]
    encres, masques = [e for _, e, _ in brut], [m for _, _, m in brut]
    del brut
    validation, test = (charger(n, cfg["donnees"]) for n in (seg.VALIDATION, seg.TEST))
    for graine in graines:
        for part in cfg["parts"]:
            sortie = Path(cfg["sortie"]) / f"graine{graine}_part{round(part * 100):03d}"
            if (sortie / "resultat.json").exists():
                continue
            gardes = reduire(encres, masques, part, graine)
            donnees = [(v, torch.from_numpy(e).to(ou), torch.from_numpy(m).to(ou))
                       for v, e, m in zip(volumes, encres, gardes)]
            un = {**cfg, "graine": graine, "part": part, "sortie": str(sortie)}
            print(f"== graine {graine}, part {part}", flush=True)
            entrainer(un, donnees, validation)
            r = {"graine": graine, "part": part,
                 "cm2": round(sum(int(m.sum()) for m in gardes) * 9.362e-4 ** 2, 4)}
            modele = Lecteur(cfg["base"]).to(ou)
            for nom in ("meilleur", "final"):
                e = torch.load(sortie / f"{nom}.pt", map_location=ou, weights_only=True)
                modele.load_state_dict(e["modele"])
                v, enc, mas = test
                r[nom] = {"iteration": e["i"], **resumer(carte(modele, v, ou, zone=mas, cote=cfg["cote"]), enc, mas)}
            r["auc_validation"] = max(j["auc_validation"] for j in json.loads((sortie / "journal.json").read_text()))
            (sortie / "resultat.json").write_text(json.dumps(r, indent=1))
            (sortie / "dernier.pt").unlink()
            print(json.dumps(r), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True)
    p.add_argument("--graines", type=int, nargs="+", required=True)
    a = p.parse_args()
    serie(json.loads(Path(a.config).read_text()), a.graines)
