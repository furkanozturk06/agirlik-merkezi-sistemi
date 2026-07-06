"""Uctan uca DEMO: DemoWorker (Qt is parcacigi) gercekten calistirilir.

Donanim ve ekran GEREKMEZ (offscreen). DemoWorker'in yaydigi data_ready
sinyalleri toplanir; CG'nin sifira yakinsamasi ve 'servo testi' bozucusuna
verilen tepki ekrana yazdirilir. Boylece simulasyonun UI veri yolu (worker ->
sinyal -> parse) gercekten kosturulmus olur.

Calistirma:
    QT_QPA_PLATFORM=offscreen python demo_run.py
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import UI

app = QApplication.instance() or QApplication(sys.argv)

samples = []


def on_data(weight, x, y, lc1, lc2, lc3):
    samples.append((x, y))


worker = UI.DemoWorker()
worker.data_ready.connect(on_data)
worker.start()

phase = {"n": 0}


def tick():
    phase["n"] += 1
    if phase["n"] == 1:
        # Baslangic bozucusundan sonra ilk yakinsama olcumu.
        x, y = samples[-1] if samples else (None, None)
        print(f"[t~1.0s] Baslangic sonrasi CG: X={x:.3f} Y={y:.3f} cm  (ornek={len(samples)})")
    elif phase["n"] == 2:
        x, y = samples[-1]
        print(f"[t~2.0s] Yakinsama sonrasi CG: X={x:.3f} Y={y:.3f} cm")
        assert abs(x) < 0.25 and abs(y) < 0.25, "Sim baslangic bozucusunu dengeleyemedi!"
        print("        -> Baslangic bozucusu dengelendi (|CG| < deadband).")
        # Simdi bir 'Servo X testi' bozucusu enjekte et.
        worker.bump_disturbance(3.0, 0.0)
        print("[t~2.0s] Servo X testi: +3.0 cm ek bozucu enjekte edildi.")
    elif phase["n"] == 3:
        x, y = samples[-1]
        print(f"[t~3.0s] Bozucu hemen sonrasi CG: X={x:.3f} Y={y:.3f} cm (sapma bekleniyor)")
    elif phase["n"] >= 5:
        x, y = samples[-1]
        print(f"[t~5.0s] Servo testi sonrasi yeniden yakinsama: X={x:.3f} Y={y:.3f} cm")
        assert abs(x) < 0.25 and abs(y) < 0.25, "Sim servo-testi bozucusunu dengeleyemedi!"
        print("        -> Ek bozucu da dengelendi. SIMULASYON GERCEKTEN CALISIYOR.")
        worker.stop()
        worker.wait()
        print(f"Toplam toplanan ornek: {len(samples)}")
        print("DEMO PASS")
        app.quit()
        return


timer = QTimer()
timer.timeout.connect(tick)
timer.start(1000)  # her 1 saniyede bir faz

# Guvenlik: 8 saniye sonra kesin cik.
QTimer.singleShot(8000, app.quit)
app.exec_()
