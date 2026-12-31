"""Contrôle de l'étape 4 : les couches des scans sont-elles rangées dans le même sens partout ?

Les modèles entraînés sur PHerc. 0139 lisent chaque segment à l'endroit, puis avec la profondeur retournée.

Usage : python -m encre.sens --config colab/etape4_sens.json --graines 0 1 2
"""
import argparse
import json
from pathlib import Path

import torch

from . import segments as seg
from .entrainer import appareil
from .mesure import resumer
from .modele import Lecteur
from .predire import carte
from .transfert import ouvrir


def serie(cfg, graines):
    ou, dossier = appareil(), Path(cfg["sortie"]) / "mesures"
    dossier.mkdir(parents=True, exist_ok=True)
    for nom in (*seg.TESTS_AJOUT, *seg.AUTRES_AJOUT):
        volume, encre, masque = ouvrir(nom, cfg["donnees"])
        for g in graines:
            modele = Lecteur(cfg["base"]).to(ou)
            modele.load_state_dict(torch.load(Path(cfg["modeles"]) / f"graine{g}.pt", map_location=ou, weights_only=True)["modele"])
            for sens, v in (("endroit", volume), ("retourne", volume[::-1])):
                r = {"segment": nom, "modele": f"{sens}_g{g}",
                     **resumer(carte(modele, v, ou, zone=masque, cote=cfg["cote"]), encre, masque)}
                (dossier / f"{nom}__{sens}_g{g}.json").write_text(json.dumps(r))
                print(json.dumps(r), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True)
    p.add_argument("--graines", type=int, nargs="+", required=True)
    a = p.parse_args()
    serie(json.loads(Path(a.config).read_text()), a.graines)
