"""Mesures sur les zones annotées, avec intervalle par rééchantillonnage de blocs."""
import numpy as np


def comptes(score, encre, masque, bloc=256, niveaux=256):
    """Histogrammes des scores (encre, fond) pour chaque bloc annoté."""
    score = np.clip(score, 0, 255).astype(np.uint8)
    pos, neg = [], []
    for y in range(0, score.shape[0], bloc):
        for x in range(0, score.shape[1], bloc):
            c = np.s_[y:y + bloc, x:x + bloc]
            m = masque[c]
            if m.any():
                s, e = score[c][m], encre[c][m]
                pos.append(np.bincount(s[e], minlength=niveaux))
                neg.append(np.bincount(s[~e], minlength=niveaux))
    return np.array(pos, float), np.array(neg, float)


def auc(pos, neg):
    """Probabilité qu'un pixel d'encre ait un score plus haut qu'un pixel de fond."""
    if not pos.sum() or not neg.sum():
        return float("nan")
    return float((pos * (neg.cumsum() - neg / 2)).sum() / (pos.sum() * neg.sum()))


def precision_moyenne(pos, neg):
    p, n = pos[::-1], neg[::-1]
    vp, fp = p.cumsum(), n.cumsum()
    return float((p * vp / np.maximum(vp + fp, 1)).sum() / max(p.sum(), 1))


def resumer(score, encre, masque, tirages=500, graine=0):
    pos, neg = comptes(score, encre, masque)
    alea = np.random.default_rng(graine)
    tires = []
    for _ in range(tirages):
        i = alea.integers(0, len(pos), len(pos))
        tires.append(auc(pos[i].sum(0), neg[i].sum(0)))
    bas, haut = np.nanpercentile(tires, [2.5, 97.5])
    return {"auc": round(auc(pos.sum(0), neg.sum(0)), 4), "auc_95": [round(float(bas), 4), round(float(haut), 4)],
            "precision_moyenne": round(precision_moyenne(pos.sum(0), neg.sum(0)), 4),
            "hasard_precision": round(float(encre[masque].mean()), 4), "blocs": len(pos)}
