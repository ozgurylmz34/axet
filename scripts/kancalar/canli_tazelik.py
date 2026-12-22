"""tool.execute.before (write, edit) — SAP'de değiştiği KAYITLI olan objenin yerel kaynağını düzenletmez.

Tek ret koşulu: yazma aracı bu obje için `source_changed_since_pull` demiş ve obje o andan sonra yeniden çekilmemiş. Bu
durumda yerel dosya kesin bayattır; düzenleme boşa gider. Çekince ret kendiliğinden kalkar. Ağa çıkmaz: kaydı olmayan ya da
ölçülemeyen durumda susar (uyarıyı düzenleme sonrası kancası ekler). Asıl denetim yazma kapısındadır ve değişmez.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _ortak import calistir, sap_projesi  # noqa: E402
from _sap_dosya import cekme_komutu, durum, obje  # noqa: E402


def is_(yuk):
    girdi = (yuk.get("tool") or {}).get("input")
    ad, tipler = obje((girdi if isinstance(girdi, dict) else {}).get("file_path") or "")
    proje = sap_projesi(yuk.get("cwd")) if ad else None
    if proje is None or durum(ad, tipler, proje) != "bayat":
        return None
    return {"decision": "block", "reason": (
        f"[aXet şablonu kancası: canlı tazelik] {ad} SAP'de son çekmeden sonra değişti (yazma aracı source_changed_since_pull "
        f"kaydetti); yerel dosya bayat. Önce canlıyı çek: {cekme_komutu(ad, tipler[0])} — sonra değişikliğini çekilen "
        "kaynağın üzerine uygula ve kullanıcıya SAP'de başka bir değişiklik olduğunu söyle.")}


if __name__ == "__main__":
    calistir("canli_tazelik", is_)
