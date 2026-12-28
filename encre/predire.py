"""Applique un modèle à un segment entier, mesure le résultat et fabrique l'image avant / après.

Usage : python -m encre.predire --modele sorties/etape1/meilleur.pt --segment w035
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from . import segments as seg
from .mesure import resumer
from .modele import PROFONDEUR, Lecteur, calcul, normaliser


@torch.no_grad()
def carte(modele, volume, ou, zone=None, cote=128, lot=64):
    """Carte d'encre de 0 à 255. `zone` limite le calcul aux carrés qui la touchent."""
    modele.eval()
    couches, h, l = volume.shape
    milieu = couches // 2
    pas, z = cote // 2, milieu - PROFONDEUR // 2
    debuts = lambda t: sorted({*range(0, t - cote, pas), t - cote})
    coins = [(y, x) for y in debuts(h) for x in debuts(l)
             if (zone[y:y + cote, x:x + cote].any() if zone is not None else volume[milieu, y:y + cote, x:x + cote].any())]
    f = np.hanning(cote + 2)[1:-1]
    fenetre = np.outer(f, f).astype(np.float32)
    somme, poids = np.zeros((h, l), np.float32), np.zeros((h, l), np.float32)
    for i in range(0, len(coins), lot):
        groupe = coins[i:i + lot]
        x = torch.from_numpy(np.stack([volume[z:z + PROFONDEUR, y:y + cote, x:x + cote] for y, x in groupe])).to(ou)
        with calcul(ou):
            p = modele(normaliser(x))
        for (y, x), q in zip(groupe, torch.sigmoid(p.float()).cpu().numpy()):
            somme[y:y + cote, x:x + cote] += q * fenetre
            poids[y:y + cote, x:x + cote] += fenetre
    return (somme / np.maximum(poids, 1e-6) * 255).round().astype(np.uint8)


def etirer(image, valide):
    bas, haut = np.percentile(image[valide], [1, 99.5]) if valide.any() else (0, 255)
    return (np.clip((image.astype(np.float32) - bas) / max(haut - bas, 1), 0, 1) * 255).astype(np.uint8)


def planche(volume, score, encre, masque, chemin, cote=1024):
    """Scan brut, prédiction et annotation humaine, sur le carré le plus annoté.

    La prédiction n'est montrée que dans les zones annotées : c'est là qu'elle est
    vérifiable, et rien d'inédit ne peut être publié par mégarde.
    """
    from .donnees import zone_dense
    cote = min(cote, *(t // 128 * 128 for t in masque.shape))
    y, x = zone_dense(masque, cote)
    c = np.s_[y:y + cote, x:x + cote]
    brut = volume[seg.COUCHE_ANNOTEE][c]
    humain = np.where(masque[c], np.where(encre[c], 255, 60), 0).astype(np.uint8)
    vues = [etirer(brut, brut > 0), np.where(masque[c], etirer(score[c], brut > 0), 0).astype(np.uint8), humain]
    mm = round(1 / 0.009362)
    for v in vues:  # barre d'échelle de 5 mm
        v[-24:-16, 16:16 + 5 * mm] = 255
    blanc = np.full((cote, 12), 255, np.uint8)
    Image.fromarray(np.hstack([vues[0], blanc, vues[1], blanc, vues[2]])).save(chemin)
    return [y, x, cote]


if __name__ == "__main__":
    from .entrainer import appareil, charger
    p = argparse.ArgumentParser()
    p.add_argument("--modele", required=True)
    p.add_argument("--segment", default=seg.TEST, choices=list(seg.DOSSIERS))
    p.add_argument("--donnees", default="donnees")
    a = p.parse_args()
    ou = appareil()
    e = torch.load(a.modele, map_location=ou, weights_only=True)
    modele = Lecteur(e["config"]["base"]).to(ou)
    volume, encre, masque = charger(a.segment, a.donnees)
    torch.manual_seed(0)
    vierge = carte(Lecteur(e["config"]["base"]).to(ou), volume, ou, zone=masque)
    modele.load_state_dict(e["modele"])
    score = carte(modele, volume, ou)
    dossier = Path(a.modele).parent
    Image.fromarray(score).save(dossier / f"{a.segment}_encre.png")
    # Témoins : la clarté du scan seule, dans le sens le plus favorable, et un modèle non entraîné.
    clair = volume[seg.COUCHE_ANNOTEE - 2:seg.COUCHE_ANNOTEE + 3].mean(0)
    temoins = [resumer(s, encre, masque) for s in (clair, 255 - clair)]
    r = {"segment": a.segment, "iteration": e["i"], "modele": resumer(score, encre, masque),
         "temoin_clarte_du_scan": max(temoins, key=lambda t: t["auc"]),
         "temoin_non_entraine": resumer(vierge, encre, masque),
         "planche_y_x_cote": planche(volume, score, encre, masque, dossier / f"{a.segment}_avant_apres.png")}
    (dossier / f"{a.segment}_mesures.json").write_text(json.dumps(r, indent=2, ensure_ascii=False))
    print(json.dumps(r, indent=2, ensure_ascii=False))
