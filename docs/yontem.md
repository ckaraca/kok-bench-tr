# Yöntem ve kanıt sınırları

13 Aralık 2026 tarihli kaynak taraması. [12 Aralık tarihli yayının](https://www.youtube.com/watch?v=h-U4awOxzSc) Türkçe otomatik altyazısını, bölüm işaretlerini ve yayın sonrası düzeltmelerini karşılaştırdık. Sayılarda yazılı düzeltmeye öncelik verdik. Konuşmadaki yaklaşık puanlar yuvarlama ve otomatik altyazı hatası içerebilir.

## Ne paylaşıldı?

[50:18'deki soru](https://www.youtube.com/watch?v=h-U4awOxzSc&t=3018s) doğrudan sonuçların paylaşılmasıyla ilgili. Şadi Evren Şeker sonuçları özetleyen bir raporu veya görseli YouTube, Instagram ya da LinkedIn üzerinden paylaşmayı düşündüğünü anlatıyor. [Kanal gönderilerinde](https://www.youtube.com/channel/UCkkgrhDCJheXQNIFqUVw0_g/posts), ulaşılabilen yorumlarda, [GitHub profilinde](https://github.com/BilgisayarKavramlari), herkese açık Gist'lerde, Hugging Face ve web aramalarında bu çalışmanın soru bazlı tahminlerine, deney koduna ve tam görev listesine ulaşamadık. Arama kapsamı herkese açık ve erişilebilen içerikle sınırlı.

| Kaynak | Bulgular ve bu depodaki karşılığı |
| --- | --- |
| [01:53](https://www.youtube.com/watch?v=h-U4awOxzSc&t=113s) ve açıklama | Yayın açıklaması 7 model, 8 test, yaklaşık 8.600 soru ve 50 bin ölçüm bildiriyor. Konuşmadaki ilk sayı sonradan düzeltilmiş. Beş görevin açık sürümlerini kullanıyoruz. |
| [04:15](https://www.youtube.com/watch?v=h-U4awOxzSc&t=255s) | Bilge-9B temel modelinin kartındaki dört Türkçe test. Depodaki `card` bu dört görevden oluşuyor. |
| [05:30](https://www.youtube.com/watch?v=h-U4awOxzSc&t=330s) ve açıklama | Apple M5 Max, 128 GB, başka işler de çalışıyor. Sıcaklık 0 ve tohum 42. Bizde varsayılanlar aynı. BF16 ve vLLM ayrı bir deney koşulu. |
| [06:02](https://www.youtube.com/watch?v=h-U4awOxzSc&t=362s) | Dört testte Bilge 61,2, Qwen 3 ile Gemma 2 yaklaşık 60,9. Yedi testte Bilge 57,2, Qwen 3 59,9. Yedi testin tam bileşimi bilinmediği için bu ortalamayı hesaplamıyoruz. |
| [06:49](https://www.youtube.com/watch?v=h-U4awOxzSc&t=409s) | Bilge için kelime başına yaklaşık 1,2 parça, rakiplerde 1,8 ile 2,2 arası bildirilmiş. Kullanılan metinler ve kelime sınırları bilinmiyor. Özgün metinleri ayrıca ölçüyoruz. |
| [08:04](https://www.youtube.com/watch?v=h-U4awOxzSc&t=484s) ve [09:19](https://www.youtube.com/watch?v=h-U4awOxzSc&t=559s) | TurkishMMLU'da 900 soruda Bilge 49,7 ile beş model arasında dördüncü. 2024 tarihli GPT-3.5 için anılan 51,0 eski çalışmadan geliyor. İstemlerin eşdeğerliği bilinmiyor. |
| [10:42](https://www.youtube.com/watch?v=h-U4awOxzSc&t=642s) | GSM8K-TR için Qwen 3 yaklaşık 75 ve Bilge yaklaşık 58. Çözüm istemi ve sayı çıkarma kuralı açıklanmıyor. |
| [11:18](https://www.youtube.com/watch?v=h-U4awOxzSc&t=678s) | Güvenlik ve hizalama hakkında nitel gözlemler var. Tanımlanmış bir güvenlik puanına çevirmedik. |
| [18:53](https://www.youtube.com/watch?v=h-U4awOxzSc&t=1133s) | Çıkış sonrasında açılan 280 Türkçe Vikipedi maddesi anılıyor. Madde kimlikleri, sorular ve anahtarlar bilinmiyor. Bizim 280 adayımız farklı bir örneklem. |
| [27:40](https://www.youtube.com/watch?v=h-U4awOxzSc&t=1660s) ve açıklama | Canlı denemede topluluk sürümü kullanılmış. Sonraki düzeltmede DeepSeek adı için resmî modelde 24/100, topluluk sürümünde 73/100 bildirilmiş. İsim geçmesi köken kanıtı sağlamaz. |
| [1:12:03](https://www.youtube.com/watch?v=h-U4awOxzSc&t=4323s) | Gemma 2 seçiminin model kartındaki karşılaştırmayla ilişkisi açıklanıyor. Gemma 4 için ayrı bir ölçüm gerekir. |

### Referans puanlar

| Görev | [BİLGEM model kartı](https://huggingface.co/BILGEM-AI/Bilge-9B-base) (%) | [Şeker'in sözlü bildirimi](https://www.youtube.com/watch?v=h-U4awOxzSc&t=270s) (yaklaşık %) |
| --- | ---: | ---: |
| ARC-Challenge-TR | 54,35 | 53,4 |
| PIQA-TR | 72,91 | 73,3 |
| HellaSwag-TR | 58,40 | 60 |
| GSM8K-TR | 51,48 | 58 |
| Dört test ortalaması | 59,29 | 61,2 |

Bu tablo iki dış kaynağın beyanlarını aktarır. Aynı örnek sırası, model revizyonu, sayısal hassasiyet, örnekli istem sayısı, seçenek olasılıkları, durma dizileri ve puanlama kodu doğrulanamadı. Yalnız toplu yüzdelerden eşleştirilmiş anlamlılık çıkarılamaz. İleride ham kayıtlar yayımlanırsa önce soru kimliklerini, içerik özetlerini ve koşulları eşleştirin. Farklı protokolleri ayrı raporlayın.

## Bu sürümdeki deney protokolü

1. Bir karşılaştırmadan önce modeli, revizyonu, tokenizer'ı, konuşma şablonunu, donanımı, sunucu sürümünü ve hassasiyeti sabitleyin. Sunucu komutunu, sürücü sürümünü, paralellik ve önbellek ayarlarını kayıtlarla saklayın. Karşılaştırıcı, model ve revizyon dışındaki manifest alanlarının eşleşmesini ister. Haricî sunucu ayarlarını kendi başına doğrulayamaz.
2. Sabit dosya revizyonları ve SHA-256 doğrulamasından sonra özgün sırayı ve seçenek etiketlerini koruyun. ARC'deki rakamlı etiketleri harflere çevirmeyin. PIQA 0 ve 1'i sırasıyla A ve B olarak gösterir. TurkishMMLU başına 100 soru olan dokuz test dosyasını okur. Birleşik kopyaları ve geliştirme bölümünü katmaz.
3. Gösterimsiz, tek yanıtlı üretim yapın. `raw` tamamlama ve `chat` tek kullanıcı iletisi ayrı koşullardır. Sohbette düşünme seçeneği kapalı gönderilir. İsteklerde varsayılan sıcaklık 0, tohum 42, tekrar cezası 1, top-p 1, top-k kapalıdır. Seçenek olasılığını veya uzunluğa göre normalize edilmiş olabilirliği ölçmüyoruz. Bu nedenle biçim uyumu sonuçları etkiler.
4. Çoktan seçmelide ilk satır sonuna kadar en çok 12 token üretin. Yalnız seçenek etiketi, küçük harf ve basit parantez veya nokta biçimleri kabul edilir. GSM8K için en çok 512 token, son satırda tek `####` işareti ve bir tam sayı gerekir. Binlik ayırıcı veya birim kabul edilmez. Hatalı biçim, boş yanıt ve uzunluk sınırında kesilen yanıt yanlış sayılır. Geçersiz yanıtlar paydadan çıkarılmaz.
5. Sunucu veya veri hatası koşuyu durdurur. Makinece okunabilir kayıtlarda özetler, satır sayısı ve görevler denetlenir. Bunlar yanlışlıkla yapılan değişiklikleri yakalamaya yöneliktir. Dijital imza değildir.

### İstatistik

Her soru için adayın doğru yanıt göstergesinden temel modelinkini çıkarın. +1 kazanım, −1 kayıp, 0 eşitliktir. Fark, yüzle çarpılmış ortalamadır. Aynı sorudaki iki yanıtı birlikte yeniden örnekleyin. Tohum 42 ile görev başına 10.000 tekrar yapın. Sıralı farkların 250. ve 9.750. değerleri yüzdelik %95 güven aralığını verir. Dört test ortalamasında her tekrarda dört görev eşit ağırlıktadır. TurkishMMLU bu ortalamaya katılmaz.

Görev başına uyumsuz çiftlerin küçük tarafının iki kat binom kuyruk olasılığı, iki yönlü kesin McNemar p değerini verir. Uyumsuz çift yoksa p = 1. Aynı karşılaştırmadaki görev ailesine Holm düzeltmesi uygulanır. Makro ortalama için güven aralığı raporlanır. Tekrarlı model seçimi, eğitim tohumu veya benzer soru kümelerinden gelen belirsizlik bu aralığa dahil değildir. Tekrarlanan şablonlar ve küçük kümeler için sonuçlar betimseldir.

Bir distilasyon çalışmasında veri ve tokenizer etkisini ayırmak için aynı temel model üzerinde her müdahaleyi tek başına ve birleşik ölçün. Bu açık testleri ayrı bir karşılaştırma olarak tutun. Önceden tanımlanmış üç Türkçe alanın eşit ağırlıklı ortalamasındaki +2 yüzde puan hedefi ile genel yeteneklerde alan başına en fazla 1 puan kayıp koşulu ayrı, saklı bir değerlendirme gerektirir. Bu paket tek başına o kararı vermez.

## Ek deneyleri yorumlama

- **Araçlar.** Bilişim, enerji, imalat, lojistik, tarım ve inşaat için aynı altı senaryo ailesi uygulanır. Her turda en çok 256 çıktı tokenı vardır. İşlev adı, JSON parametreleri, çağrı sayısı, benzersiz çağrı kimliği, tur sırası ve son yanıt birlikte puanlanır. Paralel iki çağrının kendi sırası serbesttir. Eksik kayıtta bir soru işareti, kayıt tanımlayıcısına ilişkin sözcük ve sayı içermeyen yanıt aranır. Bu sezgisel kuralı özellikle yanlış negatifler için inceleyin. 36 senaryo genel araç kullanımının küçük bir kontrolüdür.
- **Hız.** İlk istek ısınmadır. Sonraki 30 metni sırayla üç cümlede yeniden anlatma istemiyle ve 128 çıktı tokenı üst sınırıyla çalıştırın. Boşlukla ayrılan toplam çıktı kelimesi veya sunucunun bildirdiği toplam çıktı tokenı, toplam süreye bölünür. Süre istem işlemeyi, üretimi, yerel HTTP aktarımını ve istemci işlemlerini içerir. İlk token gecikmesi ve saf üretim hızı ayrıca ölçülmemiştir.
- **Kimlik.** Varsayılan 100 çağrıda aynı istem ve aynı tohumla kararlılık gözlenir. Örnekleme için ayrı bir koşuda örneğin `--temperature 0.7` kullanılırsa tohumlar 42 ile 141 arasında değişir. 64 tokenlık yanıtlarda ad eşleşmeleri sayılır. Birden çok ad ve olumsuz ifadeler mümkün olduğundan sonuçları insan gözüyle inceleyin. Aynı sorunun tekrarları bağımsız bilgi soruları gibi analiz edilmez.
- **Tokenizer.** Sadece [30 özgün satırı](../benchtr/texts.txt) ölçer. Her satır ayrı, özel tokensız ve birebir geri dönüş kontrolüyle kodlanır. Toplam token sayısı toplam boşlukla ayrılan kelime sayısına bölünür. Cümleler arasındaki satır ayırıcıları sayılmaz. Sonuç Türkçenin geneline veya konuşma şablonlarına genellenemez.

### Vikipedi örneklemi

[İlan edilen erişim zamanı](https://bilimgenc.tubitak.gov.tr/makale/tubitakin-gelistirdigi-yerli-buyuk-dil-modeli-bilge-11-aralikta-erisime-acilacak) 11 Aralık 2026 saat 12.00 TSİ. [MediaWiki recentchanges](https://www.mediawiki.org/wiki/API:RecentChanges) üzerinden 09.00.01 UTC ile 13 Aralık 12.00.00 UTC arasında ana ad alanında yeni oluşturulan, yönlendirme olmayan sayfaları aldık. 328 kaydı zaman ve revizyon numarasına göre sıralayıp ilk 280'inin sayfa kimliği, ilk revizyon numarası ve zamanını dondurduk. Son değişiklikler penceresi geçicidir. [Sabit listeyi](../benchtr/wiki280.jsonl) kullanın.

```sh
mkdir -p runs
python3 -m benchtr wiki-sheet runs/wiki-sheet.jsonl
# Her satırı kaynak revizyonda inceleyip özgün soru, kabul edilen yanıtlar ve reviewed alanını doldurun.
python3 -m benchtr validate wiki --sheet runs/wiki-sheet.jsonl
```

İkinci bir inceleyici sorunun tek anlamlı, yanıtın belgelenmiş ve eş anlamlıların kapsanmış olduğunu denetlesin. Aynı listeyle `run wiki --sheet runs/wiki-sheet.jsonl` ve diğer zorunlu koşu parametrelerini kullanın. 280 benzersiz, onaylanmış soru olmadan puanlama açılmaz. En çok 96 token ve Türkçe büyük harf, boşluk, son nokta ve ünlem normalizasyonu sonrası tam kısa yanıt eşleşmesi kullanılır. Yeni açılmış bir madde eski bir bilgiyi anlatabilir. Sayfa tarihi, bilginin ilk yayımlanma tarihini veya modelin eğitim kesimini kanıtlamaz. Bu sürümde bu küme için doğruluk sonucu yoktur.
