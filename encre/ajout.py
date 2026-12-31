"""Étape 4 : combien d'annotations d'un nouveau rouleau faut-il ajouter ?

- `mixte-X` : PHerc. 0139 (tout) + X cm² de Paris 4, un carré sur deux venant de chaque rouleau
- `seul-X` : X cm² de Paris 4 et rien d'autre
Pour une graine donnée, les petites surfaces sont incluses dans les grandes.
Aucun choix de version : seule la dernière itération est mesurée.

Usage : python -m encre.ajout --config colab/etape4.json --graines 0 1 2
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

from . import segments as seg
from .budget import reduire
from .entrainer import appareil, entrainer
from .transfert import evaluer, ouvrir

PIXEL_CM = 9.596e-4


def ouvrir_tenseurs(nom, dossier):
    """Scan laissé sur le disque (il ne tiendrait pas dans le GPU), annotations en mémoire."""
    d = Path(dossier) / nom
    return (torch.from_numpy(np.load(d / "volume.npy", mmap_mode="c")), np.load(d / "encre.npy"), np.load(d / "masque.npy"))


def verifier_trous(noms, dossier):
    """Part des pixels annotés sans scan. Un morceau absent vaut 0 sur toute la profondeur."""
    for nom in noms:
        v, _, m = ouvrir(nom, dossier)
        vides = total = 0
        for y in range(0, m.shape[0], 128):
            for x in np.flatnonzero(m[y:y + 128].any(0)[: m.shape[1] // 128 * 128].reshape(-1, 128).any(1)) * 128:
                c = np.s_[y:y + 128, x:x + 128]
                total += int(m[c].sum())
                vides += int((m[c] & (v[(slice(None), *c)].max(0) == 0)).sum())
        print(f"trous {nom} : {vides} pixels annotés sans scan sur {total}", flush=True)
        if vides > 0.01 * total:
            raise RuntimeError(f"{nom} : trop de scan manquant sous les annotations")


def composer(cle, cm2, base, ajout, graine):
    """Segments d'entraînement d'un bras, groupes de tirage et surface réelle de Paris 4."""
    encres, masques = [e for _, e, _ in ajout], [m for _, _, m in ajout]
    total = sum(int(m.sum()) for m in masques) * PIXEL_CM ** 2
    gardes = reduire(encres, masques, 1 if cm2 is None else cm2 / total, graine)
    nouveau = [(v, e, m) for (v, e, _), m in zip(ajout, gardes)]
    mixte = cle.startswith("mixte")
    liste = [*base, *nouveau] if mixte else nouveau
    groupes = [0] * len(base) + [1] * len(nouveau) if mixte else None
    return ([(v, torch.from_numpy(e), torch.from_numpy(m)) for v, e, m in liste], groupes,
            round(sum(int(m.sum()) for m in gardes) * PIXEL_CM ** 2, 3))


def serie(cfg, graines):
    ou = appareil()
    verifier_trous((*seg.ENTRAINEMENT_REDUIT, *seg.AJOUT, *seg.TESTS_AJOUT), cfg["donnees"])
    base = [ouvrir_tenseurs(n, cfg["donnees"]) for n in seg.ENTRAINEMENT_REDUIT]
    ajout = [ouvrir_tenseurs(n, cfg["donnees"]) for n in seg.AJOUT]
    suivi = ouvrir(seg.VALIDATION_REDUIT, cfg["donnees"])  # pour surveiller, jamais pour choisir
    for g in graines:
        for cle, cm2 in cfg["bras"].items():
            nom, noms = f"{cle}_g{g}", seg.TESTS_AJOUT
            if cle == "mixte-tout":  # question annexe : les autres rouleaux
                noms = (*noms, *seg.AUTRES_AJOUT)
            if all((Path(cfg["sortie"]) / "mesures" / f"{n}__{nom}.json").exists() for n in noms):
                continue
            sortie = Path(cfg["sortie"]) / nom
            donnees, groupes, surface = composer(cle, cm2, base, ajout, g)
            print(f"== {nom} : {surface} cm² de Paris 4", flush=True)
            sortie.mkdir(parents=True, exist_ok=True)
            (sortie / "surface.json").write_text(json.dumps({"bras": cle, "graine": g, "cm2_paris4": surface}))
            entrainer({**cfg, "graine": g, "groupes": groupes, "sortie": str(sortie)}, donnees, suivi)
            evaluer({nom: sortie / "final.pt"}, noms, cfg, ou)
            for f in ("dernier.pt", "meilleur.pt"):
                (sortie / f).unlink()
            if cle == "mixte-tout":
                (sortie / "final.pt").rename(sortie / "modele.pt")  # rapatrié, utile pour la suite
            else:
                (sortie / "final.pt").unlink()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True)
    p.add_argument("--graines", type=int, nargs="+", required=True)
    a = p.parse_args()
    serie(json.loads(Path(a.config).read_text()), a.graines)
