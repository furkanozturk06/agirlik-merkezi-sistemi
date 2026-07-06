# Ağırlık Merkezi (AGM) Tespit Sistemi

Hava aracı maketinin ağırlık merkezini (Center of Gravity - CG) ölçen ve
gerçek zamanlı olarak görselleştiren bir sistemdir. Üç adet yük hücresinden
alınan kuvvet verileri Arduino üzerinde moment hesabına dönüştürülür, seri
port aracılığıyla PyQt5 tabanlı yer istasyonuna aktarılır ve radar benzeri bir
ekranda ağırlık merkezinin konumu gösterilir.

## Donanım

- Arduino uyumlu bir mikrodenetleyici kartı
- 3 adet yük hücresi (load cell), maketin üç ayağına yerleştirilir:
  - Sağ ayak
  - Sol ayak
  - Ön ayak
- 3 adet HX711 24-bit yük hücresi ADC/amplifikatör modülü
- Yük hücrelerinin sabitlendiği, geometrisi bilinen bir taşıyıcı platform

Yük hücrelerinin platform merkezine olan uzaklığı ve açısal yerleşimi, CG
hesabının doğruluğu açısından kritiktir ve Arduino kodundaki geometrik
parametreler bu yerleşime göre ayarlanmalıdır.

## Yazılım

Proje iki bileşenden oluşur:

- **Arduino donanım yazılımı** (`Arduino Code/agm_jan29a.ino`): HX711
  modüllerinden ağırlık okur, düşük geçiren filtre (LPF) ile gürültüyü azaltır,
  moment yöntemiyle toplam ağırlık ve ağırlık merkezini (X_CG, Y_CG) hesaplar
  ve sonucu seri porta yazar. Ayrıca **otomatik dengeleme kontrol döngüsü**
  içerir: CG hatasına (X_CG/Y_CG) göre iki eksende bir karşı-ağırlığı step
  motorlarla hareket ettirir (oransal + ölü-bant kontrol, hız ve seyahat
  sınırlı). Karşı-ağırlık hatanın tersi yönde sürülerek CG sıfıra doğru çekilir.
  Kullanılan kütüphaneler: `HX711` ve `Filters`.
- **Python yer istasyonu** (`CG_dashboard/UI.py`): PyQt5 ile geliştirilmiş
  masaüstü arayüzü. `pyserial` ile seri porttan gelen veriyi ayrı bir iş
  parçacığında (thread) okur, düzenli ifade (regex) ile ayrıştırır ve ağırlık
  merkezini radar ekranında, sapma/denge durumunu ise bilgi panellerinde
  gösterir. Ayrıca donanımsız çalışabilen bir **simülasyon (DEMO) modu**
  içerir: `BalancerSim` sınıfı, Arduino ile aynı fizik ve kontrol mantığını
  Python'da modelleyerek karşı-ağırlık dinamiğiyle ölçülen CG'yi sıfıra doğru
  sürer ve bunu radar/panellerde canlı gösterir. Arayüzdeki **Servo / Ping /
  Tare** ve **Servo Speed** denetimleri bu simülasyon moduna gerçekten
  bağlıdır (aşağıya bakınız).

## Çalıştırma

### 1. Arduino tarafı

1. Arduino IDE üzerinden `HX711` ve `Filters` kütüphanelerini kurun.
2. `Arduino Code/agm_jan29a.ino` dosyasını açın.
3. Yük hücrelerinin pin bağlantılarını, kalibrasyon değerlerini ve geometrik
   parametreleri (`d` mesafesi ve koordinatlar) kendi kurulumunuza göre
   düzenleyin.
4. Kodu karta yükleyin. Kart 9600 baud hızında seri veri göndermeye başlar.

### 2. Python arayüzü

Gerekli paketleri kurun:

```
pip install PyQt5 pyserial
```

Uygulamayı `CG_dashboard` klasörü içinden çalıştırın (görsel dosyalarının
doğru yüklenmesi için):

```
python UI.py
```

### 3. Seri port ayarı

Arayüz varsayılan olarak `COM10` portunu ve 9600 baud hızını kullanır. Farklı
bir port kullanılıyorsa iki yöntemden biri izlenebilir:

- Uygulama içindeki **Calibration Settings** penceresinden port ve baud
  değerini seçmek.
- `UI.py` dosyasının başındaki `DEFAULT_PORT` ve `DEFAULT_BAUD` sabitlerini
  düzenlemek.

Bağlantı kurulduktan sonra **START SYSTEM** düğmesi ile veri alımı başlatılır.

### 4. Simülasyon (DEMO) modu — donanım gerekmez

Arduino ve yük hücreleri olmadan tüm arayüzü ve dengeleme davranışını
çalıştırmak için simülasyon modu kullanılır. Bu modda gerçek seri port yerine
`BalancerSim` fiziksel/kontrol modeli çalışır: bilinen bir CG bozucusu konur ve
karşı-ağırlık dinamiği CG'yi ölü-bant içine sürer. Açmak için:

- Arayüzde **DEMO MODU** düğmesine basıp ardından **START SYSTEM**, veya
- `python UI.py --demo`, veya
- `AGM_DEMO=1` ortam değişkeni.

Simülasyon çalışırken:

- **System State** penceresindeki **Test Servo X / Test Servo Y** düğmeleri
  ilgili eksene ek bir bozucu bindirir; kontrolcünün CG'yi yeniden dengeye
  getirişi radar ekranında canlı izlenir. **Ping Sensors** anlık yük hücresi
  okumalarını konsola yazar.
- **Calibration Settings** penceresindeki **Tare Scales** düğmesi simülasyonu
  sıfırdan-dengeli duruma getirir; **Servo Speed** kaydırıcısı karşı-ağırlığın
  sürüş hızını (mm/tick) gerçek zamanlı ayarlar.

(Gerçek seri port modunda bu denetimler pasiftir, çünkü fiziksel servo/step
donanımı bu depoda yoktur.)

### 5. Testler

Donanım gerektirmeyen birim testleri:

```
cd CG_dashboard
python -m unittest test_parse test_sim -v
```

`test_parse` seri satır ayrıştırmayı, `test_sim` ise dengeleme simülasyonunun
(yakınsama, ölü-bant, seyahat sınırı, karşı-ağırlık yönü, yük hücresi
tutarlılığı) doğruluğunu kontrol eder. Uçtan uca demo için:

```
python demo_run.py
```

## Seri Haberleşme Formatı

Arduino, her ölçüm döngüsünde tek satırlık ve anahtar kelimelerle etiketlenmiş
bir metin gönderir. Arayüz bu satırı anahtar kelimelere göre ayrıştırır. Örnek:

```
Agirlik: 152.3  X_CG: -0.45  Y_CG: 1.20  LC1: 50.1  LC2: 51.0  LC3: 51.2  CWX: -1.20  CWY: 0.80  SX: -7  SY: 5
```

Alanların anlamı:

- `Agirlik` : üç yük hücresinin toplam ağırlığı (gram)
- `X_CG`    : ağırlık merkezinin X koordinatı
- `Y_CG`    : ağırlık merkezinin Y koordinatı
- `LC1`     : ön yük hücresi ağırlığı
- `LC2`     : sol yük hücresi ağırlığı
- `LC3`     : sağ yük hücresi ağırlığı
- `CWX`     : karşı-ağırlığın X ekseni konumu (mm) — dengeleme telemetrisi
- `CWY`     : karşı-ağırlığın Y ekseni konumu (mm) — dengeleme telemetrisi
- `SX`      : bu döngüde X motoruna atılan işaretli adım sayısı
- `SY`      : bu döngüde Y motoruna atılan işaretli adım sayısı

`CWX/CWY/SX/SY` alanları dengeleme kontrol döngüsünün çıktısıdır. Arayüzün
mevcut ayrıştırıcısı `Agirlik/X_CG/Y_CG/LC1..LC3` alanlarını kullandığından bu
ek alanlar geriye dönük uyumluluğu bozmaz.

Toplam ağırlık belirli bir eşiğin altındayken sıfıra bölünmeyi önlemek için
CG değerleri 0 olarak gönderilir ve dengeleme motoru sürülmez.

## Yapay Zekâ Modeli (`ml/`)

`ml/` klasörü, dengeleme problemine alternatif bir **derin öğrenme** yaklaşımı
içerir: hareketli karşı-ağırlığın gereken konumunu tahmin eden, fizik-bilinçli bir
zaman-serisi modeli (`physics_informed_balancer.py`, PyTorch). Model; 1D CNN (gürültü
filtresi) + LSTM (bellek) + sıfırdan yazılmış bir **Fizik-Bilinçli Attention** katmanı
ve motorun hız limitini cezalandıran özel bir kayıp fonksiyonundan oluşur. Böylece
standart bir ağın isteyebileceği, fiziksel olarak imkânsız (ışınlanma benzeri)
karşı-ağırlık hareketleri engellenir.

Örnek bir çalıştırmada standart model daha düşük MSE elde etse de motorun hız
limitini çok kez ihlal eder (ör. 151 ihlal); fizik-bilinçli model ise ihlalleri
büyük ölçüde azaltır (ör. 10) ve çok daha pürüzsüz hareketler üretir.

> Not: Bu model şu an **sentetik uçak-denge verisiyle** eğitilir; gerçek yük hücresi
> ölçümleriyle beslenmesi ayrı bir entegrasyon adımıdır. Ayrıntılar ve çalıştırma
> için `ml/README.md` dosyasına bakınız.

## Tanıtım Sitesi (`website/`)

Projenin tanıtım/vitrin web sitesi `website/` klasöründe yer alır. React
(Create React App) ve Tailwind CSS ile geliştirilmiş tek sayfalık bir sitedir;
projenin amacını, çalışma prensibini (üç yük hücresiyle ağırlık ölçümü ve step
motorlarla otonom dengeleme), galeriyi, ekibi, paydaşları ve proje raporlarını
tanıtır. Bu site, bu depodaki ölçüm sistemiyle (Arduino + PyQt5 arayüzü) aynı
Ağırlık Merkezi Sistemi projesinin sunum katmanıdır.

Çalıştırmak için:

```
cd website
npm install
npm start
```

Üretim derlemesi için `npm run build` kullanılır. Ayrıntılar için
`website/README.md` dosyasına bakınız.

## Proje Yapısı

```
agirlik-merkezi-sistemi/
├── Arduino Code/
│   └── agm_jan29a.ino        Arduino donanım yazılımı (ölçüm, moment, seri çıktı)
├── CG_dashboard/
│   ├── UI.py                 PyQt5 yer istasyonu + BalancerSim dengeleme simülasyonu
│   ├── test_parse.py         Seri satır ayrıştırma birim testleri
│   ├── test_sim.py           Dengeleme simülasyonu birim testleri
│   ├── demo_run.py           Donanımsız uçtan uca simülasyon demosu
│   ├── chinook_top.png       Radar ekranı arka plan görseli
│   ├── helicopter.png        Arayüz görseli
│   ├── helicopter2.png       Arayüz görseli
│   ├── helicopter3.png       Arayüz görseli
│   └── icon.ico              Uygulama simgesi
├── ml/                       Fizik-bilinçli derin öğrenme denge modeli (PyTorch)
│   ├── physics_informed_balancer.py
│   ├── requirements.txt
│   └── README.md
├── website/                  Tanıtım web sitesi (React + Tailwind CSS)
│   ├── src/                  Site kaynak kodu (App.js)
│   ├── public/               Statik dosyalar ve proje raporları
│   └── package.json
└── README.md
```

## Dengeleme: Ne Var, Ne Yok (Dürüst Durum)

Bu depo hem **ölçüyor** hem de (simülasyonda) **dengeliyor**. Neyin gerçek
olduğu aşağıda açıkça belirtilmiştir:

**Gerçekten var olan ve doğrulanan:**

- **Kontrol mantığı (Arduino):** `agm_jan29a.ino` içinde CG hatasına göre iki
  eksende karşı-ağırlığı step motorlarla süren oransal + ölü-bant kontrol
  döngüsü yazılmıştır. Bu kod, Arduino/HX711/Filters API'leri mock'lanarak
  `g++` ile derlenmiş ve host tarafında bir fizik modeliyle kapalı-çevrimde
  koşturulmuştur: CG hatası (+4.5 cm, -3.0 cm) başlangıcından ölü-bant içine
  (±0.2 cm) yakınsamış, mock step motorlar gerçekten darbe almıştır.
- **Simülasyon (Python):** `BalancerSim`, Arduino ile aynı fizik/kontrol
  mantığını modelleyerek CG'yi sıfıra sürer. `test_sim.py` (7 test) yakınsama,
  ölü-bant, seyahat sınırı, karşı-ağırlık yönü ve yük hücresi tutarlılığını
  doğrular. Arayüzün Servo/Ping/Tare/Servo-Speed denetimleri bu modele bağlıdır.

**Fiziksel olarak henüz yok (dürüst sınır):**

- Bu depoda **fiziksel step motor / karşı-ağırlık mekanizması takılı değildir.**
  Kontrol döngüsü koda eklenmiş ve simülasyonda/derlemede doğrulanmıştır; ancak
  gerçek anlamda mekanik dengeleme için step motor sürücüleri (ör. A4988/DRV8825),
  vidalı mil/kızak, karşı-ağırlık ve doğru pin bağlantıları gerekir. `M_CW`,
  `MM_PER_STEP`, `TRAVEL_LIMIT_MM` gibi parametreler fiziksel düzeneğe göre
  ölçülüp güncellenmelidir.
- Simülasyondaki sayısal değerler (kütle, hız, kazanç) makul varsayılanlardır;
  gerçek donanımın davranışını birebir yansıtmaları için kalibrasyon gerekir.

## Diğer Bilinen Sınırlamalar

- Seri port varsayılanı (`COM10`) ve baud hızı kod içinde sabit tanımlıdır.
  Uygulama üzerinden değiştirilebilse de kalıcı bir yapılandırma dosyası
  yoktur.
- Yük hücresi kalibrasyon değerleri ve geometrik parametreler Arduino koduna
  gömülüdür; her fiziksel kurulum için elle güncellenmesi gerekir.
