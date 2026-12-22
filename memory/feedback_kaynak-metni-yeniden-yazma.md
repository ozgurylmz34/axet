---
name: kaynak-metni-yeniden-yazma
description: Kaynak belgenin metni başka bir adıma ya da alt ajana aktarılırken model onu yeniden yazmaz; mekanik çıkarılır ve sayıyla karşılaştırılır
type: feedback
---

Bir belgenin (docx, pdf, xlsx) metni incelemeye ya da sonraki adıma aktarılacaksa betikle çıkarılır (`%sap-fs-ts-docs` kaynak
paketi, `scripts/pdf_metin.py`). Metni okuyup kendin yeniden yazma: sessizce kısalır.

**Neden:** Gerçek bir FS oturumunda ölçüldü: ana oturum kaynak metni inceleyici için kendisi yazdı. Kaynakta 21 test
senaryosu satırı vardı, dosyada 13 kaldı; bir başlık tamamen düştü. İnceleme düşen kısımları göremezdi ama "kaynakla
karşılaştırdım" diyecekti.
**Nasıl uygulanır:** Çıkarımdan sonra kaynakla en az bir sayıyı karşılaştır (başlık, tablo ya da test satırı sayısı);
"dosya yazıldı" kanıt değildir. İnceleyiciye özet değil ham metnin yolunu ver.
Önceki kayıt: yok (aranan: `memory/`, `skills-sap/sap-fs-ts-docs` — kısalt, yeniden yaz, mekanik)
Son-doğrulama: 2026-12-22 (ölçüm 2026-11-17)
Applies-to: belge karşılaştırmalı inceleme (FS, TS, KD) ve alt ajan brifingi
