"""Vérifications rapides, sans GPU ni réseau : python -m unittest discover -t . -s tests"""
import unittest

import numpy as np
import torch

from encre import segments as seg
from encre.ajout import PIXEL_CM, composer
from encre.budget import reduire
from encre.donnees import reduire_z, zone_dense
from encre.entrainer import Tireur, perte
from encre.mesure import auc, comptes, precision_moyenne, resumer
from encre.modele import PROFONDEUR, Lecteur
from encre.predire import carte
from encre.transfert import clarte
from encre.voisins import VOXEL_UM, points, proches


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


    def test_segment_sans_encre_ou_sans_annotation(self):
        v = torch.zeros(28, 200, 200, dtype=torch.uint8)
        vide = torch.zeros(200, 200, dtype=torch.bool)
        m = vide.clone(); m[50:100, 50:100] = True
        _, enc, mas = Tireur([(v, vide, m), (v, vide, vide)], 64, 0).lot(16)
        self.assertEqual(enc.sum().item(), 0)
        self.assertTrue((mas.sum((1, 2)) > 0).all())

    def test_parts_emboitees_et_proches_du_but(self):
        alea = np.random.default_rng(1)
        masques = [alea.random((2048, 1536)) < 0.6 for _ in range(3)]
        encres = [alea.random((2048, 1536)) < 0.4 for _ in range(3)]
        total, avant = sum(m.sum() for m in masques), None
        for part in (0.05, 0.1, 0.25, 0.5, 1):
            g = reduire(encres, masques, part, 7)
            self.assertAlmostEqual(sum(x.sum() for x in g) / total, part, delta=0.02)
            self.assertTrue(all((x <= m).all() for x, m in zip(g, masques)))
            if avant:
                self.assertTrue(all((a <= b).all() for a, b in zip(avant, g)))
            avant = g
        autre = reduire(encres, masques, 0.1, 8)
        self.assertTrue(any((a != b).any() for a, b in zip(autre, reduire(encres, masques, 0.1, 7))))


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


class ScansReduits(unittest.TestCase):
    def test_reduire_z_prend_les_couches_13_a_97(self):
        alea = np.random.default_rng(0)
        b = alea.integers(0, 256, (109, 8, 9), dtype=np.uint8)
        r = reduire_z(b)
        self.assertEqual((r.shape, r.dtype), ((21, 8, 9), np.uint8))
        for k in (0, 10, 20):
            self.assertTrue((r[k] == np.rint(b[13 + 4 * k:17 + 4 * k].mean(0))).all())

    def test_la_fenetre_est_centree_sur_la_couche_annotee(self):
        class Milieu(torch.nn.Module):  # normalisé, seul le carré marqué ressort
            def forward(self, x):
                return x[:, PROFONDEUR // 2] * 4
        for couches in (21, 28):
            v = np.full((couches, 256, 256), 50, np.uint8); v[couches // 2, 64:128, 64:128] = 250
            c = carte(Milieu(), v, torch.device("cpu"))
            self.assertGreater(c[80:110, 80:110].min(), 200)
            self.assertLess(c[180:, 180:].max(), 140)

    def test_clarte_seulement_dans_les_blocs_annotes(self):
        v = np.full((21, 512, 512), 90, np.uint8); v[8:13, :256, :256] = 120
        m = np.zeros((512, 512), bool); m[10:20, 10:20] = True
        s = clarte(v, m)
        self.assertEqual((s[15, 15], s[400, 400]), (120, 0))


class Ajout(unittest.TestCase):
    def setUp(self):
        alea = np.random.default_rng(0)
        self.seg = lambda h: (torch.zeros((21, h, 512), dtype=torch.uint8), alea.random((h, 512)) < 0.3, np.ones((h, 512), bool))

    def test_surfaces_et_groupes(self):
        base, ajout = [self.seg(256)], [self.seg(2048), self.seg(1024)]
        total = 3072 * 512 * PIXEL_CM ** 2
        d, groupes, cm2 = composer("mixte-x", total / 4, base, ajout, 0)
        self.assertEqual((len(d), groupes), (3, [0, 1, 1]))
        self.assertAlmostEqual(cm2, total / 4, delta=0.07)
        d, groupes, cm2 = composer("seul-x", None, base, ajout, 0)
        self.assertEqual((len(d), groupes), (2, None))
        self.assertAlmostEqual(cm2, total, places=2)

    def test_un_carre_sur_deux_par_rouleau(self):
        d, groupes, _ = composer("mixte-x", None, [self.seg(256)], [self.seg(2048), self.seg(1024)], 0)
        t = Tireur(d, 128, 0, groupes, torch.device("cpu"))
        self.assertTrue(np.allclose(t.chance, [0.5, 1 / 3, 1 / 6]))
        self.assertEqual(t.lot(4)[0].shape, (4, PROFONDEUR, 128, 128))
        self.assertTrue(np.allclose(Tireur(d, 128, 0).chance, [1 / 13, 8 / 13, 4 / 13]))


class Voisins(unittest.TestCase):
    def test_deux_feuilles_paralleles(self):
        y, x = np.mgrid[0:40, 0:40] * 20.0 + 100
        feuille = lambda um: np.stack([x, y, np.full_like(x, 500 + um / VOXEL_UM)], -1).astype(np.float32)
        m = np.ones((640, 640), bool)
        a, b, c = points(feuille(0), m, 1), points(feuille(30), m, 5), points(feuille(900), m, 5)
        self.assertEqual((proches(a, b, 60), proches(a, c, 60), proches(a, c, 250)), (1.0, 0.0, 0.0))


class Decoupage(unittest.TestCase):
    def test_ajout_separe_des_tests(self):
        ordre = ["w00", "w01", "w02", "w03", "w05", "w06", "w07", "w09"]
        rang = lambda n: ordre.index(n.split("-")[1])
        for a in seg.AJOUT:
            for t in seg.TESTS_AJOUT:
                self.assertGreater(abs(rang(a) - rang(t)), 1)

    def test_scans_reduits_separes(self):
        self.assertFalse({seg.VALIDATION_REDUIT, *seg.ENTRAINEMENT_REDUIT} & set(seg.TESTS_REDUITS))
        publics = lambda noms: {seg.REDUITS[n].split("/")[2] for n in noms}
        self.assertEqual(publics(seg.ENTRAINEMENT_REDUIT), {seg.DOSSIERS[n] for n in seg.ENTRAINEMENT})
        self.assertEqual(publics([seg.VALIDATION_REDUIT]), {seg.DOSSIERS[seg.VALIDATION]})
        self.assertEqual(len(publics(seg.REDUITS)), len(seg.REDUITS))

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
