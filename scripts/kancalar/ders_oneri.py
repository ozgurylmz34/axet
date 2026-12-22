"""response.before — mesajla ilgili en çok 3 ekip/proje hafızası kaydını yoluyla önerir; aynı kaydı oturumda bir kez.

Arama `skills/recall/scripts/recall.py`nindir (aynı puan, aynı eşik); burada ikinci bir arama yoktur. Yalnız ekip ve proje
hafızası alınır; kural, skill ve belge sonuçları zaten modelin gördüğü yerlerdedir. Mesaj en az 3 ayırt edici sözcük
taşımıyorsa susar: tek sözcüklü eşleşme öneri değil gürültüdür.
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _ortak import KLON, bir_kez, calistir  # noqa: E402

EN_COK = 3
ASGARI_TERIM = 3
AZAMI_MESAJ = 1500  # yapıştırılan uzun metinde her sözcük bir şeyle eşleşir; istek cümlesi baştadır
TURLER = ("ekip hafızası", "proje hafızası")


def ara(mesaj, cwd):
    sys.path.insert(0, str(KLON / "skills" / "recall" / "scripts"))
    import recall
    eski_argv, eski_cikti = sys.argv, sys.stdout
    sys.argv = ["recall", mesaj, "--json", "--top", "10", "--project-dir", str(cwd)]
    sys.stdout = tampon = io.StringIO()
    try:
        recall.main()
    except SystemExit:
        pass
    finally:
        sys.argv, sys.stdout = eski_argv, eski_cikti
    return json.loads(tampon.getvalue() or "{}")


def is_(yuk):
    mesaj = str(yuk.get("prompt") or "").strip()
    if not mesaj or mesaj.startswith(("%", "-")):
        return None
    s = ara(mesaj[:AZAMI_MESAJ], yuk.get("cwd") or os.getcwd())
    if s.get("terim_sayisi", 0) < ASGARI_TERIM:
        return None
    adaylar = [x for x in s.get("sonuc", []) if x["tur"] in TURLER][:EN_COK]
    secilen = [x for x in adaylar if bir_kez(yuk, "ders:" + str(x["yol"]))]
    if not secilen:
        return None
    satirlar = [f"- {x['baslik']}: {' '.join(str(x['oz']).split())[:160]} → {x['yol']}" for x in secilen]
    return {"context": "[aXet şablonu kancası: ders önerisi] Bu mesajla ilgili olabilecek kayıtlı dersler. İşe değiyorsa "
                       "dosyayı oku ve uygula; değmiyorsa yok say:\n" + "\n".join(satirlar)}


if __name__ == "__main__":
    calistir("ders_oneri", is_)
