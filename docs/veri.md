# Veri kaynakları ve atıf

## Bu depoyu kullanırken

Kod, yazılım testleri ve özgün dokümantasyon [Apache-2.0](../LICENSE) kapsamındadır. [Özgün örnekler](../benchtr/dev.jsonl), [ölçüm metinleri](../benchtr/texts.txt), üretilen özgün görev yönergeleri ve [araç senaryolarındaki](../benchtr/tooluse.py) soru, beklenen işlem ve yanıt içerikleri [CC BY 4.0](../licenses/CC-BY-4.0.txt) ile sunulur. Atıfta sürümü ve varsa değişiklikleri belirtin.

Önerilen atıf biçimi

> Cem Karaca (2026). [KÖK Bench TR, v0.1.0](https://github.com/ckaraca/kok-bench-tr). Özgün test içeriği [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Dış veri setlerinin lisans ve atıf koşulları kendi kaynaklarında geçerlidir. Depo bunları yeniden dağıtmaz. `fetch` komutu verileri doğrudan kaynaklarından yerel önbelleğe indirir. BİLGEM değerlendirme verilerinin eğitimde kullanılmamasını istiyor ve veri sızıntısını izlemeye yönelik işaretler sağlıyor. Bu kümeleri, türetilen yanıtları ve koşu kayıtlarını eğitim dizinlerinden ayrı tutun. Açık erişimden otomatik olarak yeniden dağıtım izni çıkarmayın.

## Sabitlenmiş dış kaynaklar

[Dosya listesi](../benchtr/sources.json) 13 dosyanın yolunu, bayt uzunluğunu ve SHA-256 değerini içerir. Tablodaki bağlantılar kullanılan revizyonlara gider.

| Sağlayıcı ve veri kümesi | Revizyon |
| --- | --- |
| [BILGEM-AI/ARC-Challenge-TR](https://huggingface.co/datasets/BILGEM-AI/ARC-Challenge-TR/tree/c861177dbfa6cdd98a84e8d3c5d9a4c939e0ed33) | `c861177dbfa6cdd98a84e8d3c5d9a4c939e0ed33` |
| [BILGEM-AI/GSM8K-TR](https://huggingface.co/datasets/BILGEM-AI/GSM8K-TR/tree/5d316a31833d36bbece7f4c44088230883835838) | `5d316a31833d36bbece7f4c44088230883835838` |
| [BILGEM-AI/Hellaswag-TR](https://huggingface.co/datasets/BILGEM-AI/Hellaswag-TR/tree/55e4ac26ba6c7cb40161a26a46b8ea170f79948c) | `55e4ac26ba6c7cb40161a26a46b8ea170f79948c` |
| [BILGEM-AI/PIQA-TR](https://huggingface.co/datasets/BILGEM-AI/PIQA-TR/tree/2f8e3fe25d25896cc090d14f33f06fb7fbbb08fa) | `2f8e3fe25d25896cc090d14f33f06fb7fbbb08fa` |
| [AYueksel/TurkishMMLU](https://huggingface.co/datasets/AYueksel/TurkishMMLU/tree/fcbe5bb19af2714186fdd5752671e0748efa0024) | `fcbe5bb19af2714186fdd5752671e0748efa0024` |

### Akademik dayanaklar

- ARC-Challenge-TR için BILGEM-AI ve [Clark vd. (2018), AI2 Reasoning Challenge](https://arxiv.org/abs/1803.05457).
- GSM8K-TR için BILGEM-AI ve [Cobbe vd. (2021), Training Verifiers to Solve Math Word Problems](https://arxiv.org/abs/2110.14168).
- HellaSwag-TR için BILGEM-AI ve [Zellers vd. (2019), HellaSwag](https://aclanthology.org/P19-1472/). Türkçe sürümün örnekleri Türkçe kaynaklardan oluşturuldu. İngilizce sürümle madde madde çeviri eşleştirmesi yapmayın.
- PIQA-TR için BILGEM-AI ve [Bisk vd. (2020), PIQA](https://arxiv.org/abs/1911.11641).
- TurkishMMLU için [Yüksel vd. (2024), TurkishMMLU](https://aclanthology.org/2024.findings-emnlp.413/) ve [yazarların resmî kodu](https://github.com/ArdaYueksel/TurkishMMLU). Bu pakette dokuz dersin yayımlanmış test dosyaları kullanılır. Makaledeki tüm istem biçimlerinin uygulandığını varsaymayın.

### İlave karşılaştırma kaynakları

Şu çalışmalar başka araştırmacılara aittir. Şadi Evren Şeker'in yayımladığı ölçüm dosyaları olarak kullanılamazlar. Kodları ve verileri bu pakete dahil edilmedi.

- [berkayvuran/turkish-base-llm-benchmark](https://github.com/berkayvuran/turkish-base-llm-benchmark) örnek bazlı yanıtlar ve seçeneklerin log olasılıklarını sunuyor. MLX ve 4 bit kullanımından dolayı BF16 koşularından ayrı değerlendirin.
- [Saoqw/bilge-9b-vs-qwen3-8b-tr-benchmark](https://github.com/Saoqw/bilge-9b-vs-qwen3-8b-tr-benchmark) 7.283 soru için toplu istatistikler ve analiz kodu sunuyor. Görev bileşimi farklı.
- [Şeker'in bağımsız yayını](https://www.youtube.com/watch?v=h-U4awOxzSc) için [zaman damgalı yöntem notlarına](yontem.md) bakın. Video ve transkript bu depoda bulunmuyor.

### Diğer kaynaklar

[Tokenizer ölçümleri](tokenizer.json) [Bilge-9B-base](https://huggingface.co/BILGEM-AI/Bilge-9B-base/tree/80a1afcddd45b33cebad7924d3233316d33dde88) ve [Gemma 4 12B IT](https://huggingface.co/google/gemma-4-12B-it/tree/43c9d014b231474fa7212dbb48a762566c2b255d) revizyonlarındaki dosya özetleriyle eşleşir. Tokenizer dosyaları ve model ağırlıkları dahil edilmedi.

[Vikipedi listesi](../benchtr/wiki280.jsonl) Türkçe Vikipedi katkıcılarının [MediaWiki API](https://tr.wikipedia.org/w/api.php) aracılığıyla sağladığı herkese açık sayfa numaraları, revizyon numaraları ve zamanları içerir. `wiki-sheet` her satır için ilgili tarihsel sürüme bağlantı üretir. İçerik kullanacak kişiler [Wikimedia kullanım koşullarını](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use) ve ilgili madde geçmişini incelemelidir.
