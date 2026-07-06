# Ağırlık Merkezi Sistemi Tanıtım Sitesi

Ağırlık Merkezi Sistemi ekibinin "Hava Aracı Ağırlık Merkezi Hesaplama ve Otomatik Dengeleme Sistemi" projesini tanıtan tek sayfalık web sitesi. Proje, bitirme projesi kapsamında yürütülmektedir. Site; projenin amacını, geliştirilen prototipi, ekibi, paydaşları ve süreç boyunca hazırlanan teknik belgeleri tek bir sayfada sunar.

## Özellikler

Site, aşağıdan yukarıya doğru sıralanan tek sayfalık bölümlerden oluşur:

- **Ana Sayfa (Hero):** Proje adı, sloganı ve program bilgisini gösteren tam ekran açılış alanı. Gömülü YouTube videosunu açıp kapatan bir buton içerir.
- **Destekleyen Kurumlar:** TED Üniversitesi logosunu gösteren şerit.
- **Proje Açıklaması:** Ağırlık merkezi (AGM) kontrolünün teknik detaylarını, loadcell ölçümü ve step motorlu otonom dengeleme yaklaşımını anlatan bölüm.
- **Teknolojiler:** Projede kullanılan temel teknolojileri (gömülü sistemler, arayüz, sensör ağları, motor kontrolü, 3D modelleme) listeleyen şerit.
- **Galeri:** Sistem prototipi, kullanıcı arayüzü ve GBYF yarışması görsellerini içeren kart düzeni.
- **Ekip:** Grup üyelerini ve rollerini gösteren kartlar.
- **Paydaşlar:** Koordinatör, danışman ve jüri üyelerini listeleyen bölüm.
- **Raporlar:** Süreç boyunca hazırlanan teknik raporların ve belgelerin indirilebildiği liste.

Ek olarak, sayfa kaydırıldığında görünümü değişen sabit bir navigasyon çubuğu ve bölümler arası yumuşak kaydırma (smooth scroll) bulunur.

## Teknolojiler

- **React** (Create React App altyapısı, react-scripts)
- **Tailwind CSS** (PostCSS ve Autoprefixer ile)
- **lucide-react** (arayüz ikonları)

## Kurulum ve Çalıştırma

Projenin çalıştırılabilmesi için Node.js ve npm kurulu olmalıdır.

Bağımlılıkları yükleyin:

```bash
npm install
```

Geliştirme sunucusunu başlatın (varsayılan olarak http://localhost:3000 adresinde açılır):

```bash
npm start
```

Üretim için optimize edilmiş derlemeyi oluşturun (çıktı `build/` klasörüne yazılır):

```bash
npm run build
```

## Proje Yapısı

```
website/
├── public/
│   ├── index.html          # HTML şablonu
│   ├── manifest.json
│   └── reports/            # İndirilebilir rapor ve belge dosyaları (.pdf, .docx, .xlsx)
├── src/
│   ├── App.js              # Tüm bölümleri içeren ana bileşen
│   ├── index.js            # Uygulama giriş noktası
│   ├── index.css           # Tailwind direktiflerinin bulunduğu stil dosyası
│   └── images/             # Sitede kullanılan görseller ve logolar
├── package.json
├── tailwind.config.js
└── postcss.config.js
```

Raporlar `src/App.js` içinde tanımlanır ve dosya yolları `public/reports/` altındaki belgelere işaret eder.

## Bilinen Sınırlamalar

- Tüm arayüz bölümleri tek bir dosyada (`src/App.js`) toplanmıştır; bileşenler ayrı dosyalara bölünmemiştir.
- Tarayıcı sekme başlığı, varsayılan CRA değeri olan "React App" olarak kalmıştır. İstenirse `public/index.html` dosyasındaki `<title>` etiketi güncellenebilir.
