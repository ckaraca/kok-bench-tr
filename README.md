# KÖK Bench TR

[![Testler](https://github.com/ckaraca/kok-bench-tr/actions/workflows/test.yml/badge.svg)](https://github.com/ckaraca/kok-bench-tr/actions/workflows/test.yml)

Türkçe dil modellerini **aynı sorular üzerinde önce ve sonra** karşılaştırın. Her görev için iki doğruluk puanı, düzeltilen ve bozulan yanıt sayısı, yüzde puan farkı, eşleştirilmiş %95 güven aralığı ve Holm düzeltmeli p değeri alın. Makaleye aktarılabilecek bir Markdown tablosu da üretebilirsiniz.

[Şadi Evren Şeker'in Bilge değerlendirmesinde](https://www.youtube.com/watch?v=h-U4awOxzSc) adı geçen beş testi bağımsız olarak uyguladık. [Yöntem ve zaman damgaları](docs/yontem.md) hangi adımları doğrulayabildiğimizi, hangi seçimleri bizim yaptığımızı gösteriyor. Bu sürümde model doğruluk sonucu yoktur. Aşağıdaki tokenizer ölçümü iki gerçek tokenizer dosyasıyla yapıldı.

## Kapsam

| Komut için küme adı | Veri | Sayı | Ölçüm |
| --- | --- | ---: | --- |
| `arc` | ARC-Challenge-TR | 1.172 | Fen sorularında doğru etiket |
| `piqa` | PIQA-TR | 1.838 | İki seçenekli fiziksel muhakeme |
| `hellaswag` | HellaSwag-TR | 1.554 | Metnin doğru devamı |
| `gsm8k` | GSM8K-TR | 1.319 | Son satırda tam sayı |
| `tmmlu` | TurkishMMLU | 900 | Dokuz lise dersi, her birinde 100 soru |
| **`card`** | **İlk dört küme** | **5.883** | **Dört doğruluğun eşit ağırlıklı ortalaması** |
| **`all`** | **Beş küme** | **6.783** | **Dört testin ortalaması ve beş ayrı puan** |

Dış veri setleri ilk kullanımda kendi kaynaklarından indirilir. Her dosyanın revizyonu, boyutu ve SHA-256 özeti [kaynak listesinde](benchtr/sources.json) sabittir. [Atıf ve veri kullanım koşullarını](docs/veri.md) inceleyin. Değerlendirme sorularını eğitime, distilasyona, örnek seçimine veya tokenizer eğitimine katmayın.

## İlk kontrol

Python 3.11 veya üzeri yeterli. Klonlamadan sonraki beş Python komutu çevrimdışı çalışır.

```sh
git clone https://github.com/ckaraca/kok-bench-tr.git
cd kok-bench-tr
python3 -m unittest discover -s tests -v
python3 -m benchtr validate dev
python3 -m benchtr validate tools
python3 -m benchtr validate identity
python3 -m benchtr validate speed
```

```sh
python3 -m benchtr fetch all
python3 -m benchtr validate all
```

Beklenen toplam 6.783. Dönüştürülmüş veri özeti `2b9ef2c5e54cd9361efe1e1d00d49e2fa5f724504e869b26c4650c22a28ecd6f`. `--cache` ile varsayılan `.kok` dizinini değiştirebilirsiniz. Ortamınıza kurmak isterseniz `python3 -m pip install .` komutu `kok-bench` giriş noktasını da ekler.

## vLLM ile önce ve sonra

Örnek sunucu, erişim hakkınız olan özgün BF16 ağırlıklarla Linux/CUDA üzerinde çalışır. Sunucu paketlerini ayrı bir ortamda tutun. Önce GPU belleğini, model revizyonunu ve kurulu vLLM sürümünü doğrulayın. [Gemma 4 yapılandırması](https://docs.vllm.ai/projects/recipes/en/stable/Google/Gemma4.html) sürüme göre farklılık gösterebilir.

```sh
vllm serve google/gemma-4-12B-it \
  --revision 43c9d014b231474fa7212dbb48a762566c2b255d \
  --served-model-name once --dtype bfloat16 \
  --host 127.0.0.1 --port 8000
```

Ayrı bir terminalde çalıştırın. Örnekte istemci ve sunucu aynı makinede ve vLLM aynı Python ortamında bulunuyor. `dev` yalnızca altı özgün soru ile bağlantıyı ve yanıt biçimini sınar.

```sh
GPU="$(nvidia-smi --query-gpu=name --format=csv,noheader | paste -sd ',' -)"
ENGINE="vllm-$(python3 -c 'import vllm; print(vllm.__version__)')"
REV=43c9d014b231474fa7212dbb48a762566c2b255d
python3 -m benchtr run dev --model once --revision "$REV" \
  --hardware "$GPU" --engine "$ENGINE" --precision bf16 --format chat --out runs/kontrol
python3 -m benchtr run all --model once --revision "$REV" \
  --hardware "$GPU" --engine "$ENGINE" --precision bf16 --format chat --out runs/once
```

Aynı koşullarda ikinci modeli veya adaptörü `sonra` adıyla sunun. `ADAPTER_SHA` değişkenine değerlendirdiğiniz adaptörün sabit revizyonunu yazın. Taban ve adaptör revizyonlarını birlikte kaydedin.

```sh
python3 -m benchtr run all --model sonra --revision "$REV+${ADAPTER_SHA:?Adaptör revizyonu gerekli}" \
  --hardware "$GPU" --engine "$ENGINE" --precision bf16 --format chat --out runs/sonra
python3 -m benchtr compare runs/once runs/sonra > runs/karsilastirma.json
python3 -m benchtr compare runs/once runs/sonra --markdown > runs/tablo.md
```

- Temel modeller için `--format raw` kullanın. İki modelin de ham tamamlama biçiminde çalıştığı ayrı bir deney yapabilirsiniz. `raw` ve `chat` koşuları karşılaştırılamaz.
- İstemci yalnızca `127.0.0.1` adresine istek gönderir. Varsayılan port 8000. `--port` ile değişir. Kimlik bilgisi toplamaz. Model adı sunucunun döndürdüğü adla eşleşmelidir. Donanım, ağırlık revizyonu ve hassasiyet kullanıcı beyanıdır.
- `run arc --limit 10` gibi kısmi denemeler tek kümede çalışır. Eksik koşular karşılaştırılmaz. Çıktı dizini yeni olmalıdır. Sunucu hatasında ölçüm durur. Yarım kalan kayıtlar saklanır.
- Her koşu `manifest.json`, `predictions.jsonl` ve tamamlandığında `report.json` yazar. Yanıtlar test metnini tekrarlayabilir. Çıktılarınızı paylaşmadan önce inceleyin.

## Ek deneyler

| Küme | Boyut | Amaç |
| --- | ---: | --- |
| `tools` | 36 | Altı sektörde altı senaryo. İşlev seçimi, parametreler, sıralı ve paralel çağrılar, araçsız çözüm, netleştirme, hata yönetimi |
| `speed` | 30 | Bir ısınma isteğinden sonra seri ölçüm. Kelime/s, çıktı token/s, p50 ve p95 gecikme |
| `identity` | 100 | Aynı Türkçe soruda adların geçme sıklığı ve benzersiz yanıt sayısı |
| `wiki` | 280 aday | Seçilen Vikipedi revizyonları için insan incelemesinden geçmiş kendi soru ve yanıtlarınız gerekir |

Bunlar ayrı deneylerdir. `tools` yalnızca `chat` ile çalışır. Gemma 4 için sunucuya `--enable-auto-tool-choice --tool-call-parser gemma4` ekleyin ve kullandığınız sohbet şablonunun araç sonuçlarını desteklediğini doğrulayın. Simülatör yalnızca kurgusal kayıtlar okur. Modelin ürettiği hiçbir komutu yürütmez. [Puanlama ve ek deneyler](docs/yontem.md) bölümünde sınırlamalar açıklanıyor.

## İlk tokenizer ölçümü

Altı sektörden 30 özgün cümle, boşlukla ayrılan 236 kelime. Her cümleye özel token eklemeden, dolgulama ve kırpma kapalıyken ölçtük. İki tokenizer da metinleri kayıpsız geri üretti.

| Tokenizer | Token | Token / kelime | UTF-8 bayt / token |
| --- | ---: | ---: | ---: |
| Bilge-9B-base | 352 | 1,492 | 6,026 |
| Gemma 4 12B IT | 553 | 2,343 | 3,835 |

Bu örnekte Bilge, Gemma'ya göre %36,3 daha az token kullandı. Buradan başka metinler, model doğruluğu, yanıt hızı veya maliyet için aynı farkı bekleyemeyiz. [Ölçüm kaydı](docs/tokenizer.json) her satırın sayısını ve iki dosyanın doğrulanmış SHA-256 özetlerini içerir.

```sh
python3 -m pip install '.[tokenizer]'
python3 -m benchtr tokens /path/to/tokenizer.json
```

## Lisans

[Kod için Apache-2.0](LICENSE) ve [özgün test içeriği için CC BY 4.0](licenses/CC-BY-4.0.txt) geçerlidir. [Kapsam ve atıf](docs/veri.md) üçüncü taraf materyallerini ayırır. Bu bağımsız proje TÜBİTAK BİLGEM veya Şadi Evren Şeker adına yayımlanmamıştır.
