"""compact.before — konuşma özetlenirken kaybolursa geri getirilemeyen bilgilerin özete girmesini ister.

`append_prompt` özet istemine eklenir. SAP projesinde yazma günlüğünün son kayıtları da verilir: yarım kalan işlem modelin
hatırladığından değil kapının kendi kaydından okunur.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _ortak import calistir, sap_projesi  # noqa: E402

METIN = """[aXet şablonu kancası: özet koruma] Özette şunları kaybetme (olmayanı yazma, emin olmadığını DOĞRULANMADI diye etiketle):
1. Yarım kalan işlem: hangi dosya ya da obje, hangi adımda kaldı; SAP işinde yazıldı mı, aktive edildi mi, transport ve kilit durumu.
2. Bu oturumda ölçülen sonuçlar: sayı + birim + kaynağı (komut ya da dosya:satır). Niteleyiciyi düşürme.
3. Kullanıcının kararları, onayları ve koyduğu sınırlar: aynen, kendi sözcükleriyle.
4. Değiştirilen dosyaların yolları ve değişikliği doğrulayan komut + sonucu.
5. Açık sorular; denenip çalışmayan yollar ve nedeni.
6. Aktif paket ya da iş; koşan alt ajan varsa ona verilen görev."""


def son_yazmalar(proje):
    dosya = proje / ".axet-code" / "sap-write-log.jsonl"
    if not dosya.is_file():
        return []
    with open(dosya, "rb") as f:
        f.seek(max(0, dosya.stat().st_size - 8192))
        satirlar = f.read().decode("utf-8", "replace").splitlines()
    out = []
    for s in satirlar[-5:]:
        try:
            k = json.loads(s)
        except ValueError:
            continue
        out.append(f"- {k.get('ts')} {k.get('tool')} {k.get('object_type') or ''} {k.get('object') or ''}: {k.get('result')}")
    return out


def is_(yuk):
    proje = sap_projesi(yuk.get("cwd"))
    yazmalar = son_yazmalar(proje) if proje else []
    ek = ("\nSAP yazma günlüğünün son kayıtları (bu oturumdan önceki de olabilir; zamanına bak):\n" + "\n".join(yazmalar)
          if yazmalar else "")
    return {"append_prompt": METIN + ek}


if __name__ == "__main__":
    calistir("ozet_koruma", is_)
