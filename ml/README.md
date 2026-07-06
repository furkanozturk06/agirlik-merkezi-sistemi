# ML — Fizik-Bilinçli Denge Modeli

Bu klasör, Ağırlık Merkezi Sistemi'nin yapay zekâ bileşenini içerir: hareketli bir
karşı-ağırlık ile uçağın ağırlık merkezini dinamik olarak dengelemek için tasarlanmış
özel bir derin öğrenme modeli. Amaç, derin öğrenme tahminleri ile gerçek dünyanın
mekanik kısıtları arasındaki boşluğu kapatmaktır.

## Genel Bakış

Standart sinir ağları matematiksel olarak en iyi çözümü bulmakta başarılıdır ancak
gerçek dünyadaki mekanik limitlerin farkında değildir. Bu modelde, uçağın ağırlık
merkezini korumak için hareketli karşı-ağırlığın gereken konumu tahmin edilir.

Temel mühendislik zorluğu: **ağırlığı iten vidalı mil motorunun fiziksel bir hız
limiti vardır.** Standart bir LSTM + Attention modeli, karşı-ağırlığın fiziksel olarak
imkânsız hızlarda (âdeta ışınlanarak) hareket etmesini isteyebilir. Bunu çözmek için
sıfırdan yazılmış özel bir **Fizik-Bilinçli Attention** mekanizması ve fizik-güdümlü
bir kayıp fonksiyonu kullanılır.

## Mimari

Model, 10 adımlık kayan pencere ile bir zaman-serisi tahmini yaklaşımı izler:

- **1D CNN (Gürültü Filtresi):** Anlık sensör gürültüsünü ve motor titreşimlerini ana
  ağa ulaşmadan önce yumuşatan öznitelik çıkarıcı.
- **LSTM (Bellek Modülü):** Temizlenmiş diziyi işleyerek uçağın yunuslama (pitch)
  eğilimini (momentum) öğrenir.
- **Fizik-Bilinçli Attention:** PyTorch'ta sıfırdan yazılmış özel katman. Standart
  ölçekli nokta-çarpım attention skorlarından dinamik bir "Fiziksel Ceza Matrisi"
  çıkarır. Matematiksel bir bağlantı, motorun hız limitini aşan bir hareket
  gerektiriyorsa, o bağlantının olasılığı sıfıra yakın düşürülür.
- **Hız-Limiti Kaybı (Speed-Limit Loss):** Modelin nihai tahmini mekanik hız sınırlarını
  ihlal ederse, geri yayılım sırasında modeli ağır şekilde cezalandıran özel kayıp
  fonksiyonu.

## Çalıştırma

```bash
pip install -r requirements.txt
python physics_informed_balancer.py
```

Betik; sentetik uçak-denge verisi üretir, iki modeli (standart vs fizik-bilinçli)
eğitir ve karşılaştırır, ardından tahminleri ve attention ağırlıklarını görselleştirir.

## Örnek Sonuç

80 epoch'luk bir çalıştırmada standart model daha düşük MSE elde eder fakat motorun
hız limitini çok sayıda kez ihlal eder; fizik-bilinçli model ise ihlalleri büyük
ölçüde azaltır (ör. 151 → 10) ve çok daha pürüzsüz, uygulanabilir karşı-ağırlık
hareketleri üretir.
