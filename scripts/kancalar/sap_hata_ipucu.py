"""tool.execute.after (bash, call_mcp_tool) — başarısız SAP işleminin çıktısına bilinen hata maddesini ekler.

Eşleme `sapadt/hints.py`nindir (ikinci tablo yok). `sap_adt_cli.py` ipucunu yanıtında zaten verir; o çıktıda susulur. Kapsam:
şablonun diğer SAP betikleri ve yerel SAP bağlayıcısının (`abap_*`) çağrıları. Eşleşen madde yoksa susar.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _ortak import KLON, calistir, ek, sapadt_yolu, sap_projesi  # noqa: E402

_SAP_KOMUTU = re.compile(r"sap_adt|skills-sap[/\\]|/sap/bc/|/sap/opu/", re.I)
_CIKIS = re.compile(r"\bexit code:?\s+([1-9]\d*)", re.I)


def is_(yuk):
    arac = yuk.get("tool") or {}
    ad, cikti = str(arac.get("name") or ""), arac.get("output")
    if not isinstance(cikti, str) or "known_errors_hint" in cikti or sap_projesi(yuk.get("cwd")) is None:
        return None
    if not (arac.get("is_error") or _CIKIS.search(cikti)):   # hata iki ayrı biçimde gelir (ölçüldü 1.6.1)
        return None
    if ad != "bash" and "abap_" not in json.dumps(arac.get("input") or "") + ad:
        return None
    if ad == "bash" and not _SAP_KOMUTU.search(str((arac.get("input") or {}).get("command") or "")):
        return None
    sapadt_yolu()
    from sapadt import hints
    ipucu = hints.known_errors_hint(ad, None, ("", cikti[-12000:]), 1) or {}
    maddeler = [m for m in ipucu.get("refs", []) if m.get("matched")][:3]
    if not maddeler:
        return None
    return ek(yuk, "SAP hata ipucu", "Yeniden denemeden önce bilinen hata maddesini oku (desen eşleşmesi, teşhis değil):\n"
              + "\n".join(f"- {(KLON / m['path']).as_posix()} · {m['section']}: {m['why']}" for m in maddeler))


if __name__ == "__main__":
    calistir("sap_hata_ipucu", is_)
