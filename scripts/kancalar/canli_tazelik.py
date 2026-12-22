"""tool.execute.before (write, edit, multiedit) — SAP'de değiştiği KAYITLI olan objenin yerel kaynağını düzenletmez.

Tek ret koşulu: yazma aracı bu obje için `source_changed_since_pull` demiş ve obje o andan sonra yeniden çekilmemiş. Bu
durumda yerel dosya kesin bayattır; düzenleme boşa gider. Çekince ret kendiliğinden kalkar. Ağa çıkmaz: kaydı olmayan ya da
ölçülemeyen durumda susar (uyarıyı düzenleme sonrası kancası ekler); oturumun projesi dışındaki dosyada da susar (kayıt o
projenindir). Asıl denetim yazma kapısındadır ve değişmez.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _ortak import calistir  # noqa: E402
from _sap_dosya import cekme_komutu, dosyanin_projesi, durum, obje  # noqa: E402


def is_(yuk):
    girdi = (yuk.get("tool") or {}).get("input")
    dosya = (girdi if isinstance(girdi, dict) else {}).get("file_path") or ""
    ad, tipler = obje(dosya)
    proje = dosyanin_projesi(yuk.get("cwd"), dosya) if ad else None
    if proje is None:
        return None
    hal, tip = durum(ad, tipler, proje)
    if hal != "bayat":
        return None
    return {"decision": "block", "reason": (
        f"[aXet şablonu kancası: canlı tazelik] {ad} SAP'de son çekmeden sonra değişti (yazma aracı source_changed_since_pull "
        f"kaydetti); yerel dosya bayat. Önce canlıyı çek: {cekme_komutu(ad, tip)} — sonra değişikliğini çekilen "
        "kaynağın üzerine uygula ve kullanıcıya SAP'de başka bir değişiklik olduğunu söyle. Çekemiyorsan (bağlantı yok ya da "
        "obje SAP'de silinmiş) başka yoldan yazma, kullanıcıya sor; yerelde yine de düzenlemek isterse bu kancayı aXet'in "
        "Hooks ekranından kapatabilir (axet-sablon-canli-tazelik).")}


if __name__ == "__main__":
    calistir("canli_tazelik", is_)
