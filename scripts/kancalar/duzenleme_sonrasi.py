"""tool.execute.after (write, edit, multiedit) — yazılan dosyayı hızlı ve salt okur denetler; bulgu yoksa susar.

Genel: JSON/XML/Python ayrıştırılıyor mu, kodlama bozuk mu, birleştirme işareti kalmış mı. SAP projesinde: tek dosyaya bakan
ve milisaniyeler süren SAP denetimleri (yazma kapısının zincirindeki betikler, kopyası yok) + çekme kaydı yok uyarısı (obje
başına günde bir). Bu bir ön uyarıdır; yazma kapısı ve commit denetimi aynen koşar.
"""
import contextlib
import importlib
import io
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _ortak import KLON, bir_kez, calistir, ek, sap_projesi  # noqa: E402
from _sap_dosya import cekme_komutu, dosyanin_projesi, durum, obje  # noqa: E402

AZAMI_BOYUT = 2 * 1024 * 1024
YORUMLU_JSON = re.compile(r"(?:[tj]sconfig(?:\..+)?|\.?devcontainer)\.json$", re.I)   # yorum taşıyabilir: JSON sayılmaz
XML_KODLAMASI = re.compile(rb"\s*<\?xml[^>]*?encoding\s*=\s*[\"'](?!utf-?8[\"'])", re.I)
SAP_DENETIMLERI = {".abap": ("check_decimal_write_to", "check_amdp_comment_apostrophe", "check_method_param_type_c"),
                   ".bdef": ("check_bdef_backtick",)}
KAYIP = "metinde bozuk karakter (U+FFFD) var; kodlama kaybı olmuş"


def xml_bulgusu(ham):
    import xml.etree.ElementTree as et
    try:
        et.fromstring(ham)
    except et.ParseError as exc:
        return [f"XML ayrıştırılamıyor: {str(exc)[:200]}"]
    except (ValueError, LookupError):   # Python'un tanımadığı bildirilmiş kodlama: ölçülemedi, bulgu değil
        pass
    return []


def genel(yol, ham):
    if yol.suffix.lower() == ".xml" and (ham[:2] in (b"\xff\xfe", b"\xfe\xff") or XML_KODLAMASI.match(ham)):
        if b"\xef\xbf\xbd" in ham:   # UTF-8 sanılıp okunmuş ve geri yazılmış
            return [KAYIP]
        return xml_bulgusu(ham)   # kodlamasını kendisi bildiriyor; UTF-8 beklenmez
    try:
        metin = ham.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        return [f"dosya UTF-8 değil (bayt {exc.start}); Türkçe harfler bozulmuş olabilir"] if yol.suffix.lower() in (
            ".json", ".py", ".md", ".xml", ".js", ".ts", ".properties", ".abap", ".cds") else []
    out = []
    if "\ufffd" in metin:
        out.append(KAYIP)
    satirlar = metin.splitlines()
    isaret = [i for i, s in enumerate(satirlar, 1) if s.startswith(("<<<<<<< ", ">>>>>>> "))]
    if isaret:
        out.append(f"birleştirme çakışması işareti kalmış (satır {isaret[0]})")
    sonek = yol.suffix.lower()
    try:
        if sonek == ".json" and not YORUMLU_JSON.match(yol.name) and yol.parent.name != ".vscode":
            json.loads(metin) if metin.strip() else None
        elif sonek == ".xml":
            out += xml_bulgusu(ham)
        elif sonek == ".py":
            import ast
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")   # SyntaxWarning (ör. "\d") stderr'e düşmesin
                ast.parse(ham)
    except (ValueError, SyntaxError) as exc:
        out.append(f"{sonek[1:].upper()} ayrıştırılamıyor: {str(exc)[:200]}")
    return out


def sap(yol):
    kok = KLON / "skills-sap" / "sap-adt-foundation" / "scripts" / "sapadt" / "lib" / "validators"
    sys.path.insert(0, str(kok))
    out, eski_argv = [], sys.argv
    for ad in SAP_DENETIMLERI.get(yol.suffix.lower(), ()):
        # Aynı süreçte: üç ayrı Python başlatmak ölçülen süreyi 320 ms'ye çıkarıyordu.
        # İçe aktarma da yönlendirmenin içindedir: betikler yüklenirken gerçek stdout'u yeniden sarıp kapatıyor.
        tampon = io.StringIO()
        sys.argv = [ad, str(yol)]
        try:
            with contextlib.redirect_stdout(tampon):
                kod = importlib.import_module(ad).main()
        except SystemExit as exc:
            kod = exc.code
        finally:
            sys.argv = eski_argv
        if kod == 1:
            satirlar = [s for s in tampon.getvalue().splitlines() if s.startswith("[İHLAL]")]
            out += [s.replace("[İHLAL] ", "", 1).strip()[:300] for s in satirlar[:3]]
    return out


def is_(yuk):
    arac = yuk.get("tool") or {}
    girdi = arac.get("input")
    ham_yol = (girdi if isinstance(girdi, dict) else {}).get("file_path")
    if not ham_yol or arac.get("is_error"):
        return None
    yol = Path(str(yuk.get("cwd") or ".")) / str(ham_yol)
    if not yol.is_file() or yol.stat().st_size > AZAMI_BOYUT:
        return None
    bulgular = genel(yol, yol.read_bytes())
    proje = sap_projesi(yuk.get("cwd"))
    if proje is not None:
        bulgular += sap(yol)
        ad, tipler = obje(yol) if dosyanin_projesi(yuk.get("cwd"), ham_yol) else (None, ())
        if ad and durum(ad, tipler, proje)[0] in ("kayitsiz", "olculemedi") and bir_kez(yuk, f"cekme:{ad}"):
            bulgular.append(f"{ad} için canlıdan çekme kaydı yok. Obje SAP'de varsa düzenlemeyi canlı kaynağın üzerine yap: "
                            f"{cekme_komutu(ad, tipler[0])}. Yeni objeyse yok say.")
    if not bulgular:
        return None
    return ek(yuk, "düzenleme sonrası", f"{yol.name}:" + "".join(f"\n- {b}" for b in bulgular))


if __name__ == "__main__":
    calistir("duzenleme_sonrasi", is_)
