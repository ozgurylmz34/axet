---
name: ayni-kusur-ikinci-kez-yontemi-degistir
description: Düzeltme sonrası incelemede aynı kusur sınıfı ikinci kez çıkarsa yeni yama yazılmaz, yöntem değiştirilir
type: feedback
---

Bir güvenceyi (ör. "bu proxy yazma isteği iletmez") düzelten tur, incelemede aynı sınıftan ikinci kez delindiyse üçüncü
yamayı yazma. Sorun yamada değil yöntemdedir; yöntemi değiştir.

**Neden:** Ekip dersinde "gelen veriyi doğrula, sonra ilet" yöntemi üç incelemede üst üste delindi; her seferinde iki
ayrıştırıcı arasında yeni bir fark bulundu. Çare "ayrıştır ve kanonik biçimde yeniden kur" oldu ve sınıf kapandı. Kullanıcı
döngünün saatlerce sürmesinden şikâyet etti.
**Nasıl uygulanır:** İkinci delinmede kullanıcıya yöntem değişikliğini ve süre bütçesini söyle. Kalan bulgular yalnız güvenli
yöne düşüyorsa (gereksiz ret gibi) döngüyü bitir, onları açık kaleme yaz. Koruma koşulunu dolaylı bir işaretle değil,
korunan şeyin tanımıyla yaz. Yeniden incelemenin kapsamı: [[yeniden-inceleme-dar-kapsam]].
Önceki kayıt: bulundu [[yeniden-inceleme-dar-kapsam]] (incelemenin kapsamı) — bu kayıt yöntemin ne zaman değişeceğini ekler
Son-doğrulama: 2026-12-22 (ekip dersinden uyarlandı; aXet'te ayrıca ölçülmedi)
Applies-to: tüm projeler — koruma, filtre ve kapı düzeltmeleri
