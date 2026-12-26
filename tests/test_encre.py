"""Vérifications rapides, sans GPU ni réseau : python -m unittest discover -t . -s tests"""
import unittest

import numpy as np
import torch

from encre import segments as seg
from encre.donnees import zone_dense
from encre.entrainer import Tireur, perte
from encre.mesure import auc, comptes, precision_moyenne, resumer
from encre.modele import PROFONDEUR, Lecteur
from encre.predire import carte


class Mesure(unittest.TestCase):
    def test_auc_exacte(self):
        alea = np.random.default_rng(0)
        s = alea.integers(0, 256, (300, 300))
        e = alea.random((300, 300)) < s / 400
        m = alea.random((300, 300)) < 0.02
        a, b = s[m & e], s[m & ~e]
        attendu = ((a[:, None] > b).mean() + (a[:, None] == b).mean() / 2)
        pos, neg = comptes(s, e, m)
        self.assertAlmostEqual(auc(pos.sum(0), neg.sum(0)), attendu, places=9)

    def test_parfait_et_hors_masque(self):
        e = np.zeros((256, 256), bool); e[:, :100] = True
        m = np.zeros_like(e); m[:128] = True
        s = np.where(e, 200, 10); s[128:] = 255 - s[128:]  # faux hors du masque : ignoré
        r = resumer(s, e, m, tirages=5)
        self.assertEqual((r["auc"], r["precision_moyenne"]), (1.0, 1.0))


class Tirage(unittest.TestCase):
    def test_scan_encre_et_masque_restent_alignes(self):
        m = torch.zeros(400, 500, dtype=torch.bool); m[90:300, 120:400] = True
        e = torch.zeros_like(m); e[150:200, 200:330] = True
        v = (e * 200 + m * 20).to(torch.uint8).expand(28, -1, -1).clone()
        x, enc, mas = Tireur([(v, e, m)], 64, 0).lot(24)
        self.assertEqual(tuple(x.shape), (24, PROFONDEUR, 64, 64))
        self.assertTrue((mas.sum((1, 2)) > 0).all())
        for i in range(24):
            if 0.1 < enc[i].mean() < 0.9:
                milieu = x[i].mean(0)
                self.assertGreater(milieu[enc[i] > 0].min(), milieu[enc[i] == 0].max())


class Modele(unittest.TestCase):
    def test_les_carres_du_lot_sont_independants(self):
        torch.manual_seed(0)
        modele, x = Lecteur(8).eval(), torch.randn(3, PROFONDEUR, 64, 64)
        self.assertTrue(torch.allclose(modele(x)[1:2], modele(x[1:2]), atol=1e-5))

    def test_perte_ignore_le_hors_masque(self):
        s, e, m = torch.randn(2, 8, 8), torch.ones(2, 8, 8), torch.zeros(2, 8, 8)
        m[:, :4] = 1
        t = s.clone(); t[:, 4:] = 50
        self.assertAlmostEqual(perte(s, e, m).item(), perte(t, e, m).item(), places=5)

    def test_carte_couvre_tout_et_garde_la_place(self):
        class Copie(torch.nn.Module):
            def forward(self, x):
                return x.mean(1) * 4
        v = np.full((28, 300, 410), 50, np.uint8); v[:, 100:140, 350:] = 200
        c = carte(Copie(), v, torch.device("cpu"))
        self.assertEqual(c.shape, (300, 410))
        self.assertGreater(c[105:135, 355:].min(), 200)
        self.assertTrue((c[200:, :200] > 0).all())


class Decoupage(unittest.TestCase):
    def test_segments_separes(self):
        self.assertFalse({seg.TEST, seg.VALIDATION} & set(seg.ENTRAINEMENT))
        tours = lambda n: int(n[1:])
        for n in (seg.TEST, seg.VALIDATION):
            self.assertGreater(min(abs(tours(n) - tours(t)) for t in seg.ENTRAINEMENT), 1)

    def test_zone_dense(self):
        m = np.zeros((1024, 1024), bool); m[512:768, 256:512] = True
        self.assertEqual(zone_dense(m, 256), (512, 256))


if __name__ == "__main__":
    unittest.main()
