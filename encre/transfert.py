"""Étape 3 : un modèle entraîné sur PHerc. 0139 lit-il un autre rouleau ?

Deux familles de modèles, mêmes segments d'entraînement et mêmes réglages :
- `natif` : les modèles de l'étape 2 (100 %), entraînés sur le scan à 9,362 µm
- `reduit` : entraînés ici sur le scan à 2,4 µm réduit à 9,6 µm, le format des autres rouleaux

Usage : python -m encre.transfert --config colab/etape3.json --graines 0 1 2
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


def ouvrir(nom, dossier):
    """Le scan reste sur le disque : les plus grands segments ne tiendraient pas en mémoire."""
    d = Path(dossier) / nom
    return np.load(d / "volume.npy", mmap_mode="r"), np.load(d / "encre.npy"), np.load(d / "masque.npy")


def clarte(volume, masque):
    """Clarté moyenne de 5 couches, calculée seulement là où c'est annoté."""
    m, s = volume.shape[0] // 2, np.zeros(masque.shape, np.uint8)
    for y in range(0, masque.shape[0], 256):
        for x in range(0, masque.shape[1], 256):
            c = np.s_[y:y + 256, x:x + 256]
            if masque[c].any():
                s[c] = np.rint(volume[(slice(m - 2, m + 3), *c)].astype(np.float32).mean(0))
    return s


def evaluer(modeles, noms, cfg, ou):
    """Mesure chaque modèle sur chaque segment. Un fichier par mesure : rien n'est refait."""
    dossier = Path(cfg["sortie"]) / "mesures"
    dossier.mkdir(parents=True, exist_ok=True)
    for nom in noms:
        reste = {k: f for k, f in modeles.items() if not (dossier / f"{nom}__{k}.json").exists()}
        if not reste:
            continue
        volume, encre, masque = ouvrir(nom, cfg["donnees"])
        for cle, fichier in reste.items():
            torch.manual_seed(0)
            if cle == "clarte":
                clair = clarte(volume, masque)
                # Sens le plus favorable, segment par segment : le témoin est avantagé.
                r = max((resumer(s, encre, masque) for s in (clair, 255 - clair)), key=lambda t: t["auc"])
            else:
                modele = Lecteur(cfg["base"]).to(ou)
                if fichier:
                    modele.load_state_dict(torch.load(fichier, map_location=ou, weights_only=True)["modele"])
                r = resumer(carte(modele, volume, ou, zone=masque, cote=cfg["cote"]), encre, masque)
            r = {"segment": nom, "modele": cle, "cm2": round(int(masque.sum()) * 9.596e-4 ** 2, 3), **r}
            (dossier / f"{nom}__{cle}.json").write_text(json.dumps(r))
            print(json.dumps(r), flush=True)


def serie(cfg, graines):
    ou = appareil()
    noms = (seg.VALIDATION_REDUIT, *seg.TESTS_REDUITS)
    natifs = {f"natif_g{g}": Path(cfg["natifs"]) / f"graine{g}.pt" for g in graines}
    evaluer({"clarte": None, "vierge": None, **natifs}, noms, cfg, ou)
    donnees = validation = None
    for g in graines:
        sortie = Path(cfg["sortie"]) / f"graine{g}"
        if not (sortie / "final.pt").exists():
            donnees = donnees or [charger(n, cfg["donnees"], ou) for n in seg.ENTRAINEMENT_REDUIT]
            validation = validation or charger(seg.VALIDATION_REDUIT, cfg["donnees"])
            print(f"== graine {g}", flush=True)
            entrainer({**cfg, "graine": g, "sortie": str(sortie)}, donnees, validation)
        evaluer({f"reduit_g{g}": sortie / "meilleur.pt", f"reduit-final_g{g}": sortie / "final.pt"}, noms, cfg, ou)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True)
    p.add_argument("--graines", type=int, nargs="+", required=True)
    a = p.parse_args()
    serie(json.loads(Path(a.config).read_text()), a.graines)
