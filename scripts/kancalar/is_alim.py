"""response.before — SAP projesinde geliştirme isteği gibi görünen mesajda iş alım sınıflamasını hatırlatır; oturumda bir kez.

Sınıflama YAPMAZ, yalnız hatırlatır. Eşleşme: istek bildiren eylem + geliştirme nesnesi (Türkçe harf katlamalı, eklere göre).
Soru, okuma, hata teşhisi ve belge işlerinde sessizdir. Kaçırdığı istekte skill açıklaması ve çekirdek kural yine geçerlidir.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _ortak import bir_kez, calistir, sap_projesi  # noqa: E402

_TR = str.maketrans("şŞğĞıİöÖüÜçÇâîû", "sSgGiIoOuUcCaiu")
# İstek bildiren ekler. Geçmiş zaman (ekledin, eklendi mi), edilgen geniş zaman (nasıl eklenir) ve isim (ekleme) YOKTUR.
_IST = (r"(?:y?[ei]n(?:iz)?|y?[iu]n(?:[iu]z)?|y?elim|y?alim|sene|sana|[aeiu]?r\s?m[iu]s[iu]n\w*|y?[ea]bilir\s?m[iu]\w*|"
        r"[ei]?[nl][ei]?bilir\s?mi\w*|m[ea]k\s+(?:ist|lazim|gerek)\w*|m[ea]miz\s+(?:gerek|lazim)\w*|"
        r"[iu]?[nl]?m[ea]s[iu]n?[iu]?\s+(?:gerek|lazim|ist)\w*|[iu]?[nl]?m[ea]li|[iu]?[nl]?s[iu]n|y?[ea]c[ea]g[iu]z|n?[ea]c[ea]k)?\b")
_EYLEM = re.compile(
    r"\b(?:ekle|cikar|kaldir|degistir|duzelt|guncelle|olustur|yarat|gelistir|getir|koy|yap|yaz|tasi|uyarla|cevir|genislet|"
    r"hazirla|kodla|bagla|goster|doldur|hesapla|degis|tasarla|iyilestir|hizlandir|sadelestir|bas|yazdir|(?:revize|ilave|dahil|entegre|iptal|adapte)\s+(?:et|ed))" + _IST
    + r"|\b(?:lazim|gerekiyor|istiyoruz|istiyor(?:um|lar)|\w+(?:il|ul|n)[ea]c[ea]k|isteniyor|istendi|ihtiyac(?:imiz)?|talep(?:\s+ed\w+)?|gorelim|gorunsun|"
      r"gel(?:me)?sin|olma?sin|olsun|calis(?:ma)?sin|cikma?sin|gorunmesin|revizyon\w*|rica\s+ed\w+)\b"
    # Listede olmayan fiiller: istek kipi (-elim/-alım, -sin, -ebilir misin). "-yorsun/-ersin" anlatımdır, alınmaz.
    r"|\b\w{2,}(?:elim|alim|[ea]bilir\s?m[iu]s[iu]n\w*)\b"
    r"|\b(?!(?:kesin|versin|servisin|adresin|prosesin|dersin)\b)\w{2,}(?<![aeiou]r)(?<![mrc][iu])s[iu]n\b|\bversin\b", re.I)
_NESNE = re.compile(
    r"\b(?:rapor|ekran|alan|kolon|sutun|tablo|program|cds|view|servis|odata|rap\b|bdef|fonksiyon|class\b|sinif|metot|metod|buton|"
    r"filtre|secim|mesaj|arayuz|alv|grid|form(?:u|a|d|l|\b)|adobe|cikti|domain|dtel|yapi|struct|badi|exit\b|enhancement|uygulama|fiori|ui5|"
    r"hesap|kontrol|yetki|toplam|varyant|job\b|idoc|proxy|entegrasyon|batch|bapi|include|gelistirme|ozellik|"
    r"kod(?:u|a|da)?\b|liste(?:de|ye|den|si\w*)\b|parametre|kural|validasyon|search\s?help|arama\s+yardimi|makro|amdp|determinasyon|excel)", re.I)
_YENI = re.compile(r"\b(?:fs|fonksiyonel\s+(?:sartname|spec\w*)|spec)\b[^.?!]{0,40}\b(?:geldi|ekte|hazir|gonder\w*|basla\w*)", re.I)
# Geliştirme olmayan işler ve sebebi bilinmeyen hatalar: cümlede bunlardan biri varsa susar.
_DISI = re.compile(
    r"\b(?:nasil|neden|niye|nicin|ne\s+demek|nerede|hangi|kac|kim)\b|\b(?:(?:acikla|anlat|ozetle|listele|goruntule|incele|arastir|"
    r"kontrol\s+et|test\s+e[dt]|bak|oku|bul)(?:y?[ei]n|y?elim|y?alim|[aeiu]?r\s?m[iu]s[iu]n)?\b|goster\s*$|incelemesi)|"
    r"\b(?:commit|push|pull\s+request|branch|readme|dokuman(?:i|ini|lari|larini)?|belge(?:yi|ye|si|sini)?|sunum\w*|slayt\w*|not\s+al|ozet\w*|is\s+liste\w*|"
    r"hafiza\w*|toplanti|(?:e-?posta|mail)\w*\s+(?:yaz|at|gonder)|cumle\w*)\b", re.I)
_KESIN = re.compile(r"\byeni\s+(?:bir\s+)?(?:rapor|program|ekran|uygulama|cds|servis|kolon|alan|tablo|class|sinif)\b", re.I)

METIN = (
    "[aXet şablonu kancası: iş alım] Bu mesaj bir SAP geliştirme isteğine benziyor. Öyleyse yazmaya başlamadan önce "
    "%sap-intake-triage uygula: kapsamı sınıfla (S0/S1/S2 + gerekçe), modülü belirle, canlı sistemi ve hafızayı araştır, "
    "kapsamla orantılı soru sor. Bu oturumdaki sonraki yeni istekler için de geçerlidir. İstek geliştirme değilse yok say.")


def istek_mi(mesaj):
    m = str(mesaj or "")[:4000].translate(_TR)
    if m.lstrip().startswith("%"):
        return False
    if _YENI.search(m):
        return True
    # Cümle cümle bakılır: "Rapor neden boş? Bir de kolon ekle" içinde ikinci cümle istektir.
    for c in re.split(r"[.?!;]+(?:\s+|$)|\n", m):
        if _NESNE.search(c) and _EYLEM.search(c) and not (_DISI.search(c) and not _KESIN.search(c)):
            return True
    return False


def is_(yuk):
    if not istek_mi(yuk.get("prompt")) or sap_projesi(yuk.get("cwd")) is None or not bir_kez(yuk, "is-alim"):
        return None
    return {"context": METIN}


if __name__ == "__main__":
    calistir("is_alim", is_)
