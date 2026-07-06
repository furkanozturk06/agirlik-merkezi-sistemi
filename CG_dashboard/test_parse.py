"""Birim testleri: seri satir ayristirma (parse_data) mantigi.

Bu testler DONANIM GEREKTIRMEZ. SerialWorker.__init__ seri portu acmaz
(port yalnizca run() icinde acilir), bu yuzden parse_data'yi guvenle
dogrudan cagirabiliriz. data_ready sinyali yakalanip beklenen degerlerle
karsilastirilir.

Calistirma:
    python -m unittest test_parse -v
    veya
    python test_parse.py
"""
import os
import sys
import unittest

# GUI penceresi acilmasin diye offscreen platform (CI/headless icin).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtWidgets import QApplication  # noqa: E402
import UI  # noqa: E402

# Qt sinyalleri icin tek bir QApplication ornegi yeterli.
_app = QApplication.instance() or QApplication(sys.argv)


class ParseDataTests(unittest.TestCase):
    def setUp(self):
        # Port acilmaz; sadece nesne olusturulur.
        self.worker = UI.SerialWorker("COM_TEST", 9600)
        self.received = []
        self.worker.data_ready.connect(
            lambda w, x, y, l1, l2, l3: self.received.append((w, x, y, l1, l2, l3))
        )

    def test_readme_example_line(self):
        """README'deki ornek satir dogru ayristirilmali."""
        line = "Agirlik: 152.3  X_CG: -0.45  Y_CG: 1.20  LC1: 50.1  LC2: 51.0  LC3: 51.2"
        self.worker.parse_data(line)
        self.assertEqual(len(self.received), 1)
        w, x, y, l1, l2, l3 = self.received[0]
        self.assertAlmostEqual(w, 152.3, places=3)
        self.assertAlmostEqual(x, -0.45, places=3)
        self.assertAlmostEqual(y, 1.20, places=3)
        self.assertAlmostEqual(l1, 50.1, places=3)
        self.assertAlmostEqual(l2, 51.0, places=3)
        self.assertAlmostEqual(l3, 51.2, places=3)

    def test_zero_cg_line(self):
        """Toplam agirlik esik altinda iken CG 0 gonderilir (Arduino davranisi)."""
        line = "Agirlik: 3.0  X_CG: 0.00  Y_CG: 0.00  LC1: 1.0  LC2: 1.0  LC3: 1.0"
        self.worker.parse_data(line)
        self.assertEqual(len(self.received), 1)
        w, x, y, l1, l2, l3 = self.received[0]
        self.assertAlmostEqual(x, 0.0, places=6)
        self.assertAlmostEqual(y, 0.0, places=6)

    def test_negative_values(self):
        """Negatif koordinat ve yuk hucresi degerleri korunmali."""
        line = "Agirlik: 100.0  X_CG: -2.5  Y_CG: -3.75  LC1: -1.0  LC2: 40.0  LC3: 61.0"
        self.worker.parse_data(line)
        w, x, y, l1, l2, l3 = self.received[0]
        self.assertAlmostEqual(x, -2.5, places=3)
        self.assertAlmostEqual(y, -3.75, places=3)
        self.assertAlmostEqual(l1, -1.0, places=3)

    def test_missing_loadcells_default_zero(self):
        """LC alanlari yoksa 0.0 varsayilir, yine de agirlik/CG ayristirilir."""
        line = "Agirlik: 80.0  X_CG: 1.0  Y_CG: 2.0"
        self.worker.parse_data(line)
        self.assertEqual(len(self.received), 1)
        w, x, y, l1, l2, l3 = self.received[0]
        self.assertEqual((l1, l2, l3), (0.0, 0.0, 0.0))
        self.assertAlmostEqual(w, 80.0, places=3)

    def test_extra_whitespace_and_noise(self):
        """Fazladan bosluk ve on ek/son ek gurultu ayristirmayi bozmamali."""
        line = "  ...  Agirlik:   50.0    X_CG:  0.10   Y_CG:  0.20   LC1: 16.0  LC2: 17.0  LC3: 17.0   \r\n"
        self.worker.parse_data(line)
        self.assertEqual(len(self.received), 1)
        w, x, y, l1, l2, l3 = self.received[0]
        self.assertAlmostEqual(w, 50.0, places=3)
        self.assertAlmostEqual(x, 0.10, places=3)

    def test_garbage_line_does_not_emit(self):
        """Alakasiz/bozuk satir icin cokme olmamali ve sinyal yayilmamali."""
        for bad in ["", "merhaba dunya", "Agirlik: abc X_CG: def", "12345", "System Baslatiliyor..."]:
            self.worker.parse_data(bad)
        self.assertEqual(len(self.received), 0)

    def test_demo_line_format_is_parseable(self):
        """DemoWorker'in urettigi satir formati parse_data ile uyumlu olmali."""
        weight, x_cg, y_cg, lc1, lc2, lc3 = 150.0, 1.23, -0.98, 50.0, 51.0, 49.0
        line = ("Agirlik: {:.1f}  X_CG: {:.2f}  Y_CG: {:.2f}  "
                "LC1: {:.1f}  LC2: {:.1f}  LC3: {:.1f}").format(
                    weight, x_cg, y_cg, lc1, lc2, lc3)
        self.worker.parse_data(line)
        self.assertEqual(len(self.received), 1)
        w, x, y, l1, l2, l3 = self.received[0]
        self.assertAlmostEqual(x, 1.23, places=2)
        self.assertAlmostEqual(y, -0.98, places=2)
        self.assertAlmostEqual(l1, 50.0, places=2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
