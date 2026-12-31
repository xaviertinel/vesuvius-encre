"""Entraîne le modèle. Les scans restent dans la mémoire du GPU, sans chargeur de données.

Usage : python -m encre.entrainer --config colab/etape1.json
"""
import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

from . import segments as seg
from .mesure import resumer
from .modele import PROFONDEUR, Lecteur, calcul, natif, normaliser
from .predire import carte


def appareil():
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("mps" if torch.backends.mps.is_available() else "cpu")


def charger(nom, dossier, ou=None):
    d = Path(dossier) / nom
    v, e, m = (np.load(d / f"{k}.npy") for k in ("volume", "encre", "masque"))
    if ou is None:
        return v, e, m
    return tuple(torch.from_numpy(t).to(ou) for t in (v, e, m))


class Tireur:
    """Tire des carrés centrés sur un pixel annoté, la moitié du temps sur de l'encre."""

    def __init__(self, donnees, cote, graine, groupes=None, ou=None):
        self.donnees, self.cote, self.ou = donnees, cote, ou
        self.alea = np.random.default_rng(graine)
        self.points = []
        for _, e, m in donnees:
            e, m = e.cpu().numpy(), m.cpu().numpy()
            self.points.append((np.flatnonzero(m & e), np.flatnonzero(m & ~e)))
        surface = np.array([sum(map(len, p)) for p in self.points], float)
        if groupes:  # même chance pour chaque groupe (ici un rouleau), quelle que soit sa surface
            groupes = np.array(groupes)
            for g in set(groupes.tolist()):
                surface[groupes == g] /= surface[groupes == g].sum()
        self.chance = surface / surface.sum()

    def lot(self, n):
        c, xs, es, ms = self.cote, [], [], []
        for _ in range(n):
            k = self.alea.choice(len(self.donnees), p=self.chance)
            v, e, m = self.donnees[k]
            points = self.points[k][int(self.alea.random() < 0.5)]
            if not len(points):  # segment annoté sans encre, ou sans fond
                points = max(self.points[k], key=len)
            y, x = divmod(int(points[self.alea.integers(len(points))]), e.shape[1])
            y, x = (int(np.clip(a - self.alea.integers(c), 0, t - c)) for a, t in ((y, e.shape[0]), (x, e.shape[1])))
            z = v.shape[0] // 2 - PROFONDEUR // 2 + int(self.alea.integers(-2, 3))
            coupe = np.s_[y:y + c, x:x + c]
            tour, miroir = int(self.alea.integers(4)), self.alea.random() < 0.5
            for liste, t in ((xs, v[(slice(z, z + PROFONDEUR), *coupe)]), (es, e[coupe]), (ms, m[coupe])):
                t = torch.rot90(t, tour, (-2, -1))
                liste.append(t.flip(-1) if miroir else t)
        ou = self.ou or xs[0].device
        x = normaliser(torch.stack(xs).to(ou))
        force = torch.from_numpy(self.alea.uniform((0.8, -0.2, 0), (1.2, 0.2, 0.15), (n, 3))).float().to(x.device)
        gain, decalage, bruit = (force[:, i].view(-1, 1, 1, 1) for i in range(3))
        x = x * gain + decalage + torch.randn_like(x) * bruit
        return x, torch.stack(es).to(ou).float(), torch.stack(ms).to(ou).float()


def perte(score, encre, masque):
    cible = encre * 0.8 + 0.1  # les annotations humaines ne sont pas parfaites
    bce = (F.binary_cross_entropy_with_logits(score, cible, reduction="none") * masque).sum() / masque.sum()
    p = torch.sigmoid(score) * masque
    dice = 1 - (2 * (p * encre).sum() + 1) / (p.sum() + (encre * masque).sum() + 1)
    return bce + 0.5 * dice


def entrainer(cfg, donnees=None, validation=None):
    torch.manual_seed(cfg["graine"])
    ou = appareil()
    sortie = Path(cfg["sortie"])
    sortie.mkdir(parents=True, exist_ok=True)
    (sortie / "config.json").write_text(json.dumps(cfg, indent=2))
    tireur = Tireur(donnees or [charger(n, cfg["donnees"], ou) for n in seg.ENTRAINEMENT], cfg["cote"], cfg["graine"],
                    cfg.get("groupes"), ou)
    validation = validation or charger(seg.VALIDATION, cfg["donnees"])
    modele = Lecteur(cfg["base"]).to(ou)
    moyen = torch.optim.swa_utils.AveragedModel(modele, multi_avg_fn=torch.optim.swa_utils.get_ema_multi_avg_fn(cfg["ema"]))
    opt = torch.optim.AdamW(modele.parameters(), cfg["pas"], weight_decay=0.01)
    echelle = torch.amp.GradScaler(enabled=ou.type == "cuda" and not natif(ou))
    total, chauffe = cfg["iterations"], max(1, cfg["iterations"] // 20)
    rythme = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda i: min((i + 1) / chauffe, 0.5 * (1 + math.cos(math.pi * min(i / total, 1)))))
    depart, meilleur, journal = 0, -1.0, []
    reprise = sortie / "dernier.pt"
    if reprise.exists():
        e = torch.load(reprise, map_location=ou, weights_only=True)
        modele.load_state_dict(e["modele"]); moyen.load_state_dict(e["moyen"])
        opt.load_state_dict(e["opt"]); rythme.load_state_dict(e["rythme"])
        echelle.load_state_dict(e["echelle"])
        depart, meilleur, journal = e["i"], e["meilleur"], e["journal"]
        tireur.alea = np.random.default_rng([cfg["graine"], depart])
        print(f"reprise à l'itération {depart}")
    print(f"{ou} | {sum(p.numel() for p in modele.parameters()) / 1e6:.1f} M paramètres", flush=True)
    debut, cumul = time.time(), torch.zeros((), device=ou)
    for i in range(depart, total):
        modele.train()
        x, e, m = tireur.lot(cfg["lot"])
        with calcul(ou):
            score = modele(x)
        l = perte(score.float(), e, m)
        opt.zero_grad(set_to_none=True)
        echelle.scale(l).backward()
        echelle.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(modele.parameters(), 1.0)
        echelle.step(opt); echelle.update(); rythme.step(); moyen.update_parameters(modele)
        cumul += l.detach()
        fait = i + 1
        if fait % cfg["mesure_tous_les"] == 0 or fait == total:
            moy = float(cumul) / (fait - depart if not journal or journal[-1]["i"] < depart else fait - journal[-1]["i"])
            if not math.isfinite(moy):
                raise RuntimeError("la perte n'est plus un nombre, arrêt")
            cumul.zero_()
            v, enc, mas = validation
            r = resumer(carte(moyen.module, v, ou, zone=mas, cote=cfg["cote"]), enc, mas, tirages=20)
            journal.append({"i": fait, "perte": round(moy, 4), "auc_validation": r["auc"],
                            "minutes": round((time.time() - debut) / 60, 2)})
            print(journal[-1], flush=True)
            if r["auc"] > meilleur:
                meilleur = r["auc"]
                torch.save({"modele": moyen.module.state_dict(), "config": cfg, "i": fait}, sortie / "meilleur.pt")
            temporaire = sortie / "dernier.tmp"
            torch.save({"modele": modele.state_dict(), "moyen": moyen.state_dict(), "opt": opt.state_dict(),
                        "rythme": rythme.state_dict(), "echelle": echelle.state_dict(), "i": fait, "meilleur": meilleur, "journal": journal}, temporaire)
            temporaire.replace(reprise)
            (sortie / "journal.json").write_text(json.dumps(journal, indent=1))
    torch.save({"modele": moyen.module.state_dict(), "config": cfg, "i": total}, sortie / "final.pt")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True)
    entrainer(json.loads(Path(p.parse_args().config).read_text()))
