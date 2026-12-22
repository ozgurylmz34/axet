"""Şablon kancalarının ortak kabuğu: yükü okur, sonucu motora yazar, iç hatayı yutup tanı kaydı bırakır.

Sözleşme: kanca işi DURDURMAZ. İç hata, okunamayan yük ya da eksik modül ⇒ çıkış 0, çıktı yok, `kanca-tani.log`'a bir satır.
Kayda yalnız zaman, kanca adı, hata türü ve kod satırı girer; mesaj metni, araç girdisi ve hata metni YAZILMAZ (sır taşıyabilir).
Yalnız standart kitaplık; ağ yok, uzun iş yok (motorun `timeout` alanı güvenilir kesmiyor: 3 sn verilen kanca 30 sn bekletti).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

KLON = Path(__file__).resolve().parents[2]
TANI_AZAMI = 64 * 1024
DURUM_OMRU = 7 * 86400


def veri_dizini() -> Path:
    """Kancaların kendi durum/tanı klasörü (aXet veri kökünün yanında; projeye yazılmaz)."""
    ozel = os.environ.get("AXET_KANCA_VERI")
    if ozel:
        return Path(ozel)
    kok = os.environ.get("AXET_CONFIG_DIR") or (
        os.path.join(os.environ["LOCALAPPDATA"], "axet-code") if os.environ.get("LOCALAPPDATA")
        else os.path.join(os.path.expanduser("~"), ".local", "share", "axet-code"))
    return Path(kok) / "sablon-kanca"


def tani(ad: str, exc: BaseException) -> None:
    try:
        tb, satir = exc.__traceback__, "?"
        while tb is not None:
            satir = f"{os.path.basename(tb.tb_frame.f_code.co_filename)}:{tb.tb_lineno}"
            tb = tb.tb_next
        d = veri_dizini()
        d.mkdir(parents=True, exist_ok=True)
        f = d / "kanca-tani.log"
        if f.exists() and f.stat().st_size > TANI_AZAMI:
            os.replace(f, d / "kanca-tani.onceki.log")
        with open(f, "a", encoding="utf-8") as h:
            h.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {ad} {type(exc).__name__} {satir}\n")
    except Exception:  # noqa: BLE001 — tanı yazılamıyorsa da iş durmaz
        pass


def _durum_dosyasi(yuk: dict) -> Path | None:
    sid = yuk.get("session_id")
    if not isinstance(sid, str) or not sid:
        if not yuk.get("cwd"):
            return None
        sid = f"{yuk['cwd']}|{time.strftime('%Y-%m-%d')}"   # araç yükünde oturum kimliği yok (ölçüldü 1.6.1): proje + gün
    return veri_dizini() / "oturum" / (hashlib.sha256(sid.encode()).hexdigest()[:20])


def sapadt_yolu() -> None:
    """`import sapadt` için yol (kapının kendi modülleri yeniden kullanılır; kopyası yok)."""
    sys.path.insert(0, str(KLON / "skills-sap" / "sap-adt-foundation" / "scripts"))


def bir_kez(yuk: dict, anahtar: str) -> bool:
    """Bu oturumda (araç kancasında: bu projede bugün) `anahtar` ilk kez mi görülüyor; görülürse işaretler. Her anahtar ayrı
    dosyadır: aynı anda koşan iki kanca birbirinin kaydını ezmez."""
    d = _durum_dosyasi(yuk)
    if d is None:
        return True
    if not d.exists():
        d.mkdir(parents=True, exist_ok=True)
        eski_durumlari_sil()
    try:
        with open(d / hashlib.sha256(anahtar.encode()).hexdigest()[:20], "x"):
            return True
    except FileExistsError:
        return False


def eski_durumlari_sil() -> None:
    """Günde en çok bir kez, 7 günden eski oturum işaretlerini siler (yalnız kendi `oturum/` klasörümüz). Silinemeyen klasör
    atlanır: temizlik, kancanın asıl işini susturmaz."""
    kok = veri_dizini() / "oturum"
    damga = kok / "son-temizlik"
    simdi = time.time()
    try:
        if not kok.is_dir() or (damga.exists() and simdi - damga.stat().st_mtime < 86400):
            return
        damga.write_text("", encoding="utf-8")
        klasorler = list(kok.iterdir())
    except OSError:
        return
    for d in klasorler:
        try:
            if d.is_dir() and not d.is_symlink() and simdi - d.stat().st_mtime > DURUM_OMRU:
                for f in d.iterdir():
                    f.unlink()
                d.rmdir()
        except OSError:
            continue


def sap_projesi(cwd: object) -> Path | None:
    """`cwd`den yukarı doğru ilk `sap-project.json` klasörü; yoksa None (SAP kancaları o zaman konuşmaz)."""
    if not isinstance(cwd, str) or not cwd:
        return None
    p = Path(cwd)
    for d in (p, *p.parents):
        if (d / "sap-project.json").is_file():
            return d
    return None


def ek(yuk: dict, kanca_id: str, metin: str) -> dict:
    """tool.execute.after cevabı. Motor `output`u çıktının TAMAMI sayar (ölçüldü 1.6.1): özgün çıktı aynen korunur, not sona
    etiketle eklenir. Özgün çıktı metin değilse hata verilir (kanca susar) — çıktı bozulmaz."""
    cikti = (yuk.get("tool") or {}).get("output")
    if not isinstance(cikti, str):
        raise TypeError("araç çıktısı metin değil")
    return {"output": f"{cikti}\n\n[aXet şablonu kancası: {kanca_id}] {metin}"}


def calistir(ad: str, is_, on_eleme: bytes | None = None) -> None:
    """`is_(yuk) -> dict | None`. `on_eleme`: bu bayt dizisi yükte yoksa JSON bile açılmaz (her araçta koşan kanca için)."""
    try:
        ham = sys.stdin.buffer.read()
        if on_eleme is not None and on_eleme not in ham:
            return
        yuk = json.loads(ham.decode("utf-8", "replace"))
        if not isinstance(yuk, dict):
            raise TypeError("yük nesne değil")
        sonuc = is_(yuk)
        if sonuc:
            sys.stdout.buffer.write(json.dumps(sonuc, ensure_ascii=False).encode("utf-8"))
            sys.stdout.buffer.flush()
    except Exception as exc:  # noqa: BLE001 — sözleşme: iç hata işi durdurmaz
        tani(ad, exc)
