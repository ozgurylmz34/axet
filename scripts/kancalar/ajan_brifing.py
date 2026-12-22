"""tool.execute.after (agent) — alt ajana verilen brifingde temel ögeler yoksa sonuca kısa bir not ekler; ret yok.

Not sonuca eklenir, çünkü araçtan ÖNCE çalışan kanca modele metin iletemez (ölçüldü 1.6.1), yalnız reddedebilir. Ölçü sözcük
düzeyindedir ve bilerek gevşektir: en az iki öge eksikse konuşur.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _ortak import calistir, ek, sap_projesi  # noqa: E402

OGELER = (
    ("kapsam ve sınır (neye bakacak, neyi değiştirmeyecek)",
     r"kapsam|yaln[ıi]z|sadece|dokunma|de[ğg]i[şs]tirme|s[ıi]n[ıi]r|hari[çc]|\bonly\b|do not|don't|scope"),
    ("beklenen çıktı biçimi", r"rapor|[çc][ıi]kt[ıi]|d[öo]nd[üu]r|listele|[öo]zetle|tablo|bi[çc]im|report|return|output|format|summar"),
    ("kanıt kuralı (dosya:satır, komut çıktısı)", r"dosya yol|file paths?|kan[ıi]t|dosya:sat[ıi]r|sat[ıi]r no|do[ğg]rula|[öo]l[çc]|evidence|file:line|cite|verify"),
    ("iş türü (salt okur inceleme mi, yazma mı)",
     r"salt.?ok|yaln[ıi]z oku|incele|ara[şs]t[ıi]r|yaz(?:ma|acak|abilir)|d[üu]zenle|uygula|read.?only|review|investigate|implement|edit"
     r"|\bbul\b|\bara\b|\bfind\b|\bsearch\b"),
)
SAP = ("SAP yazma yasağı (alt ajan SAP'ye yazmaz)", r"sap'?(?:ye|ta|te)? yaz|yazma s[ıi]n[ıi]f|kesin yasak|salt.?ok|push|aktive")


def eksikler(brifing, sap):
    return [ad for ad, desen in (*OGELER, *((SAP,) if sap else ())) if not re.search(desen, brifing, re.I)]


def is_(yuk):
    girdi = (yuk.get("tool") or {}).get("input")
    brifing = girdi.get("prompt") if isinstance(girdi, dict) else None
    if not isinstance(brifing, str) or not brifing.strip():
        return None
    eksik = eksikler(brifing, sap_projesi(yuk.get("cwd")) is not None and re.search(r"\bsap\b|abap|\bcds\b", brifing, re.I))
    if len(eksik) < 2:
        return None
    return ek(yuk, "ajan brifingi", "Alt ajan konuşmayı görmez; verdiğin brifingde şunlar yoktu: " + "; ".join(eksik)
              + ". Sonucu buna göre değerlendir, gerekiyorsa tam brifingle yeniden çağır.")


if __name__ == "__main__":
    calistir("ajan_brifing", is_)
