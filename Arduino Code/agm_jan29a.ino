#include <Filters.h>
#include "HX711.h"
#include <math.h>

// --- PIN TANIMLAMALARI ---
const int DOUT_1 = 2; const int SCK_1 = 3; // Sağ Ayak
const int DOUT_2 = 4; const int SCK_2 = 5; // Sol Ayak
const int DOUT_3 = 7; const int SCK_3 = 8; // Ön Ayak

// --- DENGELEME (STEP MOTOR) PIN TANIMLAMALARI ---
// Karsi-agirligi X ve Y eksenlerinde hareket ettiren iki step motor surucusu
// (ornek: A4988 / DRV8825). STEP darbesi ve DIR yon pini.
const int STEP_X = 9;  const int DIR_X = 10; // X ekseni karsi-agirlik motoru
const int STEP_Y = 11; const int DIR_Y = 12; // Y ekseni karsi-agirlik motoru
const int EN_MOT  = 13;                       // Motor surucu enable (LOW=aktif)

// --- GEOMETRİK AYARLAR (ÇOK ÖNEMLİ) ---
// d: ana daire merkezinden loadcell merkezine olan uzaklık (cm cinsinden ölçüp buraya yaz)
float d = 14.5;

// Sensör Koordinatları (Çizimdeki 150 derece açısına göre hesaplanmıştır)
// Ön Ayak (L3) Koordinatları (Tam Y ekseni üstü)
float X3 = 0.0;
float Y3 = d;

// Sağ Ayak (L1) Koordinatları (Sin150 = 0.5, Cos150 = -0.866)
float X1 = d * 0.7071;
float Y1 = d * -0.7071;

// Sol Ayak (L2) Koordinatları (Simetrik)
float X2 = -d * 0.7071;
float Y2 = d * -0.7071;

// --- DENGELEME KONTROL PARAMETRELERI ---
// Karsi-agirligin kutlesi (gram). Fiziksel duzenekte tartilip buraya yazilir.
// CG hatasini kapatmak icin gereken karsi-moment bu kutle uzerinden uretilir.
const float M_CW = 250.0;          // karsi-agirlik kutlesi (g)
// Karsi-agirligin eksen boyunca hareketini adima ceviren olcek.
// 1 tam tur = 200 adim, ornek 8mm hatveli vida => tur basi 8mm => 0.04 mm/adim.
const float MM_PER_STEP = 0.04;    // vida hatvesine gore mm/adim
// Olu bant: |CG hatasi| bu esigin altinda ise motoru hic kimildatma (titresim/av yok).
const float DEADBAND_CM = 0.20;    // cm cinsinden olu bant (~2 mm)
// Oransal kazanc: hata buyudukce dongu basina daha cok adim at (P kontrol).
const float KP_STEPS = 6.0;        // adim / cm (oransal kazanc)
const int   MAX_STEPS_PER_LOOP = 40; // dongu basina eksen basina azami adim (hiz siniri)
// Karsi-agirligin fiziksel hareket araligi (mm cinsinden, merkeze gore +/-).
const float TRAVEL_LIMIT_MM = 60.0;

// Karsi-agirligin guncel konumu (adim cinsinden, merkez = 0). Simulasyonda da
// izlenir; boylece surus mantigi telemetriyle dogrulanabilir.
long posX_steps = 0;
long posY_steps = 0;

// --- NESNE VE DEĞİŞKENLER ---
HX711 scale1; HX711 scale2; HX711 scale3;

// Filtreler
Filter::LPF<float> lpf1(0.05f); // Biraz daha hızlandırdım (CG tepkisi için)
Filter::LPF<float> lpf2(0.05f);
Filter::LPF<float> lpf3(0.05f);

// Kalibrasyon Değerlerin (En son belirlediklerimiz)
float cal_1 = 385.4;  // Sağ
float cal_2 = -400.8; // Sol
float cal_3 = 374.2;  // Ön

void setup() {
    Serial.begin(9600);
    Serial.println("Sistem Baslatiliyor...");
    Serial.println("Agirlik Merkezi (CG) Tespit + Dengeleme Modu");

    scale1.begin(DOUT_1, SCK_1); scale1.set_scale(cal_1);
    scale2.begin(DOUT_2, SCK_2); scale2.set_scale(cal_2);
    scale3.begin(DOUT_3, SCK_3); scale3.set_scale(cal_3);

    // Step motor surucu pinleri
    pinMode(STEP_X, OUTPUT); pinMode(DIR_X, OUTPUT);
    pinMode(STEP_Y, OUTPUT); pinMode(DIR_Y, OUTPUT);
    pinMode(EN_MOT, OUTPUT);
    digitalWrite(EN_MOT, LOW); // suruculeri etkinlestir (LOW=aktif)

    Serial.println("Dara aliniyor...");
    delay(1000);
    scale1.tare(); scale2.tare(); scale3.tare();

    Serial.println("--- SISTEM HAZIR ---");
}

// Tek bir eksende, isaretli 'steps' kadar adim ureten yardimci fonksiyon.
// DIR pinini isarete gore ayarlar, STEP pinine darbe dizisi gonderir ve
// karsi-agirligin adim-konumunu gunceller. Seyahat sinirini asmaz.
long driveAxis(int stepPin, int dirPin, long steps, long pos_steps) {
    if (steps == 0) return pos_steps;

    // Seyahat sinirini adima cevir ve konumu kliple (mekanik dayanak korumasi).
    long limit_steps = (long)(TRAVEL_LIMIT_MM / MM_PER_STEP);
    long target = pos_steps + steps;
    if (target >  limit_steps) { steps = limit_steps - pos_steps; }
    if (target < -limit_steps) { steps = -limit_steps - pos_steps; }
    if (steps == 0) return pos_steps;

    bool forward = (steps > 0);
    digitalWrite(dirPin, forward ? HIGH : LOW);
    long n = forward ? steps : -steps;
    for (long i = 0; i < n; i++) {
        digitalWrite(stepPin, HIGH);
        delayMicroseconds(400);          // adim darbesi genisligi
        digitalWrite(stepPin, LOW);
        delayMicroseconds(400);
    }
    return pos_steps + steps;
}

// CG hatasindan (cm) dongu basina atilacak isaretli adim sayisini uretir.
// Olu bant + oransal kontrol + hiz siniri. Karsi-agirlik CG'yi sifira surmek
// icin hatanin TERSI yonde surulur (hatayi kapatan karsi-moment olusur).
int computeAxisSteps(float cg_error_cm) {
    if (fabs(cg_error_cm) < DEADBAND_CM) return 0; // olu bant: hareket yok
    // Karsi-agirlik, CG'yi hatanin tersine iterek dengeler.
    float raw = -KP_STEPS * cg_error_cm;
    int steps = (int)lround(raw);
    if (steps >  MAX_STEPS_PER_LOOP) steps =  MAX_STEPS_PER_LOOP;
    if (steps < -MAX_STEPS_PER_LOOP) steps = -MAX_STEPS_PER_LOOP;
    return steps;
}

void loop() {
    static float prev_t = millis() / 1000.f;
    float curr_t = millis() / 1000.f;
    float dt = curr_t - prev_t;
    prev_t = curr_t;

    // 1. Ağırlıkları Oku ve Filtrele
    float w1 = lpf1.get(scale1.get_units(1), dt); // Sağ
    float w2 = lpf2.get(scale2.get_units(1), dt); // Sol
    float w3 = lpf3.get(scale3.get_units(1), dt); // Ön

    // Deadzone (Çok küçük değerleri yoksay)
    if (w1 > -1.0 && w1 < 1.0) w1 = 0.0;
    if (w2 > -1.0 && w2 < 1.0) w2 = 0.0;
    if (w3 > -1.0 && w3 < 1.0) w3 = 0.0;

    // 2. Toplam Ağırlık
    float totalWeight = w1 + w2 + w3;

    // 3. Ağırlık Merkezi (CG) Hesabı
    float X_cg = 0.0;
    float Y_cg = 0.0;

    // Eğer tepside kayda değer bir ağırlık yoksa CG hesaplama (Sıfıra bölünme hatası olmasın)
    if (totalWeight > 10.0) {
        float MomentX = (w1 * X1) + (w2 * X2) + (w3 * X3);
        float MomentY = (w1 * Y1) + (w2 * Y2) + (w3 * Y3);

        X_cg = MomentX / totalWeight;
        Y_cg = MomentY / totalWeight;
    }

    // 3b. --- OTOMATIK DENGELEME KONTROL DONGUSU ---
    // CG hatasina (X_cg, Y_cg) gore iki eksende karsi-agirligi hareket ettir.
    // Yeterli agirlik yoksa surme (gurultuye tepki verip motor yormasin).
    int stepsX = 0, stepsY = 0;
    if (totalWeight > 10.0) {
        stepsX = computeAxisSteps(X_cg); // hedef: X_cg -> 0
        stepsY = computeAxisSteps(Y_cg); // hedef: Y_cg -> 0
        posX_steps = driveAxis(STEP_X, DIR_X, stepsX, posX_steps);
        posY_steps = driveAxis(STEP_Y, DIR_Y, stepsY, posY_steps);
    }

    // 4. PYTHON ARAYÜZÜ İÇİN ÖZEL YAZDIRMA FORMATI
    // (Arayüz verileri bu anahtar kelimelere göre cımbızla çeker)
    Serial.print("Agirlik: "); Serial.print(totalWeight, 1);
    Serial.print("  X_CG: ");  Serial.print(X_cg, 2);
    Serial.print("  Y_CG: ");  Serial.print(Y_cg, 2);

    // Doğru Ayak Eşleşmeleri (UI etiketlerine göre):
    Serial.print("  LC1: "); Serial.print(w3, 1); // Python'daki LC1 (Front) -> Arduino w3 (Ön)
    Serial.print("  LC2: "); Serial.print(w2, 1); // Python'daki LC2 (Left)  -> Arduino w2 (Sol)
    Serial.print("  LC3: "); Serial.print(w1, 1); // Python'daki LC3 (Right)-> Arduino w1 (Sağ)

    // Dengeleme telemetrisi: karsi-agirlik konumlari (mm) ve bu dongude atilan adimlar.
    // Arayuz bu alanlari okuyup dengeleyici konumunu gosterebilir.
    Serial.print("  CWX: "); Serial.print(posX_steps * MM_PER_STEP, 2);
    Serial.print("  CWY: "); Serial.print(posY_steps * MM_PER_STEP, 2);
    Serial.print("  SX: ");  Serial.print(stepsX);
    Serial.print("  SY: ");  Serial.println(stepsY);

    delay(50);
}
