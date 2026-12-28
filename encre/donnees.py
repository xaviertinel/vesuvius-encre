"""Télécharge les morceaux utiles des scans et des annotations, puis les range en .npy.

Usage : python -m encre.donnees [--segments w035 ...] [--extrait 768]
"""
import argparse
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numcodecs
import numpy as np
import requests

from . import segments as seg

_local = threading.local()


def lire(url, essais=6):
    """Contenu de l'URL, ou None si le morceau n'existe pas (donc vide)."""
    if not hasattr(_local, "session"):
        _local.session = requests.Session()
    for essai in range(essais):
        try:
            r = _local.session.get(url, timeout=60)
            if r.status_code == 404:
                return None
            if r.status_code == 429:  # Hugging Face limite les requêtes par tranche de 5 min
                time.sleep(min(int(r.headers.get("retry-after", 30)), 300) + 1)
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if essai == essais - 1:
                raise
            time.sleep(min(2 ** essai, 20))


def reduire_z(bloc, couches=21, par=4):
    """Garde les 84 couches du centre et les moyenne par 4, comme la recette officielle."""
    debut = -(-(bloc.shape[0] - couches * par) // 2)
    b = bloc[debut:debut + couches * par].astype(np.float32)
    return np.rint(b.reshape(couches, par, *b.shape[1:]).mean(1)).astype(np.uint8)


def lire_volume(url, garder=None, fils=48, reduit=None):
    """Lit un zarr v2 découpé en Y et X. `garder(y, x)` choisit les morceaux.

    `reduit` : fichier .npy où écrire le scan réduit à 21 couches. Il est creux : seuls
    les morceaux gardés prennent de la place, car certains segments sont immenses."""
    brut = lire(f"{url}/.zarray")
    if brut is None:
        raise FileNotFoundError(url)
    meta = json.loads(brut)
    forme, morceau = meta["shape"], meta["chunks"]
    if morceau[0] != forme[0] or meta["dtype"] != "|u1" or meta["order"] != "C" or meta["filters"]:
        raise ValueError(f"format inattendu : {meta}")
    codec = numcodecs.get_codec(meta["compressor"]) if meta["compressor"] else None
    sep = meta.get("dimension_separator", ".")
    if reduit:
        sortie = np.lib.format.open_memmap(reduit, "w+", np.uint8, (21, *forme[1:]))
    else:
        sortie = np.full(forme, meta["fill_value"] or 0, np.uint8)

    def un(yx):
        y, x = yx
        octets = lire(f"{url}/0{sep}{y}{sep}{x}")
        if octets is None:
            return 0
        bloc = np.frombuffer(codec.decode(octets) if codec else octets, np.uint8).reshape(morceau)
        bloc = reduire_z(bloc) if reduit else bloc
        y0, x0 = y * morceau[1], x * morceau[2]
        h, l = min(morceau[1], forme[1] - y0), min(morceau[2], forme[2] - x0)
        sortie[:, y0:y0 + h, x0:x0 + l] = bloc[:, :h, :l]
        return 1

    grille = [(y, x) for y in range(-(-forme[1] // morceau[1]))
              for x in range(-(-forme[2] // morceau[2])) if garder is None or garder(y, x)]
    with ThreadPoolExecutor(fils) as pool:
        trouves = sum(pool.map(un, grille))
    if trouves == 0:
        raise RuntimeError(f"aucun morceau trouvé : {url}")
    if trouves < len(grille):
        print(f"{len(grille) - trouves} morceaux absents sur {len(grille)} : {url}", flush=True)
    return sortie


def etiquettes(nom, genre, dossier):
    """Annotation 2D (vrai / faux), gardée en local sous forme compacte.

    Elle est éclatée en milliers de petits fichiers, presque tous vides et identiques.
    La liste donne leur empreinte : chaque contenu distinct n'est téléchargé qu'une fois.
    """
    cache = Path(dossier) / f"{nom}_{genre}.npz"
    if cache.exists():
        d = np.load(cache)
        return np.unpackbits(d["bits"], count=int(np.prod(d["forme"]))).reshape(d["forme"]).astype(bool)
    url = seg.url_etiquettes(nom, genre)
    meta = json.loads(lire(f"{url}/.zarray"))
    couches, h, l = meta["shape"]
    _, ch, cl = meta["chunks"]
    codec = numcodecs.get_codec(meta["compressor"])
    fichiers, page = [], seg.url_liste(nom, genre)
    while page:
        r = requests.get(page, timeout=60)
        r.raise_for_status()
        fichiers += [f for f in r.json() if f["type"] == "file"]
        page = r.links.get("next", {}).get("url")
    par_empreinte = {}
    for f in fichiers:
        cle = f["path"].rsplit("/", 1)[1]
        if not cle.startswith("."):
            par_empreinte.setdefault(f["xetHash"], []).append(cle)
    if sum(map(len, par_empreinte.values())) != -(-h // ch) * -(-l // cl):
        raise RuntimeError(f"{nom} {genre} : morceaux manquants dans la liste")

    def un(cles):
        bloc = np.frombuffer(codec.decode(lire(f"{url}/{cles[0]}")), np.uint8).reshape(meta["chunks"])
        return cles, bloc[couches // 2] > 0

    sortie = np.zeros((h, l), bool)
    with ThreadPoolExecutor(8) as pool:
        for cles, bloc in pool.map(un, par_empreinte.values()):
            for cle in cles:
                _, y, x = map(int, cle.split("."))
                zone = sortie[y * ch:(y + 1) * ch, x * cl:(x + 1) * cl]
                zone[:] = bloc[:zone.shape[0], :zone.shape[1]]
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(cache, bits=np.packbits(sortie), forme=np.array([h, l]))
    return sortie


def zone_dense(masque, cote):
    """Coin haut gauche, aligné sur 128, du carré le plus annoté."""
    pas = 128
    h, l = (masque.shape[0] // pas) * pas, (masque.shape[1] // pas) * pas
    blocs = masque[:h, :l].reshape(h // pas, pas, l // pas, pas).sum((1, 3), dtype=np.int64)
    n = cote // pas
    cumul = np.pad(blocs.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    somme = cumul[n:, n:] - cumul[:-n, n:] - cumul[n:, :-n] + cumul[:-n, :-n]
    y, x = np.unravel_index(somme.argmax(), somme.shape)
    return int(y) * pas, int(x) * pas


def preparer(nom, dossier, annotations, extrait=0, marge=1):
    cible = Path(dossier) / nom
    if (cible / "fini.json").exists():
        print(f"{nom} : déjà prêt")
        return
    cible.mkdir(parents=True, exist_ok=True)
    debut = time.time()
    encre, masque = (etiquettes(nom, g, annotations) for g in ("inklabels", "supervision_mask"))
    origine = (0, 0)
    if extrait:
        y, x = origine = zone_dense(masque, extrait)
        garder = lambda a, b: y <= a * 128 < y + extrait and x <= b * 128 < x + extrait
    elif nom in seg.ENTRAINEMENT or nom in seg.REDUITS:
        # Hors des zones annotées, ces segments ne servent à rien.
        ny, nx = -(-masque.shape[0] // 128), -(-masque.shape[1] // 128)
        utile = np.zeros((ny, nx), bool)
        for a, b in set(zip(*(i // 128 for i in np.nonzero(masque)))):
            utile[max(0, a - marge):a + marge + 1, max(0, b - marge):b + marge + 1] = True
        garder = lambda a, b: utile[a, b]
    else:
        garder = None
    reduit = nom in seg.REDUITS
    volume = lire_volume(seg.url_volume(nom), garder, reduit=cible / "volume.npy" if reduit else None)
    if volume.shape[1:] != masque.shape or encre.shape != masque.shape:
        raise ValueError(f"{nom} : scan et annotations n'ont pas la même taille")
    if extrait:
        coupe = np.s_[y:y + extrait, x:x + extrait]
        volume, encre, masque = volume[(slice(None), *coupe)], encre[coupe], masque[coupe]
    if reduit:
        volume.flush()
    else:
        np.save(cible / "volume.npy", volume)
    np.save(cible / "encre.npy", encre)
    np.save(cible / "masque.npy", masque)
    infos = {"forme": list(volume.shape), "origine": list(origine), "extrait": extrait,
             "cm2_annotes": round(float(masque.sum()) * (9.596e-4 if reduit else 9.362e-4) ** 2, 2),
             "part_encre": round(float(encre[masque].mean()), 4)}
    (cible / "fini.json").write_text(json.dumps(infos))
    print(f"{nom} : {infos} en {time.time() - debut:.0f} s", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--segments", nargs="+", default=list(seg.DOSSIERS), choices=[*seg.DOSSIERS, *seg.REDUITS])
    p.add_argument("--dossier", default="donnees")
    p.add_argument("--annotations", default="donnees/annotations")
    p.add_argument("--extrait", type=int, default=0, help="côté d'un petit carré, pour un essai rapide")
    a = p.parse_args()
    for nom in a.segments:
        preparer(nom, a.dossier, a.annotations, a.extrait)
