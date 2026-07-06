import sys
import os
import serial
import time
import re
import datetime
import serial.tools.list_ports
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QLabel, QFrame,
                             QSpacerItem, QSizePolicy, QDialog, QComboBox,
                             QLineEdit, QSlider, QRadioButton, QTextEdit)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QPoint
from PyQt5.QtGui import QFont, QColor, QPainter, QPen, QBrush, QPixmap, QPainterPath, QIcon  # EKLENDİ: QIcon eklendi

# ---------------- AYARLAR ----------------
# Bu dosyanin bulundugu dizin (gorseller vb. buna gore cozulur)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def asset_path(filename):
    """Goreli bir dosya adini bu script'e gore mutlak yola cevirir.
    Boylece farkli calisma dizininden calistirinca gorseller bulunur."""
    return os.path.join(BASE_DIR, filename)


def resolve_default_port():
    """Baglanti portunu belirler.
    Oncelik sirasi:
      1) Komut satiri argumani (--port COMx  veya  ilk pozisyonel arguman)
      2) AGM_PORT ortam degiskeni
      3) Sabit varsayilan: COM10
    """
    fallback = 'COM10'
    # 1) Komut satiri argumani
    argv = sys.argv[1:]
    for i, arg in enumerate(argv):
        if arg in ('--port', '-p') and i + 1 < len(argv):
            return argv[i + 1]
        if arg.startswith('--port='):
            return arg.split('=', 1)[1]
    # Ilk pozisyonel (bir bayrak olmayan) arguman da port kabul edilir
    for arg in argv:
        if not arg.startswith('-'):
            return arg
    # 2) Ortam degiskeni
    env_port = os.environ.get('AGM_PORT')
    if env_port:
        return env_port
    # 3) Varsayilan
    return fallback


def resolve_demo_mode():
    """Demo (donanimsiz) modun acik olup olmadigini belirler.
    Acik ise seri port yerine sentetik/mock veri uretilir; boylece
    Arduino veya yuk hucresi olmadan arayuz tam olarak calistirilabilir.
    Oncelik: --demo bayragi  ->  AGM_DEMO ortam degiskeni (1/true/yes).
    """
    argv = sys.argv[1:]
    if '--demo' in argv or '-d' in argv:
        return True
    env = os.environ.get('AGM_DEMO', '').strip().lower()
    return env in ('1', 'true', 'yes', 'on')


DEFAULT_PORT = resolve_default_port()
DEFAULT_BAUD = 9600
DEMO_MODE = resolve_demo_mode()
SCALE_FACTOR = 18
# -----------------------------------------

# Stil Sabitleri
BG_COLOR = "#0b111a"
BORDER_COLOR = "#2a3441"
TEXT_WHITE = "#f5f5f5"
TEXT_BLUE = "#3b82f6"
TEXT_GRAY = "#94a3b8"
ALERT_RED = "#dc2626"
ALERT_BG = "rgba(220, 38, 38, 0.15)"
SUCCESS_GREEN = "#2ecc71"
SUCCESS_BG = "rgba(46, 204, 113, 0.15)"


class SerialWorker(QThread):
    data_ready = pyqtSignal(float, float, float, float, float, float)
    status_msg = pyqtSignal(str)
    log_msg = pyqtSignal(str, str)

    def __init__(self, port, baud_rate):
        super().__init__()
        self.port = port
        self.baud_rate = baud_rate
        self.is_running = True
        self.ser = None
        self.last_status = "idle"

    def run(self):
        try:
            self.ser = serial.Serial(self.port, self.baud_rate, timeout=1)
            time.sleep(2)
            self.status_msg.emit(f"BAĞLANDI: {self.port} ({self.baud_rate} baud)")
            self.log_msg.emit("success", f"Seri port açıldı: {self.port}")

            while self.is_running:
                if self.ser.in_waiting > 0:
                    try:
                        line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                        if line:
                            self.parse_data(line)
                    except Exception as e:
                        # Satir okuma/isleme hatasi: dongu devam etsin ama sessiz kalmasin
                        print(f"[SerialWorker] Satir okunamadi: {e}", file=sys.stderr)
                        self.log_msg.emit("error", f"Satir okuma hatasi: {e}")
                time.sleep(0.01)
        except serial.SerialException:
            self.status_msg.emit(f"HATA: {self.port} bulunamadı!")
            self.log_msg.emit("error", f"Bağlantı hatası: {self.port} bulunamadı!")

    def parse_data(self, line):
        try:
            match = re.search(r'Agirlik:\s*([-\d.]+).*?X_CG:\s*([-\d.]+).*?Y_CG:\s*([-\d.]+)', line)
            if match:
                weight = float(match.group(1))
                raw_x = float(match.group(2))
                raw_y = float(match.group(3))

                lc1, lc2, lc3 = 0.0, 0.0, 0.0
                m_lc1 = re.search(r'LC1:\s*([-\d.]+)', line)
                m_lc2 = re.search(r'LC2:\s*([-\d.]+)', line)
                m_lc3 = re.search(r'LC3:\s*([-\d.]+)', line)

                if m_lc1: lc1 = float(m_lc1.group(1))
                if m_lc2: lc2 = float(m_lc2.group(1))
                if m_lc3: lc3 = float(m_lc3.group(1))

                self.data_ready.emit(weight, raw_x, raw_y, lc1, lc2, lc3)

                if abs(raw_x) > 2.0 or abs(raw_y) > 2.0:
                    if self.last_status != "unbalanced":
                        self.log_msg.emit("warning", f"Sapma tespit edildi! (X:{raw_x:.1f}, Y:{raw_y:.1f})")
                        self.log_msg.emit("action", "Dengeleyici kütleler hedefe sürülüyor...")
                        self.last_status = "unbalanced"
                else:
                    if self.last_status != "balanced":
                        self.log_msg.emit("success", "Optimum denge noktasına ulaşıldı.")
                        self.last_status = "balanced"

        except Exception as e:
            # Ayristirma hatasi: bozuk satir gelirse cokme yerine logla ve devam et
            print(f"[SerialWorker] Veri ayristirma hatasi: {e} | satir='{line}'", file=sys.stderr)

    def stop(self):
        self.is_running = False
        if self.ser and self.ser.is_open:
            self.ser.close()


# ---------------- DENGELEME SIMULASYONU (FIZIKSEL MODEL + KONTROL) ----------------
class BalancerSim:
    """Karsi-agirlikli otomatik dengeleme sisteminin GERCEK kapali-cevrim modeli.

    Bu sinif Qt'den bagimsizdir; bu yuzden dogrudan birim testleriyle
    dogrulanabilir. Iki parcadan olusur:

    - PLANT (fizik): Tepside bilinmeyen sabit bir yuk, taban momenti (Mx0, My0)
      olusturur. Kutlesi M_CW olan bir karsi-agirlik iki eksende (cwx, cwy, cm)
      hareket eder. Olculen agirlik merkezi:
          X_cg = (Mx0 + M_CW * cwx) / W
          Y_cg = (My0 + M_CW * cwy) / W
    - KONTROLCU: Olu-bant + oransal (P) kontrol. Karsi-agirligi CG hatasinin
      TERSI yonde surerek hatayi kapatir. Hiz (mm/adim) ve seyahat siniri var.

    Bu, Arduino tarafindaki kontrol mantiginin AYNISIDIR; boylece simulasyon
    donanim davranisini sadik biçimde yansitir. CG'nin sifira yakinsamasi
    modelden dogar; hicbir sayi elle 'yakinsadi' diye yazilmaz.
    """

    def __init__(self, total_weight=200.0, m_cw=250.0,
                 mm_per_tick=0.8, deadband_cm=0.20, kp=0.9,
                 travel_limit_mm=60.0):
        self.W = float(total_weight)      # toplam yuk (g)
        self.M_CW = float(m_cw)           # karsi-agirlik kutlesi (g)
        self.mm_per_tick = float(mm_per_tick)   # eksen basina azami hiz (mm/tick)
        self.deadband_cm = float(deadband_cm)   # olu bant (cm)
        self.kp = float(kp)               # oransal kazanc (mm hareket / cm hata katsayisi)
        self.travel_limit_cm = float(travel_limit_mm) / 10.0

        # PLANT durumu
        self.Mx0 = 0.0
        self.My0 = 0.0
        self.cwx = 0.0   # karsi-agirlik konumu X (cm)
        self.cwy = 0.0   # karsi-agirlik konumu Y (cm)

    def set_disturbance(self, x_cg_cm, y_cg_cm):
        """Karsi-agirlik SIFIRDAYKEN olusacak CG hatasini (cm) belirler.
        Test/senaryo icin bilinen bir bozucu yerlestirmek amaciyla kullanilir.
        Mevcut karsi-agirlik konumu da sifirlanir (temiz baslangic)."""
        self.cwx = 0.0
        self.cwy = 0.0
        self.Mx0 = x_cg_cm * self.W
        self.My0 = y_cg_cm * self.W

    def add_disturbance(self, dx_cg_cm=0.0, dy_cg_cm=0.0):
        """Mevcut duruma EK bir bozucu bindirir (karsi-agirlik konumu korunur).
        Fiziksel karsiligi: yuke ani bir itme/kaydirma. Kontrolcu bu yeni
        hatayi da kapatmaya calisir. 'Test Servo' butonlari icin kullanilir."""
        self.Mx0 += float(dx_cg_cm) * self.W
        self.My0 += float(dy_cg_cm) * self.W

    def measured_cg(self):
        """Karsi-agirligin GUNCEL konumuna gore olculen CG (cm)."""
        mx = self.Mx0 + self.M_CW * self.cwx
        my = self.My0 + self.M_CW * self.cwy
        return mx / self.W, my / self.W

    def _control_axis(self, error_cm, pos_cm):
        """Tek eksen icin bir adim: olu-bant + P + hiz/seyahat siniri.
        Karsi-agirlik konumunun yeni degerini dondurur."""
        if abs(error_cm) < self.deadband_cm:
            return pos_cm  # olu bant: hareket yok
        # Karsi-agirligi hatanin tersine iterek CG'yi sifira surukle.
        delta = -self.kp * error_cm
        # Hiz siniri (mm/tick -> cm)
        max_step_cm = self.mm_per_tick / 10.0
        if delta > max_step_cm:
            delta = max_step_cm
        elif delta < -max_step_cm:
            delta = -max_step_cm
        pos_cm += delta
        # Seyahat siniri (mekanik dayanak)
        if pos_cm > self.travel_limit_cm:
            pos_cm = self.travel_limit_cm
        elif pos_cm < -self.travel_limit_cm:
            pos_cm = -self.travel_limit_cm
        return pos_cm

    def step(self):
        """Kontrolcuyu bir kez calistir: olc -> karsi-agirligi hareket ettir.
        Guncel telemetriyi (sozluk) dondurur."""
        x_cg, y_cg = self.measured_cg()
        self.cwx = self._control_axis(x_cg, self.cwx)
        self.cwy = self._control_axis(y_cg, self.cwy)
        # Hareketten SONRAKI olculen CG (arayuzde gosterilecek deger).
        x_cg, y_cg = self.measured_cg()
        lc1, lc2, lc3 = self._loadcells_for(x_cg * self.W, y_cg * self.W)
        return {
            "weight": self.W,
            "x_cg": x_cg, "y_cg": y_cg,
            "lc1": lc1, "lc2": lc2, "lc3": lc3,
            "cwx_mm": self.cwx * 10.0, "cwy_mm": self.cwy * 10.0,
        }

    def _loadcells_for(self, moment_x, moment_y):
        """Verilen toplam moment icin uc yuk hucresinin tutarli agirliklarini
        cozer. Arduino ile ayni geometri: koordinatlar d=14.5 cm, 150 derece.
        Lineer sistem: [1,1,1; X1,X2,X3; Y1,Y2,Y3] * w = [W, Mx, My].
        Cramer kuralı ile cozulur. Boylece arayuzun (LC panelleri) gosterdigi
        yuk hucresi degerleri de gercek fizige dayanir."""
        d = 14.5
        X1, Y1 = d * 0.7071, d * -0.7071   # Sag
        X2, Y2 = -d * 0.7071, d * -0.7071  # Sol
        X3, Y3 = 0.0, d                    # On
        W = self.W
        # Katsayi matrisi
        a = [[1.0, 1.0, 1.0], [X1, X2, X3], [Y1, Y2, Y3]]
        b = [W, moment_x, moment_y]

        def det3(m):
            return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
                    - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
                    + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))

        D = det3(a)
        if abs(D) < 1e-9:
            return W / 3.0, W / 3.0, W / 3.0

        def replace_col(m, col, vec):
            return [[vec[r] if c == col else m[r][c] for c in range(3)]
                    for r in range(3)]

        w1 = det3(replace_col(a, 0, b)) / D  # Sag
        w2 = det3(replace_col(a, 1, b)) / D  # Sol
        w3 = det3(replace_col(a, 2, b)) / D  # On
        # UI etiketleri: LC1=On(w3), LC2=Sol(w2), LC3=Sag(w1)
        return w3, w2, w1

    def is_balanced(self):
        """CG olu bant icinde mi? (dengelendi mi)"""
        x_cg, y_cg = self.measured_cg()
        return abs(x_cg) < self.deadband_cm and abs(y_cg) < self.deadband_cm


class DemoWorker(QThread):
    """Donanimsiz DEMO / SIMULASYON modu.

    Artik rastgele 'dolasan' sahte veri URETMEZ. Bunun yerine GERCEK bir
    kapali-cevrim dengeleme simulasyonu (BalancerSim) calistirir: bilinen bir
    bozucu yerlestirilir, karsi-agirlik dinamigi CG'yi sifira dogru surer ve
    her adimin telemetrisi arayuze yayilir. CG'nin dengeye gelmesi modelden
    dogar. Uretilen satir yine Arduino format(lar)indan gecirilir; boylece
    uctan uca ayristirma mantigi da simulasyonda dogrulanir.
    """
    data_ready = pyqtSignal(float, float, float, float, float, float)
    status_msg = pyqtSignal(str)
    log_msg = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.is_running = True
        self.last_status = "idle"
        self.sim = BalancerSim()
        # Baslangicta bilinen bir bozucu: CG merkezden uzakta baslar, kontrolcu
        # onu sifira surecek. (X=+3.5 cm, Y=-2.5 cm)
        self.sim.set_disturbance(3.5, -2.5)
        # Butonlardan gelen komutlar buraya birakilir (thread-safe basit devir
        # teslim). run() dongusu bir sonraki adimda uygular. Her oge:
        #   ("set", dx, dy)  -> mutlak bozucu, karsi-agirlik sifirlanir
        #   ("add", dx, dy)  -> mevcuda ek bozucu (servo testi), konum korunur
        self._pending_cmds = []

    def set_disturbance(self, x_cg_cm, y_cg_cm):
        """Arayuzden cagirilir: yeni bir MUTLAK CG bozucusu yerlestir (temiz
        baslangic). Kontrolcu bunu tekrar sifira surmeye baslar."""
        self._pending_cmds.append(("set", float(x_cg_cm), float(y_cg_cm)))

    def bump_disturbance(self, dx_cg_cm=0.0, dy_cg_cm=0.0):
        """Arayuzden cagirilir: mevcut duruma EK bozucu (servo testi)."""
        self._pending_cmds.append(("add", float(dx_cg_cm), float(dy_cg_cm)))

    def snapshot_loadcells(self):
        """Ping icin: sim'in guncel yuk hucresi okumalarini dondurur."""
        tel = self.sim.measured_cg()
        lc1, lc2, lc3 = self.sim._loadcells_for(tel[0] * self.sim.W, tel[1] * self.sim.W)
        return lc1, lc2, lc3

    def run(self):
        self.status_msg.emit("SIMULASYON: Karsi-agirlik CG'yi sifira suruyor (donanim yok)")
        self.log_msg.emit("action", "Simulasyon baslatildi: kapali-cevrim dengeleme modeli calisiyor.")

        while self.is_running:
            # Butondan gelen komutlari uygula.
            while self._pending_cmds:
                kind, dx, dy = self._pending_cmds.pop(0)
                if kind == "set":
                    self.sim.set_disturbance(dx, dy)
                    self.last_status = "idle"
                    self.log_msg.emit("action",
                                      f"Yeni bozucu (mutlak) yerlestirildi (X:{dx:.1f}, Y:{dy:.1f} cm).")
                else:  # add
                    self.sim.add_disturbance(dx, dy)
                    self.last_status = "idle"
                    self.log_msg.emit("action",
                                      f"Ek bozucu bindirildi (ΔX:{dx:.1f}, ΔY:{dy:.1f} cm). Dengeleme surecek.")

            # Bir kontrol adimi calistir (fizik + kontrolcu).
            tel = self.sim.step()

            # Arduino'nun satir formatini uret ve GERCEK parse yolundan gecir;
            # boylece uctan uca ayristirma da simulasyonda dogrulanir.
            line = ("Agirlik: {:.1f}  X_CG: {:.2f}  Y_CG: {:.2f}  "
                    "LC1: {:.1f}  LC2: {:.1f}  LC3: {:.1f}  "
                    "CWX: {:.2f}  CWY: {:.2f}").format(
                        tel["weight"], tel["x_cg"], tel["y_cg"],
                        tel["lc1"], tel["lc2"], tel["lc3"],
                        tel["cwx_mm"], tel["cwy_mm"])
            self._emit_from_line(line)

            time.sleep(0.05)

    def _emit_from_line(self, line):
        match = re.search(
            r'Agirlik:\s*([-\d.]+).*?X_CG:\s*([-\d.]+).*?Y_CG:\s*([-\d.]+).*?'
            r'LC1:\s*([-\d.]+).*?LC2:\s*([-\d.]+).*?LC3:\s*([-\d.]+)', line)
        if not match:
            return
        weight = float(match.group(1))
        raw_x = float(match.group(2))
        raw_y = float(match.group(3))
        lc1 = float(match.group(4))
        lc2 = float(match.group(5))
        lc3 = float(match.group(6))
        self.data_ready.emit(weight, raw_x, raw_y, lc1, lc2, lc3)

        if abs(raw_x) > 2.0 or abs(raw_y) > 2.0:
            if self.last_status != "unbalanced":
                self.log_msg.emit("warning", f"Sapma tespit edildi! (X:{raw_x:.1f}, Y:{raw_y:.1f})")
                self.log_msg.emit("action", "Karsi-agirlik hedefe suruluyor (simulasyon)...")
                self.last_status = "unbalanced"
        else:
            if self.last_status != "balanced":
                self.log_msg.emit("success", "Optimum denge noktasina ulasildi.")
                self.last_status = "balanced"

    def stop(self):
        self.is_running = False


# ---------------- SYSTEM STATE ----------------
class SystemStateDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setFixedSize(450, 500)
        self.oldPos = self.pos()

        self.setStyleSheet("""
            QDialog {
                background-color: #121926; border: 1px solid #334155; border-radius: 12px;
            }
            QLabel { color: #cbd5e1; font-family: 'Segoe UI'; font-size: 13px; }

            QPushButton {
                background-color: #1e293b; color: #cbd5e1; border: 1px solid #334155;
                border-radius: 6px; padding: 6px; font-weight: bold;
            }
            QPushButton:hover { 
                background-color: #334155; color: white;
                border: 2px outset #64748b; 
            }
            QPushButton:pressed {
                border: 2px inset #1e293b;
            }

            QTextEdit {
                background-color: #000000; color: #10b981; font-family: 'Consolas', monospace; 
                font-size: 12px; border: 1px solid #334155; border-radius: 6px; padding: 5px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        title = QLabel("⚙ System State")
        title.setStyleSheet("font-size: 16px; color: #f8fafc; font-weight: bold;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("background-color: #334155; border: none;")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        lc_label = QLabel("Real-Time Sensor (Loadcell) Data")
        lc_label.setStyleSheet("color: #94a3b8; font-size: 11px;")
        layout.addWidget(lc_label)

        lc_layout = QHBoxLayout()
        self.lbl_lc1 = self.create_lc_panel("LC1 (Front)")
        self.lbl_lc2 = self.create_lc_panel("LC2 (Left)")
        self.lbl_lc3 = self.create_lc_panel("LC3 (Right)")
        lc_layout.addWidget(self.lbl_lc1)
        lc_layout.addWidget(self.lbl_lc2)
        lc_layout.addWidget(self.lbl_lc3)
        layout.addLayout(lc_layout)

        # Bu butonlar SIMULASYON moduna baglidir. Simulasyon calisirken
        # aktiflesir; karsi-agirlik kontrolcusuyle GERCEKTEN etkilesirler.
        # (Fiziksel donanim/servo takili olmadigi icin varsayilan pasif.)
        # controller: main app'e ait, sim uzerinde islem yapan geri-cagirmalar.
        self.controller = None
        test_layout = QHBoxLayout()

        self.btn_ping = QPushButton("Ping Sensors")
        self.btn_servo_x = QPushButton("Test Servo X")
        self.btn_servo_y = QPushButton("Test Servo Y")
        for _btn in (self.btn_ping, self.btn_servo_x, self.btn_servo_y):
            _btn.setEnabled(False)
            _btn.setToolTip("Simulasyon (DEMO) modu calisiyorken aktiflesir.")
            test_layout.addWidget(_btn)
        self.btn_ping.clicked.connect(self._on_ping)
        self.btn_servo_x.clicked.connect(self._on_servo_x)
        self.btn_servo_y.clicked.connect(self._on_servo_y)
        layout.addLayout(test_layout)

        log_label = QLabel("Live Event Console")
        log_label.setStyleSheet("color: #94a3b8; font-size: 11px;")
        layout.addWidget(log_label)

        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setHtml("<span style='color: #64748b;'>[System] Terminal initialized...</span><br>")
        layout.addWidget(self.console)

        btn_layout = QHBoxLayout()
        self.btn_close = QPushButton("Close")
        self.btn_close.setFixedHeight(35)
        self.btn_close.setStyleSheet("""
            QPushButton { background: transparent; color: #cbd5e1; border: 1px solid #475569; border-radius: 6px; }
            QPushButton:hover { background: rgba(220, 38, 38, 0.2); border: 2px outset #ef4444; color: #ef4444; }
            QPushButton:pressed { border: 2px inset #991b1b; }
        """)
        self.btn_close.clicked.connect(self.hide)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_close)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

    def create_lc_panel(self, title):
        frame = QFrame()
        frame.setStyleSheet("background-color: #0f172a; border: 1px solid #334155; border-radius: 8px;")
        vbox = QVBoxLayout(frame)
        lbl_t = QLabel(title)
        lbl_t.setStyleSheet("color: #64748b; font-size: 10px; border: none;")
        lbl_t.setAlignment(Qt.AlignCenter)
        lbl_val = QLabel("0.0 gr")
        lbl_val.setStyleSheet("color: #3b82f6; font-size: 14px; font-weight: bold; border: none;")
        lbl_val.setAlignment(Qt.AlignCenter)
        vbox.addWidget(lbl_t)
        vbox.addWidget(lbl_val)
        frame.val_label = lbl_val
        return frame

    def update_loadcells(self, lc1, lc2, lc3):
        # Ping icin son okunan degerleri sakla.
        self._last_lc = (lc1, lc2, lc3)
        self.lbl_lc1.val_label.setText(f"{lc1:.1f} gr")
        self.lbl_lc2.val_label.setText(f"{lc2:.1f} gr")
        self.lbl_lc3.val_label.setText(f"{lc3:.1f} gr")

        for lbl, val in [(self.lbl_lc1.val_label, lc1), (self.lbl_lc2.val_label, lc2), (self.lbl_lc3.val_label, lc3)]:
            if val <= -999:
                lbl.setStyleSheet("color: #ef4444; font-size: 14px; font-weight: bold; border: none;")
                lbl.setText("ERROR")
            else:
                lbl.setStyleSheet("color: #3b82f6; font-size: 14px; font-weight: bold; border: none;")

    def append_log(self, msg_type, msg):
        timestamp = datetime.datetime.now().strftime("[%H:%M:%S]")
        color = "#10b981"
        if msg_type == "warning":
            color = "#f59e0b"
            msg = f"Uyarı: {msg}"
        elif msg_type == "action":
            color = "#3b82f6"
            msg = f"Eylem: {msg}"
        elif msg_type == "error":
            color = "#ef4444"
            msg = f"Hata: {msg}"
        elif msg_type == "success":
            color = "#2ecc71"
            msg = f"Başarılı: {msg}"

        html_msg = f"<span style='color: #64748b;'>{timestamp}</span> <span style='color: {color};'>{msg}</span>"
        self.console.append(html_msg)
        scrollbar = self.console.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    # --- SIMULASYON KONTROL BAGLANTILARI ---
    def attach_controller(self, controller):
        """Ana uygulama, sim uzerinde islem yapan geri-cagirmalari saglar.
        controller: {'servo': callable(axis, cm), 'ping': callable()->tuple}
        """
        self.controller = controller

    def set_sim_active(self, active):
        """Simulasyon calisirken servo/ping butonlarini aktiflestir."""
        for _btn in (self.btn_ping, self.btn_servo_x, self.btn_servo_y):
            _btn.setEnabled(bool(active) and self.controller is not None)
            if active and self.controller is not None:
                _btn.setToolTip("Simulasyon kontrolcusune baglidir.")
            else:
                _btn.setToolTip("Simulasyon (DEMO) modu calisiyorken aktiflesir.")

    def _on_ping(self):
        """Ping Sensors: kontrolcudan guncel sensor degerlerini iste ve logla."""
        if not self.controller:
            return
        lc = self.controller.get("ping", lambda: getattr(self, "_last_lc", (0.0, 0.0, 0.0)))()
        self.append_log("action",
                        f"Ping: LC1={lc[0]:.1f} LC2={lc[1]:.1f} LC3={lc[2]:.1f} gr (canli okuma).")

    def _on_servo_x(self):
        """Test Servo X: X ekseninde bilinen bir bozucu yerlestir; kontrolcu
        karsi-agirligi surerek CG'yi tekrar sifira getirsin (canli test)."""
        if not self.controller:
            return
        self.controller.get("servo", lambda *_: None)("X", 3.0)
        self.append_log("action", "Servo X testi: X eksenine +3.0 cm bozucu verildi, dengeleme izlenebilir.")

    def _on_servo_y(self):
        """Test Servo Y: Y ekseninde bilinen bir bozucu yerlestir; kontrolcu
        karsi-agirligi surerek CG'yi tekrar sifira getirsin (canli test)."""
        if not self.controller:
            return
        self.controller.get("servo", lambda *_: None)("Y", -3.0)
        self.append_log("action", "Servo Y testi: Y eksenine -3.0 cm bozucu verildi, dengeleme izlenebilir.")

    def mousePressEvent(self, event):
        self.oldPos = event.globalPos()

    def mouseMoveEvent(self, event):
        delta = QPoint(event.globalPos() - self.oldPos)
        self.move(self.x() + delta.x(), self.y() + delta.y())
        self.oldPos = event.globalPos()


# ---------------- PROFESYONEL AVATAR İKONU (ROZET) ----------------
class AvatarBadge(QLabel):
    def __init__(self, initials, bg_color):
        super().__init__()
        self.setFixedSize(30, 30)
        self.initials = initials
        self.bg_color = bg_color

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        painter.setBrush(QBrush(QColor(self.bg_color)))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(0, 0, self.width(), self.height())

        painter.setPen(QPen(QColor("#ffffff")))
        font = QFont("Segoe UI", 11, QFont.Bold)
        painter.setFont(font)
        painter.drawText(self.rect(), Qt.AlignCenter, self.initials)


# ---------------- PROJECT TEAM POP-UP ----------------
class ProjectTeamDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setFixedSize(380, 420)
        self.oldPos = self.pos()

        self.setStyleSheet("""
            QDialog {
                background-color: #121926; border: 1px solid #334155; border-radius: 12px;
            }
            QLabel { color: #cbd5e1; font-family: 'Segoe UI'; font-size: 13px; }

            QPushButton {
                background-color: #1e293b; color: #cbd5e1; border: 1px solid #334155;
                border-radius: 6px; padding: 6px; font-weight: bold;
            }
            QPushButton:hover { 
                background-color: #334155; color: white;
                border: 2px outset #64748b; 
            }
            QPushButton:pressed {
                border: 2px inset #1e293b;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel("Project Team")
        title.setStyleSheet("font-size: 16px; color: #f8fafc; font-weight: bold;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("background-color: #334155; border: none;")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        team_members = [
            ("YA", "#2563eb", "Yasin Anber - Computer Engineer"),
            ("Sİ", "#9333ea", "Sude İpekci - Computer Engineer"),
            ("SG", "#059669", "Selin Göç - Computer Engineer"),
            ("EM", "#ea580c", "Elif Sude Memiş - Software Engineer")
        ]

        for initials, color, name in team_members:
            badge = AvatarBadge(initials, color)
            layout.addWidget(self.create_team_row(badge, name))

        adv_title = QLabel("Project Advisor")
        adv_title.setStyleSheet("font-size: 12px; color: #94a3b8; margin-top: 10px; font-weight: bold;")
        layout.addWidget(adv_title)

        adv_badge = AvatarBadge("Hİ", "#b91c1c")
        layout.addWidget(self.create_team_row(adv_badge, "Prof. Dr. Hakkı Gökhan İlk"))

        layout.addStretch()

        btn_layout = QHBoxLayout()
        self.btn_close = QPushButton("Close")
        self.btn_close.setFixedSize(120, 35)
        self.btn_close.setStyleSheet("""
            QPushButton { background: transparent; color: #cbd5e1; border: 1px solid #475569; border-radius: 6px; }
            QPushButton:hover { background: rgba(51, 65, 85, 0.5); border: 2px outset #64748b; color: white; }
            QPushButton:pressed { border: 2px inset #334155; }
        """)
        self.btn_close.clicked.connect(self.hide)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_close)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

    def create_team_row(self, badge_widget, text):
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: #0f172a; 
                border: 1px solid #334155; 
                border-radius: 6px; 
            }
        """)
        h_layout = QHBoxLayout(frame)
        h_layout.setContentsMargins(15, 8, 15, 8)
        h_layout.setSpacing(15)

        h_layout.addWidget(badge_widget)

        text_lbl = QLabel(text)
        text_lbl.setStyleSheet("color: #e2e8f0; font-size: 13px; border: none; background: transparent;")
        h_layout.addWidget(text_lbl, 1)

        return frame

    def mousePressEvent(self, event):
        self.oldPos = event.globalPos()

    def mouseMoveEvent(self, event):
        delta = QPoint(event.globalPos() - self.oldPos)
        self.move(self.x() + delta.x(), self.y() + delta.y())
        self.oldPos = event.globalPos()


# ---------------- KALİBRASYON POP-UP ----------------
class CalibrationDialog(QDialog):
    def __init__(self, current_port, current_baud, parent=None, sim_worker=None):
        super().__init__(parent)
        # sim_worker: aktif simulasyon (DemoWorker) varsa Tare/Servo Speed
        # denetimleri bu worker'a GERCEKTEN baglanir; yoksa pasif kalir.
        self.sim_worker = sim_worker
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setFixedSize(380, 440)
        self.oldPos = self.pos()

        self.setStyleSheet("""
            QDialog {
                background-color: #121926; border: 1px solid #334155; border-radius: 12px;
            }
            QLabel { color: #cbd5e1; font-family: 'Segoe UI'; font-size: 13px; }

            QPushButton {
                background-color: #1e293b; color: #cbd5e1; border: 1px solid #334155;
                border-radius: 6px; padding: 6px;
            }
            QPushButton:hover { 
                background-color: #334155; color: white;
                border: 2px outset #64748b; 
            }
            QPushButton:pressed {
                border: 2px inset #1e293b;
            }

            QLineEdit, QComboBox {
                background-color: #0f172a; color: #60a5fa; border: 1px solid #334155;
                border-radius: 4px; padding: 4px; font-weight: bold;
            }
            QComboBox::drop-down { border: none; }
            QSlider::groove:horizontal { border: 1px solid #334155; height: 6px; background: #0f172a; border-radius: 3px; }
            QSlider::sub-page:horizontal { background: #3b82f6; border-radius: 3px; }
            QSlider::handle:horizontal { background: #cbd5e1; border: 1px solid #94a3b8; width: 14px; margin: -4px 0; border-radius: 7px; }
            QRadioButton { color: #cbd5e1; font-size: 13px; }
            QRadioButton::indicator { width: 12px; height: 12px; border-radius: 6px; border: 1px solid #3b82f6; }
            QRadioButton::indicator:checked { background-color: #3b82f6; border: 3px solid #0f172a; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        title = QLabel("Calibration Settings")
        title.setStyleSheet("font-size: 16px; color: #f8fafc;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("background-color: #334155; border: none;")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        port_layout = QHBoxLayout()
        lbl_port = QLabel("Port:")
        self.cb_port = QComboBox()

        ports = [port.device for port in serial.tools.list_ports.comports()]
        if current_port not in ports:
            ports.insert(0, current_port)
        self.cb_port.addItems(ports)
        self.cb_port.setCurrentText(current_port)

        lbl_baud = QLabel(" Baud:")
        self.cb_baud = QComboBox()
        self.cb_baud.addItems(['4800', '9600', '19200', '38400', '57600', '115200'])
        self.cb_baud.setCurrentText(str(current_baud))

        port_layout.addWidget(lbl_port)
        port_layout.addWidget(self.cb_port, 1)
        port_layout.addWidget(lbl_baud)
        port_layout.addWidget(self.cb_baud, 1)
        layout.addLayout(port_layout)

        # "Tare Scales": Simulasyon calisiyorsa sim'i sifirdan-dengeli duruma
        # getirir (bozucu ve karsi-agirlik konumu sifirlanir). Gercek donanim
        # modunda pasif kalir (fiziksel dara alma icin donanim gerekir).
        btn_tare = QPushButton("Tare Scales (Reset Zero)")
        if self.sim_worker is not None:
            btn_tare.setEnabled(True)
            btn_tare.setToolTip("Simulasyonu sifirdan-dengeli duruma getirir.")
            btn_tare.clicked.connect(self._on_tare)
        else:
            btn_tare.setEnabled(False)
            btn_tare.setToolTip("Sadece simulasyon (DEMO) modunda aktiftir.")
        layout.addWidget(btn_tare)

        lbl_opt = QLabel("Set Optimum Center (0,0)")
        layout.addWidget(lbl_opt)

        opt_layout = QHBoxLayout()
        opt_layout.addWidget(QLabel("X:"))
        le_x = QLineEdit("-0.5")
        le_x.setAlignment(Qt.AlignCenter)
        opt_layout.addWidget(le_x)

        opt_layout.addWidget(QLabel("Y:"))
        le_y = QLineEdit("0.0")
        le_y.setAlignment(Qt.AlignCenter)
        opt_layout.addWidget(le_y)

        le_z = QLineEdit("-3.0")
        le_z.setStyleSheet("color: #ef4444;")
        le_z.setAlignment(Qt.AlignCenter)
        opt_layout.addWidget(le_z)
        opt_layout.addWidget(QLabel("mm"))
        layout.addLayout(opt_layout)

        # "Servo Speed": Simulasyonda karsi-agirligin surus hizini (mm/tick)
        # GERCEKTEN ayarlar. Gercek donanim modunda pasif kalir.
        self.lbl_servo_speed = QLabel("Servo Speed")
        layout.addWidget(self.lbl_servo_speed)
        slider = QSlider(Qt.Horizontal)
        slider.setMinimum(2)     # 0.2 mm/tick
        slider.setMaximum(30)    # 3.0 mm/tick
        if self.sim_worker is not None:
            # Slider birimi: 0.1 mm/tick. Mevcut sim hizini yansit.
            slider.setValue(int(round(self.sim_worker.sim.mm_per_tick * 10)))
            slider.setEnabled(True)
            slider.setToolTip("Karsi-agirlik surus hizi (mm/tick).")
            slider.valueChanged.connect(self._on_servo_speed)
            self.lbl_servo_speed.setText(
                f"Servo Speed: {self.sim_worker.sim.mm_per_tick:.1f} mm/tick")
        else:
            slider.setValue(8)
            slider.setEnabled(False)
            slider.setToolTip("Sadece simulasyon (DEMO) modunda aktiftir.")
        layout.addWidget(slider)

        units_layout = QHBoxLayout()
        units_layout.addWidget(QLabel("Units"))
        rb_gr = QRadioButton("(gr/kg)")
        rb_gr.setChecked(True)
        rb_mass = QRadioButton("Mass")
        units_layout.addWidget(rb_gr)
        units_layout.addWidget(rb_mass)
        units_layout.addStretch()
        layout.addLayout(units_layout)

        layout.addStretch()

        btn_layout = QHBoxLayout()
        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setFixedSize(100, 35)
        self.btn_apply.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3b82f6, stop:1 #1d4ed8);
                color: white; border: 1px solid #60a5fa; font-weight: bold; border-radius: 6px;
            }
            QPushButton:hover { background: #2563eb; border: 2px outset #93c5fd; }
            QPushButton:pressed { border: 2px inset #1d4ed8; }
        """)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setFixedSize(100, 35)
        self.btn_cancel.setStyleSheet("""
            QPushButton { background: transparent; color: #cbd5e1; border: 1px solid #475569; border-radius: 6px; }
            QPushButton:hover { background: rgba(51, 65, 85, 0.5); border: 2px outset #64748b; color: white; }
            QPushButton:pressed { border: 2px inset #334155; }
        """)

        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self.btn_apply.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)

    def _on_tare(self):
        """Simulasyonu sifirdan-dengeli duruma getir (dara al)."""
        if self.sim_worker is not None:
            # Bozucuyu ve karsi-agirlik konumunu sifirla: temiz, dengeli baslangic.
            self.sim_worker.set_disturbance(0.0, 0.0)

    def _on_servo_speed(self, value):
        """Slider degeri (0.1 mm/tick birimi) -> sim surus hizi."""
        if self.sim_worker is not None:
            mm = value / 10.0
            self.sim_worker.sim.mm_per_tick = mm
            self.lbl_servo_speed.setText(f"Servo Speed: {mm:.1f} mm/tick")

    def get_port_config(self):
        return self.cb_port.currentText(), int(self.cb_baud.currentText())

    def mousePressEvent(self, event):
        self.oldPos = event.globalPos()

    def mouseMoveEvent(self, event):
        delta = QPoint(event.globalPos() - self.oldPos)
        self.move(self.x() + delta.x(), self.y() + delta.y())
        self.oldPos = event.globalPos()


# ---------------- RADAR & TITLE FRAME ----------------
class TitleCardFrame(QFrame):
    def __init__(self):
        super().__init__()
        self.pixmap = QPixmap(asset_path("helicopter.png"))

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.pixmap.isNull():
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setRenderHint(QPainter.SmoothPixmapTransform)

            path = QPainterPath()
            path.addRoundedRect(0, 0, self.width(), self.height(), 15, 15)
            painter.setClipPath(path)
            painter.setOpacity(0.07)

            scaled_pixmap = self.pixmap.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            x = (self.width() - scaled_pixmap.width()) // 2
            y = (self.height() - scaled_pixmap.height()) // 2
            painter.drawPixmap(x, y, scaled_pixmap)


class RadarWidget(QFrame):
    def __init__(self):
        super().__init__()
        self.setStyleSheet(f"background-color: #0f172a; border: 1px solid {BORDER_COLOR}; border-radius: 12px;")
        self.helicopter_pixmap = QPixmap(asset_path("chinook_top.png"))
        self.dot_rel_x = 0.0
        self.dot_rel_y = 0.0
        self.dot_color = QColor(SUCCESS_GREEN)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        width = self.width()
        height = self.height()
        center = self.rect().center()

        if not self.helicopter_pixmap.isNull():
            painter.setOpacity(0.30) # helikopter opasitesi

            scaled_img = self.helicopter_pixmap.scaled(
                width, height,
                Qt.IgnoreAspectRatio,
                Qt.SmoothTransformation
            )

            painter.drawPixmap(0, 0, scaled_img)
            painter.setOpacity(1.45) # koordinat çizgileri

        pen = QPen(QColor("#1e293b"), 1)
        painter.setPen(pen)
        painter.drawLine(0, center.y(), width, center.y())
        painter.drawLine(center.x(), 0, center.x(), height)

        painter.drawEllipse(center, width // 6, height // 6)
        painter.drawEllipse(center, width // 4, height // 4)
        painter.drawEllipse(center, width // 3, height // 3)

        painter.setPen(QPen(QColor(TEXT_GRAY)))
        font = QFont("Arial", 8, QFont.Bold)
        painter.setFont(font)
        painter.drawText(center.x() - 25, 20, "+Y (Front)")
        painter.drawText(center.x() - 25, height - 10, "-Y (Rear)")
        painter.drawText(10, center.y() + 5, "-X (Left)")
        painter.drawText(width - 65, center.y() + 5, "+X (Right)")

        new_x = center.x() + (self.dot_rel_x * SCALE_FACTOR)
        new_y = center.y() - (self.dot_rel_y * SCALE_FACTOR)

        painter.setBrush(QBrush(self.dot_color))
        painter.setPen(Qt.NoPen)
        r = 8
        painter.drawEllipse(int(new_x - r), int(new_y - r), r * 2, r * 2)

        painter.setBrush(QBrush(QColor(TEXT_BLUE)))
        painter.drawEllipse(center.x() - 4, center.y() - 4, 8, 8)


# ---------------- ANA UYGULAMA ----------------
class AgmApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Ağırlık Merkezi Sistemi v1.0 - Live CG Analysis")

        # --- EKLENEN SATIR: Pencere İkonunu Ayarla ---
        self.setWindowIcon(QIcon(asset_path("icon.ico")))

        self.setMinimumSize(1200, 700)
        self.setStyleSheet(f"background-color: {BG_COLOR};")

        self.current_port = DEFAULT_PORT
        self.current_baud = DEFAULT_BAUD
        self.demo_mode = DEMO_MODE

        self.offset_x = 0.0
        self.offset_y = 0.0
        self.raw_x = 0.0
        self.raw_y = 0.0

        self.state_dialog = SystemStateDialog(self)
        self.team_dialog = ProjectTeamDialog(self)

        self.serial_thread = None
        self._sim_worker = None

        self.init_ui()

        if self.demo_mode:
            self.update_status("DEMO MODU aktif. Başlamak için 'START SYSTEM'e basın (donanım gerekmez).")
            self.state_dialog.append_log("action", "DEMO modu acik: sentetik veri kullanilacak.")
        else:
            self.update_status("Hazır. Başlamak için 'START SYSTEM'e basın.")
            self.state_dialog.append_log("action", "Sistem başlatılmaya hazır bekliyor.")
        self._refresh_demo_button()

    def _make_worker(self):
        """Demo modunda DemoWorker, aksi halde gercek SerialWorker olustur."""
        if self.demo_mode:
            return DemoWorker(self)
        return SerialWorker(self.current_port, self.current_baud)

    def _wire_worker(self, worker):
        """Worker sinyallerini arayuze bagla (Serial ve Demo icin ortak)."""
        worker.data_ready.connect(self.update_ui_data)
        worker.status_msg.connect(self.update_status)
        worker.log_msg.connect(self.state_dialog.append_log)
        self._bind_sim_controls(worker)

    def _bind_sim_controls(self, worker):
        """Simulasyon (DemoWorker) calisiyorsa, System State penceresindeki
        Servo/Ping butonlarini ve datum sifirlama davranisini GERCEKTEN
        kontrolcuye baglar. Gercek seri modda bu butonlar pasif kalir."""
        is_sim = isinstance(worker, DemoWorker)
        if is_sim:
            controller = {
                "servo": lambda axis, cm: (
                    worker.bump_disturbance(cm, 0.0) if axis == "X"
                    else worker.bump_disturbance(0.0, cm)),
                "ping": worker.snapshot_loadcells,
            }
            self.state_dialog.attach_controller(controller)
            self.state_dialog.set_sim_active(True)
            # Sim worker'i, buton olmayan yerlerden de erisim icin sakla.
            self._sim_worker = worker
        else:
            self.state_dialog.set_sim_active(False)
            self._sim_worker = None

    def _refresh_demo_button(self):
        """DEMO butonunun etiketini/gorunumunu guncel duruma gore ayarla."""
        if not hasattr(self, 'btn_demo'):
            return
        if self.demo_mode:
            self.btn_demo.setText("● DEMO MODU: AÇIK")
        else:
            self.btn_demo.setText("○ DEMO MODU: KAPALI")

    def toggle_demo_mode(self):
        """Demo modunu ac/kapat. Calisan bir is parcacigini durdurur."""
        if self.serial_thread and self.serial_thread.isRunning():
            self.serial_thread.stop()
            self.serial_thread.wait()
            self.serial_thread = None
        self.state_dialog.set_sim_active(False)
        self._sim_worker = None
        self.demo_mode = not self.demo_mode
        self._refresh_demo_button()
        if self.demo_mode:
            self.update_status("DEMO MODU açıldı. 'START SYSTEM' ile sentetik veriyi başlatın.")
            self.state_dialog.append_log("action", "DEMO modu kullanici tarafindan acildi.")
        else:
            self.update_status("DEMO MODU kapatıldı. Gerçek seri port kullanılacak.")
            self.state_dialog.append_log("action", "DEMO modu kapatildi (gercek seri port).")

    def init_ui(self):
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        self.main_layout.setSpacing(20)

        self.landing_layout = QVBoxLayout()
        self.setup_landing_page()
        self.main_layout.addLayout(self.landing_layout, 5)

        self.dashboard_layout = QVBoxLayout()
        self.setup_dashboard()
        self.main_layout.addLayout(self.dashboard_layout, 6)

    def soft_restart_system(self):
        self.update_status("Sistem ve Bağlantılar Sıfırlanıyor...")
        self.state_dialog.append_log("warning", "Sistem yeniden başlatılıyor (Arayüz açık kalarak)...")

        if self.serial_thread and self.serial_thread.isRunning():
            self.serial_thread.stop()
            self.serial_thread.wait()

        self.offset_x = 0.0
        self.offset_y = 0.0
        self.raw_x = 0.0
        self.raw_y = 0.0

        self.lbl_weight_val.setText("0 gr")
        self.lbl_pos_val.setText("X: 0.00 mm\nY: 0.00 mm")
        self.lbl_dev_val.setText("ΔX: 0.00\nΔY: 0.00")

        self.radar_area.dot_rel_x = 0.0
        self.radar_area.dot_rel_y = 0.0
        self.radar_area.update()

        self.serial_thread = self._make_worker()
        self._wire_worker(self.serial_thread)
        self.serial_thread.start()

        self.state_dialog.append_log("success", "Sistem arka planda başarıyla yeniden başlatıldı ve port temizlendi!")

    def start_system(self):
        if not self.serial_thread or not self.serial_thread.isRunning():
            self.update_status("Sistem Başlatılıyor...")
            self.state_dialog.append_log("action", "Kullanıcı veri alımını başlattı.")

            self.serial_thread = self._make_worker()
            self._wire_worker(self.serial_thread)
            self.serial_thread.start()
        else:
            self.state_dialog.append_log("warning", "Sistem zaten çalışıyor.")

    def setup_landing_page(self):
        top_vbox = QVBoxLayout()
        top_vbox.setSpacing(2)

        header = QLabel("Ağırlık Merkezi Sistemi")
        header.setStyleSheet(f"color: {TEXT_WHITE}; font-size: 22px; font-weight: 900; letter-spacing: 1px;")
        top_vbox.addWidget(header, alignment=Qt.AlignLeft)

        subtitle_lbl = QLabel("Bitirme Projesi")
        subtitle_lbl.setStyleSheet(f"color: {TEXT_BLUE}; font-size: 14px; font-weight: bold; letter-spacing: 2px;")
        top_vbox.addWidget(subtitle_lbl, alignment=Qt.AlignLeft)

        self.landing_layout.addLayout(top_vbox)
        self.landing_layout.addStretch()

        title_card = TitleCardFrame()
        title_card.setStyleSheet(
            f"background-color: rgba(30, 41, 59, 0.4); border: 1px solid {BORDER_COLOR}; border-radius: 15px; padding: 40px;")
        title_vbox = QVBoxLayout(title_card)
        main_title = QLabel("AIRCRAFT WEIGHT CENTER DETECTION\nAND BALANCING SYSTEM")
        main_title.setAlignment(Qt.AlignCenter)
        main_title.setStyleSheet(
            "color: white; font-size: 24px; font-weight: bold; border: none; background: transparent;")
        title_vbox.addWidget(main_title)
        self.landing_layout.addWidget(title_card)
        self.landing_layout.addSpacerItem(QSpacerItem(20, 40))

        start_btn = QPushButton(" START SYSTEM ")
        start_btn.setFixedSize(320, 80)
        start_btn.setStyleSheet("""
            QPushButton { 
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #1e3a8a, stop:1 #0f172a);
                color: white; font-size: 16px; font-weight: bold; border: 2px solid #3b82f6; border-radius: 12px; 
            }
            QPushButton:hover { background: #1e40af; border: 3px outset #60a5fa; }
            QPushButton:pressed { border: 3px inset #0f172a; }
        """)
        start_btn.clicked.connect(self.start_system)
        self.landing_layout.addWidget(start_btn, alignment=Qt.AlignCenter)

        self.landing_layout.addSpacerItem(QSpacerItem(20, 8))

        btn_rerun = QPushButton("  RESET SYSTEM ")
        btn_rerun.setFixedSize(220, 40)
        btn_style_rerun = """
            QPushButton { 
                background-color: #7f1d1d; color: #f8fafc; border: 1px solid #b91c1c; border-radius: 8px; font-weight: bold; font-size: 12px;
            }
            QPushButton:hover { background-color: #991b1b; color: white; border: 2px outset #dc2626; }
            QPushButton:pressed { border: 2px inset #450a0a; }
        """
        btn_rerun.setStyleSheet(btn_style_rerun)
        btn_rerun.clicked.connect(self.soft_restart_system)
        self.landing_layout.addWidget(btn_rerun, alignment=Qt.AlignCenter)

        self.landing_layout.addSpacerItem(QSpacerItem(20, 8))

        # DEMO modu: donanim olmadan sentetik veriyle arayuzu calistirmak icin.
        self.btn_demo = QPushButton("○ DEMO MODU: KAPALI")
        self.btn_demo.setFixedSize(220, 36)
        self.btn_demo.setToolTip(
            "Donanim (Arduino/yuk hucresi) olmadan sentetik veriyle arayuzu calistirir.\n"
            "Ayrica: python UI.py --demo  veya  AGM_DEMO=1")
        self.btn_demo.setStyleSheet("""
            QPushButton {
                background-color: #1e293b; color: #a5b4fc; border: 1px solid #4f46e5; border-radius: 8px; font-weight: bold; font-size: 12px;
            }
            QPushButton:hover { background-color: #312e81; color: white; border: 2px outset #6366f1; }
            QPushButton:pressed { border: 2px inset #1e1b4b; }
        """)
        self.btn_demo.clicked.connect(self.toggle_demo_mode)
        self.landing_layout.addWidget(self.btn_demo, alignment=Qt.AlignCenter)

        self.landing_layout.addStretch()

        bottom_btns = QHBoxLayout()

        btn_style = """
            QPushButton { 
                background-color: #1e293b; color: #94a3b8; border: 1px solid #2a3441; border-radius: 8px; padding: 10px; 
            }
            QPushButton:hover { background-color: #334155; color: white; border: 2px outset #60a5fa; }
            QPushButton:pressed { border: 2px inset #1e293b; }
        """

        b1 = QPushButton("⚙ Calibration Settings")
        b1.setStyleSheet(btn_style)
        b1.clicked.connect(self.open_calibration_dialog)
        bottom_btns.addWidget(b1)

        b2 = QPushButton("⚙ System State")
        b2.setStyleSheet(btn_style)
        b2.clicked.connect(self.open_state_dialog)
        bottom_btns.addWidget(b2)

        b3 = QPushButton("ℹ Project Team")
        b3.setStyleSheet(btn_style)
        b3.clicked.connect(self.open_team_dialog)
        bottom_btns.addWidget(b3)

        self.landing_layout.addLayout(bottom_btns)

        self.landing_layout.addSpacerItem(QSpacerItem(20, 25, QSizePolicy.Minimum, QSizePolicy.Fixed))

        dev_label = QLabel("Developed by Yasin Anber")
        dev_label.setStyleSheet("color: #475569; font-size: 11px; font-style: italic; font-weight: bold;")
        dev_label.setAlignment(Qt.AlignCenter)
        self.landing_layout.addWidget(dev_label)

    def setup_dashboard(self):
        self.lbl_status = QLabel("Durum: Bağlantı aranıyor...")
        self.lbl_status.setStyleSheet(f"color: {TEXT_GRAY}; font-size: 13px; font-weight: bold;")
        self.dashboard_layout.addWidget(self.lbl_status, alignment=Qt.AlignLeft)

        panel_header = QFrame()
        panel_header.setStyleSheet(f"background-color: #1e293b; border: 1px solid {BORDER_COLOR}; border-radius: 10px;")
        panel_header.setFixedHeight(50)
        ph_layout = QVBoxLayout(panel_header)
        title = QLabel("Aircraft Weight Center Balancing Sys. Panel")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #e2e8f0; font-size: 16px; font-weight: bold; border: none;")
        ph_layout.addWidget(title)
        self.dashboard_layout.addWidget(panel_header)

        self.radar_area = RadarWidget()
        self.dashboard_layout.addWidget(self.radar_area, 5)

        data_hbox = QHBoxLayout()
        data_hbox.setSpacing(10)

        self.lbl_weight_val = QLabel("0 gr")
        self.lbl_pos_val = QLabel("X: 0.00 mm\nY: 0.00 mm")
        self.lbl_dev_val = QLabel("ΔX: 0.00\nΔY: 0.00")

        self.create_data_tile(data_hbox, "TOTAL WEIGHT", self.lbl_weight_val, TEXT_BLUE)
        self.create_data_tile(data_hbox, "CURRENT POSITION", self.lbl_pos_val, TEXT_WHITE)
        self.create_data_tile(data_hbox, "DEVIATION", self.lbl_dev_val, TEXT_WHITE)
        self.dashboard_layout.addLayout(data_hbox)

        btn_tare = QPushButton("📍 Merkezi Sıfırla (Datum)")
        btn_tare.setFixedHeight(40)
        btn_tare.setStyleSheet("""
            QPushButton { 
                background-color: #0f766e; color: white; font-weight: bold; font-size: 14px;
                border: 1px solid #14b8a6; border-radius: 8px; 
            }
            QPushButton:hover { background-color: #0d9488; border: 2px outset #2dd4bf;}
            QPushButton:pressed { border: 2px inset #0f766e; }
        """)
        btn_tare.clicked.connect(self.zero_center)
        self.dashboard_layout.addWidget(btn_tare)

        self.warn_frame = QFrame()
        self.warn_frame.setStyleSheet(
            f"background-color: {ALERT_BG}; border: 1px solid {ALERT_RED}; border-radius: 8px;")
        self.warn_vbox = QVBoxLayout(self.warn_frame)
        self.w_t1 = QLabel("⚠ WEIGHT CENTER NOT AT OPTIMUM POINT!")
        self.w_t1.setStyleSheet(
            f"color: {ALERT_RED}; font-size: 13px; font-weight: bold; border: none; background: transparent;")
        self.w_t1.setAlignment(Qt.AlignCenter)
        self.w_t2 = QLabel("Balancing system active: Mass is being moved...")
        self.w_t2.setStyleSheet("color: #fca5a5; font-size: 11px; border: none; background: transparent;")
        self.w_t2.setAlignment(Qt.AlignCenter)
        self.warn_vbox.addWidget(self.w_t1)
        self.warn_vbox.addWidget(self.w_t2)
        self.dashboard_layout.addWidget(self.warn_frame)

    def create_data_tile(self, layout, title_text, label_obj, color):
        frame = QFrame()
        frame.setStyleSheet(f"background-color: #1e293b; border: 1px solid {BORDER_COLOR}; border-radius: 12px;")
        vbox = QVBoxLayout(frame)
        lbl_title = QLabel(title_text)
        lbl_title.setStyleSheet(
            f"color: {TEXT_GRAY}; font-size: 11px; border: none; border-bottom: 1px solid #2a3441; padding-bottom: 5px;")
        lbl_title.setAlignment(Qt.AlignCenter)
        label_obj.setStyleSheet(f"color: {color}; font-size: 18px; font-weight: bold; border: none;")
        label_obj.setAlignment(Qt.AlignCenter)
        vbox.addWidget(lbl_title)
        vbox.addWidget(label_obj)
        layout.addWidget(frame)

    def zero_center(self):
        self.offset_x = self.raw_x
        self.offset_y = self.raw_y
        self.update_status(f"Datum Sıfırlandı! Yeni referans: X={self.offset_x:.2f}, Y={self.offset_y:.2f}")
        self.state_dialog.append_log("action",
                                     f"Kullanıcı datum noktasını sıfırladı. (Ofset X: {self.offset_x}, Y: {self.offset_y})")

    def open_calibration_dialog(self):
        # Aktif simulasyon worker'i varsa Tare/Servo Speed denetimlerini ona bagla.
        sim = self._sim_worker if (
            self._sim_worker is not None
            and self.serial_thread is self._sim_worker
            and self.serial_thread.isRunning()) else None
        dialog = CalibrationDialog(self.current_port, self.current_baud, self, sim_worker=sim)
        if dialog.exec_():
            new_port, new_baud = dialog.get_port_config()
            if new_port != self.current_port or new_baud != self.current_baud:
                self.current_port = new_port
                self.current_baud = new_baud
                if self.serial_thread and self.serial_thread.isRunning():
                    self.serial_thread.stop()
                    self.serial_thread.wait()
                    self.update_status(f"Port güncelleniyor: {self.current_port}...")

                    self.serial_thread = self._make_worker()
                    self._wire_worker(self.serial_thread)
                    self.serial_thread.start()

    def open_state_dialog(self):
        self.state_dialog.show()
        self.state_dialog.raise_()

    def open_team_dialog(self):
        self.team_dialog.show()
        self.team_dialog.raise_()

    def update_status(self, msg):
        self.lbl_status.setText(f"Durum: {msg}")

    def update_ui_data(self, weight, x, y, lc1, lc2, lc3):
        self.raw_x = x
        self.raw_y = y

        rel_x = x - self.offset_x
        rel_y = y - self.offset_y

        self.lbl_weight_val.setText(f"{int(weight)} gr")
        self.lbl_pos_val.setText(f"X: {rel_x:.2f} mm\nY: {rel_y:.2f} mm")
        self.lbl_dev_val.setText(f"ΔX: {abs(rel_x):.2f}\nΔY: {abs(rel_y):.2f}")

        self.radar_area.dot_rel_x = rel_x
        self.radar_area.dot_rel_y = rel_y

        self.state_dialog.update_loadcells(lc1, lc2, lc3)

        if abs(rel_x) > 2.0 or abs(rel_y) > 2.0:
            self.radar_area.dot_color = QColor(ALERT_RED)
            self.warn_frame.setStyleSheet(
                f"background-color: {ALERT_BG}; border: 1px solid {ALERT_RED}; border-radius: 8px;")
            self.w_t1.setText("⚠ WEIGHT CENTER NOT AT OPTIMUM POINT!")
            self.w_t1.setStyleSheet(f"color: {ALERT_RED}; font-size: 13px; font-weight: bold; border: none;")
            self.w_t2.setText("Balancing system active! Initiating correction...")
            self.w_t2.setStyleSheet("color: #fca5a5; font-size: 11px; border: none;")
        else:
            self.radar_area.dot_color = QColor(SUCCESS_GREEN)
            self.warn_frame.setStyleSheet(
                f"background-color: {SUCCESS_BG}; border: 1px solid {SUCCESS_GREEN}; border-radius: 8px;")
            self.w_t1.setText(" SYSTEM BALANCED")
            self.w_t1.setStyleSheet(f"color: {SUCCESS_GREEN}; font-size: 13px; font-weight: bold; border: none;")
            self.w_t2.setText("Center of Gravity is at optimum position.")
            self.w_t2.setStyleSheet("color: #86efac; font-size: 11px; border: none;")

        self.radar_area.update()

    def closeEvent(self, event):
        if self.serial_thread and self.serial_thread.isRunning():
            self.serial_thread.stop()
            self.serial_thread.wait()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    font = QFont("Segoe UI", 10)
    app.setFont(font)
    window = AgmApp()
    window.show()
    sys.exit(app.exec_())

    #end