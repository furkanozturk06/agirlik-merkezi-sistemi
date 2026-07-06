"""Birim testleri: kapali-cevrim dengeleme simulasyonu (BalancerSim).

Bu testler DONANIM GEREKTIRMEZ ve Qt penceresi ACMAZ. BalancerSim saf bir
fizik + kontrol modelidir; bu yuzden dogrudan test edilebilir.

Dogrulanan sey UYDURMA DEGILDIR: CG'nin sifira yakinsamasi modelden
(karsi-agirlik fizigi + oransal/olu-bant kontrolcu) dogar. Testler hicbir
sonucu 'yakinsadi' diye elle yazmaz; gercek iterasyon sonucunu olcer.

Calistirma:
    python -m unittest test_sim -v
    veya
    python test_sim.py
"""
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import UI  # noqa: E402


class BalancerSimTests(unittest.TestCase):
    def test_converges_to_deadband(self):
        """Bilinen bir bozucudan baslayip CG olu-bant icine yakinsamali."""
        sim = UI.BalancerSim()
        sim.set_disturbance(4.5, -3.0)  # cm, merkezden uzak
        x0, y0 = sim.measured_cg()
        self.assertGreater(abs(x0), sim.deadband_cm)
        self.assertGreater(abs(y0), sim.deadband_cm)

        for _ in range(500):
            sim.step()

        x, y = sim.measured_cg()
        # Kontrolcu CG'yi olu-bant icine surmus olmali.
        self.assertLessEqual(abs(x), sim.deadband_cm + 1e-9)
        self.assertLessEqual(abs(y), sim.deadband_cm + 1e-9)
        self.assertTrue(sim.is_balanced())

    def test_error_monotonically_decreases(self):
        """Yakinsama gercek olmali: |CG hatasi| artmadan azalarak inmeli."""
        sim = UI.BalancerSim()
        sim.set_disturbance(5.0, 0.0)
        prev = abs(sim.measured_cg()[0])
        # Ilk birkac adimda hata kesinlikle azalmali (olu-bant disinda).
        decreased_steps = 0
        for _ in range(50):
            sim.step()
            cur = abs(sim.measured_cg()[0])
            # Hata ya azaldi ya da olu-bant icinde sabitlendi; asla artmadi.
            self.assertLessEqual(cur, prev + 1e-9)
            if cur < prev - 1e-9:
                decreased_steps += 1
            prev = cur
        self.assertGreater(decreased_steps, 0)

    def test_counterweight_moves_opposite_to_error(self):
        """Karsi-agirlik, hatayi kapatmak icin hatanin TERSI yonde gitmeli.
        Pozitif X hatasi -> karsi-agirlik -X yonune gider."""
        sim = UI.BalancerSim()
        sim.set_disturbance(4.0, 0.0)  # +X hatasi
        sim.step()
        self.assertLess(sim.cwx, 0.0)  # karsi-agirlik -X'e gitti

    def test_deadband_no_motion(self):
        """Olu-bant icindeki kucuk hata icin karsi-agirlik hic kimildamamali."""
        sim = UI.BalancerSim()
        sim.set_disturbance(0.1, -0.1)  # deadband (0.20) altinda
        before = (sim.cwx, sim.cwy)
        for _ in range(20):
            sim.step()
        after = (sim.cwx, sim.cwy)
        self.assertEqual(before, after)

    def test_loadcells_reconstruct_cg(self):
        """Uretilen yuk hucresi degerleri, ayni CG'yi geri vermeli
        (Arduino'nun moment hesabiyla tutarli)."""
        sim = UI.BalancerSim()
        sim.set_disturbance(2.0, -1.5)
        tel = sim.step()
        # UI etiketleri: LC1=On(w3), LC2=Sol(w2), LC3=Sag(w1)
        lc1, lc2, lc3 = tel["lc1"], tel["lc2"], tel["lc3"]
        w3, w2, w1 = lc1, lc2, lc3  # geri ata
        d = 14.5
        X1, Y1 = d * 0.7071, d * -0.7071
        X2, Y2 = -d * 0.7071, d * -0.7071
        X3, Y3 = 0.0, d
        total = w1 + w2 + w3
        mx = w1 * X1 + w2 * X2 + w3 * X3
        my = w1 * Y1 + w2 * Y2 + w3 * Y3
        # Arduino formulunun sonucu, sim'in bildirdigi CG ile eslesmeli.
        self.assertAlmostEqual(mx / total, tel["x_cg"], places=4)
        self.assertAlmostEqual(my / total, tel["y_cg"], places=4)
        self.assertAlmostEqual(total, sim.W, places=4)

    def test_add_disturbance_reconverges(self):
        """Denge saglandiktan sonra EK bozucu (servo testi) verilirse sistem
        yeniden dengeye gelmeli."""
        sim = UI.BalancerSim()
        sim.set_disturbance(3.0, 0.0)
        for _ in range(500):
            sim.step()
        self.assertTrue(sim.is_balanced())

        sim.add_disturbance(3.0, 0.0)  # yeni itme
        self.assertFalse(sim.is_balanced())
        for _ in range(500):
            sim.step()
        self.assertTrue(sim.is_balanced())

    def test_travel_limit_respected(self):
        """Cok buyuk (kapatilamayan) bozucuda karsi-agirlik seyahat sinirini
        asmamali (mekanik dayanak korumasi)."""
        sim = UI.BalancerSim()
        # M_CW*travel = 250 * 6cm = 1500 g*cm karsi-moment; W=200 => en fazla
        # 7.5 cm CG duzeltmesi. 40 cm hata kapatilamaz ama sinir asilmaz.
        sim.set_disturbance(40.0, 0.0)
        for _ in range(1000):
            sim.step()
        self.assertLessEqual(abs(sim.cwx), sim.travel_limit_cm + 1e-9)


if __name__ == "__main__":
    unittest.main(verbosity=2)
