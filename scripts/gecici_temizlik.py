#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gecici_temizlik.py — proje `.tmp/` klasöründe biriken geçici iş dosyalarını LİSTELER; `--sil` ile yalnız SON
listelemenin planını uygular. Kaynak: ekip çekirdeğinin aynı adlı aracı, aXet izin modeline uyarlandı (Z259 C3).

ÇAĞRI (proje kökü = `--project-dir`, verilmezse bulunulan dizin):
  python "<AXET_HOME>/scripts/gecici_temizlik.py" [--project-dir DİZİN] [--gun N] [--json | --ozet] [--plan-yok]
      LİSTELE (varsayılan) — hiçbir şey silmez. Sonda plan dosyası yazar: `.tmp/gecici-temizlik-plan.json`
      (aday yolları + boyut + en-yeni-mtime + zaman). `--plan-yok`: plan yazılmaz (`--sil` bu koşudan plan bulamaz).
  python "<AXET_HOME>/scripts/gecici_temizlik.py" --sil [--project-dir DİZİN] [--json]
      SON planı uygular (plan ≤120 dk eski olmalı). Önce plandaki her yolu basar; her adayı silmeden önce YENİDEN
      doğrular: adı `.tmp`'deki bir girdinin adıyla BİREBİR aynı mı (takma ad → tüm silme reddi) · hâlâ silme
      alanında mı · hâlâ aday mı (KORU değil, çapa yok, ona işaret eden bağ yok, eşikten eski) · türü, boyutu, en
      yeni tarihi ve dosya sistemi kimliği plandakiyle aynı mı (değilse atlanır) · plan dışı HİÇBİR şeyi silmez.

SİLME ALANI (tek sabit: `TMP_DIZINI`) — yalnız `<proje>/.tmp/`in DOĞRUDAN alt girdileri aday olabilir; `.tmp`
  kendisi asla silinmez. Plan dosyasında bu alan dışında TEK yol varsa (elle düzenlenmiş plan) silmenin TAMAMI
  reddedilir. Her metin çıktısının başında "SİLME ALANI" + "ASLA" satırları basılır. Windows'ta adı GERÇEKTEN sonda
  `.` ya da boşlukla biten ya da aygıt adı (`nul`, `con`) taşıyan girdi (`\\\\?\\` önekiyle yaratılabilir) normal yolla BAŞKA girdiye çözülür: aday olmaz, onu
  içeren klasör de aday olmaz, plandaysa atlanır (ölçüldü 2026-12-22: `sap_scratch.` adayı korunan `sap_scratch`'i
  sildirdi).

ÖN KOŞUL REDDİ (exit 2, listele dahil): proje kökü sürücü kökü · kullanıcı ev dizini · aXet template klonunun
  kendisi · proje kökü kanıtlanamıyor (`.git` ya da `.axet-code.json` yok) · `.tmp` bir bağ (junction/symlink)
  · `.tmp` realpath'i proje kökü dışında.

⛔ `--sil` NEDEN BETİKTEN HEMEN SONRAKİ İLK ARGÜMAN OLMAK ZORUNDA (başka konumda → exit 2):
  aXet izin deseni komut metninin TAMAMINA glob olarak uyar (`config/permissions.json` `_aciklama`) ve her `ask`
  deseni her `deny` deseninden KESİN kısa olmalıdır (uzun ask zincirli komutta deny'ı ezer — tests/test_install.py
  `ask_deny_uzunluk_ihlalleri`). Bu yüzden kural kısa ve konuma bağlıdır: `SIL_IZIN_DESENLERI` (`*.py --sil*` ·
  `*py" --sil*` · `*py' --sil*`). `--sil` başka yerde olsaydı (`… --json --sil`) metin desene uymaz, sorulmadan
  koşardı. argparse KULLANILMAZ: `--si` kısaltmasını `--sil` sayardı ve `--si` desene uymaz. Bilinen sınır (araç
  ÖLÇEMEZ): tırnaklı `"--sil"` / `'--sil'`, betik adıyla `--sil` arasında çift boşluk ya da sekme argv'de AYNI
  görünür ama desene UYMAZ — motor sormaz, araç yine "ask kazanıyor" der (ham komut satırı güvenilir okunamıyor,
  ölçüldü). Bu yüzden komut TAM şu biçimde yazılır: `--sil` tırnaksız, betikten sonra TEK boşlukla.
⛔ İZİN KURALI ÖN KOŞULU: `--sil`, aXet config'inde (global `install.config_path()` + proje `.axet-code.json`)
  silme komutuna uyan en uzun bash kuralı `ask` değilse silmeyi REDDEDER (exit 2) → `install.py`'yi yeniden koş.
  ⚠ Bu kural TEK BAŞINA onay DEĞİLDİR: `ask` etkileşimsiz `axet-code run` kipinde SORMADAN onaylar (ölçüldü
  aXet.code 1.3.0, 1.5.3, 1.6.1); TUI'de pencere açar (ölçüldü 1.6.1). Asıl onay `%gun-sonu`nun `ask_user` sorusudur; `run`
  kipinde o soru da korumaz: anında "No interactive user… best judgment" döner (ölçüldü 1.5.3, 1.6.1) ve model cevabı
  kendisi seçebilir. Cevapsız onay HAYIR'dır.
⛔ ETKİLEŞİMSİZ KİP REDDİ (Z263): `--sil` önce üst süreç zincirine bakar; EN YAKIN `axet-code` süreci belirleyicidir:
  `axet-code run` → RET · etkileşimli aXet → devam · zincir oturum köküne kadar okundu, aXet yok (kullanıcının kendi
  terminali) → devam · zincir OKUNAMADI (hata, zaman aşımı, yarım zincir) → RET (silme geri alınamaz; ölçülemeyen durum
  onay sayılmaz). Ret plana dokunmaz; listeleme her kipte serbesttir. Motor kipi bildiren bir ortam değişkeni VERMEZ
  (ölçüldü 1.6.1). Windows: süreç tablosu (ctypes); ara süreci kapanmış zincir yarım sayılır (Git Bash penceresi böyle
  görünür → cmd/PowerShell kullan). Linux: `/proc`; macOS: `ps`. POSIX'te ara süreci kapanan süreç init'e bağlanır ve
  zincir tam görünür: `run`ın arka plana atıp bıraktığı süreç orada AYIRT EDİLEMEZ (bilinen sınır).
  Adı `axet-code` ile başlayan her yürütülebilir motor sayılır. `run` dışındaki alt komutlar (ör. `serve`) altında da
  ret BİLİNÇLİDİR: orada onay penceresini bir kullanıcının gördüğü ölçülmedi.

ADAY ÖLÇÜTÜ — `.tmp/` kökündeki her girdi: KORU değilse ve en-yeni-mtime (özyinelemeli, bağ izlenmeden) N günden
  eskiyse aday. KORU (asla aday değil): araçların kendi durum dosyaları — `SINIFLAMA` tablosu; tablo TAHMİNLE değil
  `.tmp` literali TARAMASIYLA (`koru_taramasi`) doğrulanır (tests/test_gecici_temizlik.py — liste bayatlarsa FAIL).
  AÇIK İŞ ÇAPASI: `.axet-code/memory/project_is-listesi.md` ve `project_devir-*.md` içinde `.tmp/<ad>` olarak anılan
  girdi aday değildir. Ad metinde GERÇEK hâliyle de aranır (boşluk, parantez, virgül içerebilir; harf, aksan, İ/ı,
  `/`-`\\`, `%20` ve Markdown kaçışı farkı yok sayılır — şüphede KORU). `.tmp/` öneki olmadan anılan ad GÖRÜLMEZ. Var
  olan çapa dosyası okunamazsa `--sil` reddedilir. TERS BAĞ: proje ağacında (derinlik `TERS_DERINLIK`, bağ izlenmeden, `.git`/`node_modules`
  içine girilmeden) hedefi bir adayın İÇİNDE olan bağ varsa aday KORUNUR. Tarama `TERS_GIRDI_TAVANI`'na takılırsa
  `--sil` TAMAMEN reddedilir; hedefi okunamayan bağ varsa da hiçbir girdi silinmez (WSL/Cygwin sembolik bağı da
  böyledir: Windows Python hedefini okuyamaz). Okunamayan KLASÖR silmeyi durdurmaz, KAPSAM satırında sayılır. BELGE BAĞI: git'te izlenen `*.md`'lerde adayın `.tmp/<ad>` yolu geçiyorsa aday
  silinebilir ama "kırılacak referans: dosya:satır" listelenir. Alt ağacı okunamayan girdi aday değildir.

⛔⛔ BAĞ GÜVENLİĞİ (junction / symlink / reparse point; dangling dahil): hiçbir bağın İÇİNE girilmez; bağ olan girdi
  yalnız BAĞ olarak kaldırılır (Windows'ta dizin bağı `os.rmdir`, diğerleri `os.unlink`), hedef silinmez. Bağ tespiti
  YALNIZ `lstat` ile: POSIX `S_ISLNK` + Windows `FILE_ATTRIBUTE_REPARSE_POINT` (junction'da `os.path.islink` False
  döner — kaynak çekirdekte ölçüldü, Python 3.11.9). `shutil.rmtree` KULLANILMAZ; yürüyüş bu dosyadadır. Kapsam
  denetimi bağın hedefiyle değil KENDİ yoluyla yapılır (ebeveyn realpath + ad).

ÇIKIŞ: 0 iş tamam (aday 0 da olabilir) · 2 kullanım / ön koşul reddi · 1 beklenmeyen hata.
KAPSAM BEYANI her çıktıda basılır (en çok sıfır-aday anında): neye BAKMADIĞI dahil.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import stat
import subprocess
import sys
import time
import unicodedata
from html import unescape
from pathlib import Path
from urllib.parse import unquote

for _akis in (sys.stdout, sys.stderr):
    try:
        _akis.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:
        pass

AXET_HOME = Path(__file__).resolve().parents[1]
BETIK = (AXET_HOME / "scripts" / "gecici_temizlik.py").as_posix()
PLAN_ADI = "gecici-temizlik-plan.json"
PLAN_OMRU_DK = 120
VARSAYILAN_GUN = 7
# ⛔ SİLME ALANI — TEK SABİT: aday yalnız `<proje>/<TMP_DIZINI>/`in DOĞRUDAN alt girdisi olabilir.
TMP_DIZINI = ".tmp"
SIL_KOMUTU = f'python "{BETIK}" --sil'
# `config/permissions.json`'daki ask desenleri (testle eşitliği zorlanır). Kısa olmaları zorunlu: bkz. docstring.
SIL_IZIN_DESENLERI = ("*.py --sil*", '*py" --sil*', "*py' --sil*")
TERS_DERINLIK = 8
TERS_GIRDI_TAVANI = 400_000
TERS_ATLANAN_DIZIN = (".git", "node_modules")
CAPA_DOSYALARI = (".axet-code/memory/project_is-listesi.md", ".axet-code/memory/project_devir-*.md")
_REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
_DIZIN_ATTR = getattr(stat, "FILE_ATTRIBUTE_DIRECTORY", 0x10)

# ── SINIFLAMA — `.tmp` kökündeki adların sınıfı (desen, sınıf, gerekçe) ───────────────────────────────────────
# KORU       = araç durumu / yerel kopya alanı; asla aday değil.
# YASA-BAGLI = araç ya da belge anıyor ama durum taşımıyor; normal aday kuralına (yaş) tabi.
# Kaynak: `koru_taramasi()` çıktısı (2026-12-15). Tarama yeni bir ad bulursa test FAIL verir — buraya sınıfıyla ekle.
SINIFLAMA: tuple[tuple[str, str, str], ...] = (
    (PLAN_ADI, "KORU", "bu aracın kendi plan dosyası"),
    ("sap_scratch", "KORU", "sap-adt-foundation sap_client yerel kopya alanı (.tmp/sap_scratch/classes)"),
    ("classrun-research.md", "YASA-BAGLI", "yalnız sap_client docstring'inde kanıt atfı; hiçbir araç yazmaz"),
)


class Red(Exception):
    """Kullanım / ön koşul reddi → exit 2."""


# ── yardımcılar ────────────────────────────────────────────────────────────────────────────────────────────────
def sade_yol(s: str) -> str:
    """Windows'ta aynı yerin başka yazımlarını sürücü harfli biçime indirir: `\\\\?\\C:\\x` · `\\\\?\\UNC\\s\\p` · bu makinenin
    yönetim paylaşımı (`\\\\localhost\\C$\\x`). POSIX'te değiştirmez."""
    if os.name != "nt":
        return s
    s = s.replace("/", "\\")
    if s[:8].upper() == "\\\\?\\UNC\\":
        s = "\\\\" + s[8:]
    elif s[:4] in ("\\\\?\\", "\\\\.\\", "\\??\\") and s[5:6] == ":":
        s = s[4:]
    m = re.match(r"\\\\([^\\]+)\\([A-Za-z])\$(?=\\|$)", s)
    if m and m.group(1).casefold() in ("localhost", "127.0.0.1", os.environ.get("COMPUTERNAME", "localhost").casefold()):
        s = f"{m.group(2)}:" + (s[m.end():] or "\\")
    return s


def ham_yol(p: str) -> str:
    """Win32 ad normalleştirmesini atlayan yol (mutlak ve çözülmüş yol ister); POSIX'te aynı yol."""
    if os.name != "nt":
        return p
    p = sade_yol(p)
    return "\\\\?\\UNC\\" + p[2:] if p.startswith("\\\\") else "\\\\?\\" + p


def ayni_yer(a: str | os.PathLike, b: str | os.PathLike) -> bool:
    """İki yol aynı dizin mi: metin (`_nc`) ya da dosya sistemi kimliği."""
    if _nc(os.path.realpath(a)) == _nc(os.path.realpath(b)):
        return True
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def _nc(s: str) -> str:
    return os.path.normcase(os.path.normpath(sade_yol(s)))


def _altinda(yol: str, kok: str) -> bool:
    """normcase'li `yol`, `kok`un altında ya da ona eşit mi."""
    try:
        return os.path.commonpath([yol, kok]) == kok
    except ValueError:  # farklı sürücü
        return False


def sinif(ad: str) -> tuple[str, str] | None:
    """`.tmp` kökündeki ad için (sınıf, gerekçe) — tabloda yoksa None."""
    a = ad.casefold()
    for desen, snf, gerekce in SINIFLAMA:
        if fnmatch.fnmatchcase(a, desen.casefold()):
            return snf, gerekce
    return None


def koru_mu(ad: str) -> str | None:
    s = sinif(ad)
    return s[1] if s and s[0] == "KORU" else None


def koru_desenleri() -> list[str]:
    return [d for d, s, _ in SINIFLAMA if s == "KORU"]


def _bag_mi_st(st: os.stat_result) -> bool:
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & _REPARSE)


def bag_mi(p: str | os.PathLike) -> bool:
    try:
        return _bag_mi_st(os.lstat(p))
    except OSError:
        return False


def bag_konumu(p: str | os.PathLike) -> str:
    """Bağın KENDİ yolu: ebeveyn realpath + ad (bağın kendisi çözülmez)."""
    p = os.fspath(p)
    return _nc(os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(p))), os.path.basename(p)))


def bag_hedefi(p: str) -> str:
    """Bağın hedef metni (çözülmeden; `\\\\?\\` öneki atılır). Okunamazsa '?'."""
    try:
        h = os.readlink(p)
    except (OSError, ValueError):
        return "?"
    h = sade_yol(h)
    if not os.path.isabs(h):
        h = os.path.join(sade_yol(os.path.dirname(p)), h)
    return h


def icinde_mi(p: str | os.PathLike, kok_rp: str) -> bool:
    """`p` (bağsa bağın KONUMU) `kok_rp` altında mı (eşit değil)."""
    yol = bag_konumu(p)
    kok = _nc(kok_rp)
    return yol != kok and _altinda(yol, kok)


def izinli_mi(ad: object) -> bool:
    """Plan yolu silme alanında mı: `.tmp`'nin DOĞRUDAN alt girdisi = ayırıcısız, boş/./.. olmayan tek ad."""
    return (isinstance(ad, str) and ad not in ("", ".", "..")
            and not any(c in ad for c in "/\\:"))


WIN32_ADRESLENEMEZ = "adı '.' ya da boşlukla bitiyor ya da aygıt adı; Windows bu yolu başka yere çözer"


def adreslenemez_mi(ad: str) -> bool:
    """Gerçek girdi adı normal Win32 yoluyla BAŞKA yere mi çözülür (`a.` → `a`, `...` → klasörün kendisi, `nul` →
    aygıt). İkinci koşul sistemin kendi yol çözümüdür. POSIX'te bu adlar sıradandır → daima False."""
    return os.name == "nt" and (ad != ad.rstrip(". ") or os.path.abspath("C:\\x\\" + ad) != "C:\\x\\" + ad)


def olc(p: str) -> dict:
    """En-yeni mtime + boyut — bağların İÇİNE girmeden. Okunamayan alt ağaç → hata sayılır."""
    st = os.lstat(p)
    sonuc = {"mtime": st.st_mtime, "boyut": 0, "dosya": 0, "bag": 0, "hata": 0, "tur": "dosya",
             "kimlik": f"{st.st_dev}:{st.st_ino}"}
    if _bag_mi_st(st):
        sonuc.update(bag=1, tur="bag")
        return sonuc
    if not stat.S_ISDIR(st.st_mode):
        sonuc.update(boyut=st.st_size, dosya=1)
        return sonuc
    sonuc["tur"] = "klasor"
    yigin = [p]
    while yigin:
        d = yigin.pop()
        try:
            with os.scandir(d) as it:
                girdiler = list(it)
        except OSError:
            sonuc["hata"] += 1
            continue
        for e in girdiler:
            if adreslenemez_mi(e.name):
                sonuc["hata"] += 1
                continue
            try:
                est = e.stat(follow_symlinks=False)
            except OSError:
                sonuc["hata"] += 1
                continue
            sonuc["mtime"] = max(sonuc["mtime"], est.st_mtime)
            if _bag_mi_st(est):
                sonuc["bag"] += 1
            elif stat.S_ISDIR(est.st_mode):
                yigin.append(e.path)
            else:
                sonuc["boyut"] += est.st_size
                sonuc["dosya"] += 1
    return sonuc


# ── ön koşullar ────────────────────────────────────────────────────────────────────────────────────────────────
def on_kosul(proj: Path) -> None:
    rp = _nc(os.path.realpath(proj))
    if os.path.dirname(rp) == rp:
        raise Red(f"proje kökü bir sürücü kökü: {proj}")
    try:
        ev = Path.home()
    except Exception:
        ev = None
    if ev and ayni_yer(proj, ev):
        raise Red(f"proje kökü kullanıcı ev dizini: {proj}")
    if ayni_yer(proj, AXET_HOME):
        raise Red(f"proje kökü aXet template klonunun kendisi: {proj} — araç yalnız proje klasöründe çalışır")
    if not (os.path.lexists(proj / ".git") or (proj / ".axet-code.json").is_file()):
        raise Red(f"proje kökü kanıtlanamıyor (.git ya da .axet-code.json yok): {proj}")
    tmp = proj / TMP_DIZINI
    if os.path.lexists(tmp):
        if bag_mi(tmp):
            raise Red(f"{tmp} bir bağ (junction/symlink) — araç bağ hedefinde çalışmaz")
        trp = _nc(os.path.realpath(tmp))
        if trp == rp or not _altinda(trp, rp):
            raise Red(f"{tmp} realpath'i proje kökü dışında: {trp}")
        if not tmp.is_dir():
            raise Red(f"{tmp} dizin değil")


# ── çapa · belge referansı · ters bağ ──────────────────────────────────────────────────────────────────────────
OKUNAMADI = "(okunamadı)"
CAPA_RE = re.compile(r"\.tmp[/\\]+([^\s`'\"()\[\]<>|,;/\\]+)")


def _atif_anahtari(grup: str) -> str | None:
    """`.tmp/<ad>` atfının aday anahtarı (casefold); sondaki `.`/`:` noktalama sayılır."""
    ad = grup.rstrip(".:")
    return ad.casefold() if ad else None


def duz(s: str) -> str:
    """Karşılaştırma biçimi: harf, aksan (NFC/NFD), İ/ı, ayırıcı ve boşluk farkı yok sayılır. Bilerek geniştir
    (`ö` = `o`): yanlış eşleşme yalnız fazladan KORUR."""
    s = "".join(c for c in unicodedata.normalize("NFKD", s).casefold() if not unicodedata.combining(c))
    s = re.sub(r"[/\\]+", "/", s.replace("ı", "i"))
    return re.sub(r"\s+", " ", re.sub(r"/(?:\./)+", "/", s))


def atif_metinleri(metin: str) -> tuple[str, ...]:
    """Metnin aranacak biçimleri: düz · `%20` çözülmüş · Markdown/kabuk kaçışı (`\\_`, `\\ `) atılmış (ikisi birlikte de) ·
    tırnaksız (`.tmp/"a b"/x`) · HTML varlığı çözülmüş."""
    kacissiz = re.sub(r"\\([ -/:-@\[-`{-~])", r"\1", metin)
    return tuple({duz(m) for m in (metin, unquote(metin), kacissiz, unquote(kacissiz), re.sub(r"[\"']", "", metin),
                                   unescape(metin))})


def ad_desenleri(ad: str) -> list[re.Pattern[str]]:
    """Gerçek adın `.tmp/<ad>` atfı. Ad, devam eden daha uzun bir adın başıysa (`rapor2`, `rapor-eski`, `rapor.txt`)
    sayılmaz; boşluk/parantez/virgül taşıyan adda bu koşul yok (bitişik yazım `benim rapor.Sonra`: şüphede KORU).
    Sondaki noktalama atılmış biçimi de aranır (POSIX'te `x.` girdisi)."""
    a = duz(ad)
    son = "" if _KESEN_RE.search(a.strip()) else r"(?!\w|[-.]\w)"
    return [re.compile(r"\.tmp/" + re.escape(x) + son) for x in {a, a.rstrip(".: ")} if x]


def adi_geciyor_mu(desenler: list[re.Pattern[str]], metinler: tuple[str, ...]) -> bool:
    return any(d.search(m) for d in desenler for m in metinler)


_KESEN_RE = re.compile(r"[\s'()\[\]<>|,;]")  # `CAPA_RE`nin adı kestiği karakterler
_JOKER_RE = re.compile(r"\.tmp/([^/`\"]*?)[*?]")


def jokerli_atif_mi(ad: str, metinler: tuple[str, ...]) -> bool:
    """Boşluklu jokerli atıf (`benim rap*`): `CAPA_RE` onu keser, burada jokere kadarki kısım ön ek sayılır."""
    a = duz(ad)
    return any(_KESEN_RE.search(m.group(1)) and a.startswith(m.group(1)) for t in metinler for m in _JOKER_RE.finditer(t))


def metin_coz(ham: bytes) -> str:
    """UTF-8; değilse UTF-16 (BOM) ya da cp1254 + kayıplı UTF-8 birlikte (Türkçe ad kaçmasın)."""
    if ham[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return ham.decode("utf-16", "replace")
    try:
        return ham.decode("utf-8-sig")
    except UnicodeDecodeError:
        return ham.decode("cp1254", "replace") + "\n" + ham.decode("utf-8", "replace")


Metinler = list[tuple[tuple[str, ...], str]]


def capa_desenleri(proj: Path) -> tuple[list[tuple[str, str]], Metinler, list[str], list[str]]:
    """Çapa dosyalarındaki `.tmp/<ad>` atıfları → [(ad casefold, kaynak)] + [(aranacak metinler, kaynak)] + okunan +
    yok/okunamayan."""
    dosyalar: list[Path] = []
    yok: list[str] = []
    for desen in CAPA_DOSYALARI:
        bulunan = sorted(proj.glob(desen))
        if not bulunan and "*" not in desen:
            yok.append(desen)
        dosyalar += [f for f in bulunan if f.is_file()]
    desenler: list[tuple[str, str]] = []
    metinler: Metinler = []
    okunan: list[str] = []
    for f in dosyalar:
        try:
            metin = metin_coz(f.read_bytes())
        except OSError:
            yok.append(f"{f.name} {OKUNAMADI}")
            continue
        okunan.append(f.relative_to(proj).as_posix())
        metinler.append((atif_metinleri(metin), f.name))
        for m in CAPA_RE.finditer(metin):
            a = _atif_anahtari(m.group(1))
            if a:
                desenler.append((a, f.name))
    return desenler, metinler, okunan, yok


def capali_mi(anahtar: str, desenler: list[tuple[str, str]], metinler: Metinler) -> str | None:
    a = anahtar.casefold()
    sade = a.rstrip(".: ")  # atıf metninden sondaki noktalama atılır (`_atif_anahtari`): POSIX'te `x.` girdisi de korunsun
    for d, kaynak in desenler:
        if d in (a, sade) or fnmatch.fnmatchcase(a, d):
            return kaynak
    aranan = ad_desenleri(anahtar)
    for metin, kaynak in metinler:
        if adi_geciyor_mu(aranan, metin) or jokerli_atif_mi(anahtar, metin):
            return kaynak
    return None


def belge_referanslari(proj: Path, anahtarlar: list[str]) -> tuple[dict[str, list[str]], str]:
    """git'te İZLENEN `*.md` dosyalarında adaylara `.tmp/<ad>` atfı → {anahtar: [dosya:satır]}."""
    if not anahtarlar:
        return {}, "belge bağları: aday yok, bakılmadı"
    try:
        r = subprocess.run(["git", "-C", str(proj), "ls-files", "-z", "--", "*.md"], capture_output=True, timeout=30)
    except Exception as e:
        return {}, f"belge bağları ÖLÇÜLEMEDİ (git çalışmadı: {type(e).__name__})"
    if r.returncode != 0:
        return {}, "belge bağları ÖLÇÜLEMEDİ (git deposu değil ya da ls-files hata)"
    adaylar = {a.casefold(): a for a in anahtarlar}
    aranan = {a: ad_desenleri(a) for a in anahtarlar}
    sonuc: dict[str, list[str]] = {}
    dosyalar = [x for x in r.stdout.decode("utf-8", "replace").split("\0") if x]
    for rel in dosyalar:
        try:
            metin = metin_coz((proj / rel).read_bytes())
        except OSError:
            continue
        if ".tmp" not in metin.casefold():
            continue
        for no, satir in enumerate(metin.splitlines(), 1):
            if ".tmp" not in satir.casefold():
                continue
            gecen = {adaylar.get(_atif_anahtari(m.group(1)) or "") for m in CAPA_RE.finditer(satir)} - {None}
            bicimler = atif_metinleri(satir)
            gecen |= {a for a, dd in aranan.items() if adi_geciyor_mu(dd, bicimler) or jokerli_atif_mi(a, bicimler)}
            for a in gecen:  # aynı satırda iki atıf tek referanstır
                sonuc.setdefault(a, []).append(f"{rel}:{no}")
    return sonuc, f"belge bağları: git'te izlenen {len(dosyalar)} .md tarandı"


def _baglanti_mi(st: os.stat_result) -> bool:
    """Başka bir yola işaret eden bağ mı (junction, symlink). Bulut yer tutucusu gibi yola işaret ETMEYEN reparse
    noktaları (ad vekili biti yok) bağ değildir; hedefi okunamaz diye silmeyi kilitlemesin."""
    return _bag_mi_st(st) and (stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_reparse_tag", 0) & 0x20000000))


def ters_bag_taramasi(proj: Path, aday_yollari: dict[str, str]) -> tuple[dict[str, list[str]], dict]:
    """Hedefi bir adayın İÇİNDE olan bağlar → {anahtar: ["<bag> → <hedef>"]} + kapsam bilgisi.
    Kök: proje kökü. Bağ izlenmez, `.git`/`node_modules` içine girilmez, aday alt ağaçlarına girilmez. Windows'ta
    yürüyüş `\\\\?\\` yoluyladır ve konum normalleştirilmez: `bag.` ya da `alt.\\bag` normal yolla görünmez, `aday.` da
    `aday` sanılırdı. Hedefi okunamayan bağ `okunamayan_bag`a yazılır (çağıran silmez)."""
    # Adayın KENDİ konumu (bağ olan adayda hedefi DEĞİL): yoksa oraya işaret eden ilgisiz bir bağ adayı korurdu.
    aday_rp = {k: bag_konumu(v) for k, v in aday_yollari.items()}
    aday_konum = list(aday_rp.values())
    bilgi = {"koklar": [str(proj)], "derinlik": TERS_DERINLIK, "girdi": 0, "bag": 0, "kismi": False,
             "okunamayan": 0, "okunamayan_bag": []}
    sonuc: dict[str, list[str]] = {}
    if not aday_yollari:
        return sonuc, bilgi
    def konum_of(yol: str) -> str:
        return os.path.normcase(sade_yol(yol))  # kök çözülmüş, bağ izlenmiyor → yol zaten gerçek; normpath YOK

    yigin = [(ham_yol(os.path.realpath(proj)), 0)]
    while yigin:
        d, derin = yigin.pop()
        try:
            with os.scandir(d) as it:
                girdiler = list(it)
        except OSError:
            bilgi["okunamayan"] += 1
            continue
        for e in girdiler:
            bilgi["girdi"] += 1
            if bilgi["girdi"] > TERS_GIRDI_TAVANI:
                bilgi["kismi"] = True
                return sonuc, bilgi
            try:
                est = e.stat(follow_symlinks=False)
            except OSError:
                bilgi["okunamayan"] += 1
                continue
            if _baglanti_mi(est):
                bilgi["bag"] += 1
                konum = konum_of(e.path)
                if any(konum == a or _altinda(konum, a) for a in aday_konum):
                    continue  # bağın kendisi bir adayın içinde: birlikte gider
                hedef = bag_hedefi(e.path)
                if hedef == "?":
                    bilgi["okunamayan_bag"].append(sade_yol(e.path))
                    continue
                hedefler = {_nc(hedef)}
                try:
                    hedefler.add(_nc(os.path.realpath(e.path)))
                except (OSError, ValueError):
                    pass
                for k, a in aday_rp.items():
                    if any(h == a or _altinda(h, a) for h in hedefler):
                        sonuc.setdefault(k, []).append(f"{sade_yol(e.path)} → {hedef}")
                continue
            if stat.S_ISDIR(est.st_mode) and derin + 1 < TERS_DERINLIK and e.name not in TERS_ATLANAN_DIZIN:
                konum = konum_of(e.path)
                if any(konum == a or _altinda(konum, a) for a in aday_konum):
                    continue
                yigin.append((e.path, derin + 1))
    return sonuc, bilgi


# ── tarama ─────────────────────────────────────────────────────────────────────────────────────────────────────
def tara(proj: Path, gun: int, simdi: float) -> dict:
    tmp = proj / TMP_DIZINI
    esik = simdi - gun * 86400
    desenler, metinler, capa_okunan, capa_yok = capa_desenleri(proj)
    r = {"proje": str(proj), "tmp": str(tmp), "gun": gun, "esik": esik, "adaylar": [], "korunan": [],
         "capa_okunan": capa_okunan, "capa_yok": capa_yok, "tmp_var": False, "ters": {},
         "belge_kapsam": "belge bağları: aday yok, bakılmadı"}
    if not os.path.lexists(tmp):
        return r
    r["tmp_var"] = True
    yollar: dict[str, str] = {}
    for e in sorted(os.scandir(tmp), key=lambda x: x.name.casefold()):
        ad = e.name
        gerekce = koru_mu(ad)
        if gerekce:
            r["korunan"].append({"yol": ad, "sebep": "arac", "ayrinti": gerekce})
            continue
        if adreslenemez_mi(ad):
            r["korunan"].append({"yol": ad, "sebep": "olculemedi", "ayrinti": WIN32_ADRESLENEMEZ})
            continue
        kaynak = capali_mi(ad, desenler, metinler)
        if kaynak:
            r["korunan"].append({"yol": ad, "sebep": "capa", "ayrinti": kaynak})
            continue
        try:
            o = olc(e.path)
        except OSError as hata:
            r["korunan"].append({"yol": ad, "sebep": "olculemedi", "ayrinti": str(hata)})
            continue
        if o["hata"]:
            r["korunan"].append({"yol": ad, "sebep": "olculemedi", "ayrinti": f"{o['hata']} alt girdi okunamadı / adreslenemedi"})
            continue
        if o["mtime"] >= esik:
            r["korunan"].append({"yol": ad, "sebep": "yeni",
                                 "ayrinti": time.strftime("%Y-%m-%d", time.localtime(o["mtime"]))})
            continue
        a = {"yol": ad, "tur": o["tur"], "boyut": o["boyut"], "dosya": o["dosya"], "en_yeni_mtime": o["mtime"],
             "kimlik": o["kimlik"], "referans": []}
        if o["tur"] == "bag":
            a["hedef"] = bag_hedefi(e.path)
        r["adaylar"].append(a)
        yollar[ad] = e.path
    ters, bilgi = ters_bag_taramasi(proj, yollar)
    r["ters"] = bilgi
    if bilgi["okunamayan_bag"]:
        neden = "hedefi okunamayan bağ var, buraya işaret ediyor olabilir: " + " · ".join(bilgi["okunamayan_bag"][:3])
        r["korunan"] += [{"yol": a["yol"], "sebep": "olculemedi", "ayrinti": neden} for a in r["adaylar"]]
        r["adaylar"] = []
    if ters:
        kalan = []
        for a in r["adaylar"]:
            if a["yol"] in ters:
                r["korunan"].append({"yol": a["yol"], "sebep": "ters-bag",
                                     "ayrinti": "şu bağ buraya işaret ediyor: " + " · ".join(ters[a["yol"]][:3])})
            else:
                kalan.append(a)
        r["adaylar"] = kalan
    refs, r["belge_kapsam"] = belge_referanslari(proj, [a["yol"] for a in r["adaylar"]])
    for a in r["adaylar"]:
        a["referans"] = refs.get(a["yol"], [])
    return r


# ── silme ──────────────────────────────────────────────────────────────────────────────────────────────────────
def _bag_kaldir(p: str, st: os.stat_result) -> None:
    if os.name == "nt" and getattr(st, "st_file_attributes", 0) & _DIZIN_ATTR:
        os.rmdir(p)  # junction / dizin symlink'i: yalnız bağ kalkar, hedefe dokunulmaz
    else:
        os.unlink(p)


def _yazilabilir_yap(p: str, st: os.stat_result) -> None:
    """Silinecek GERÇEK dizini yazılabilir yapar (bağ için ÇAĞRILMAZ — `os.chmod` bağı izler). Windows: `R`
    niteliğindeki dizin `os.rmdir`'de WinError 5 verir · POSIX: yazma biti olmayan dizindeki çocuk silinemez."""
    if os.name == "nt":
        salt_okur = bool(getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_READONLY)
    else:
        salt_okur = not (st.st_mode & stat.S_IWUSR)
    if salt_okur:
        os.chmod(p, st.st_mode | stat.S_IWRITE)


def kaldir(p: str, kok_rp: str, hatalar: list[str], baglar: list[str] | None = None) -> int:
    """Bağ-güvenli özyinelemeli silme; silinen bayt sayısını döndürür. Hata → listeye, devam.
    `baglar`: kaldırılan her bağ için "<bag> → <hedef>" eklenir."""
    if adreslenemez_mi(os.path.basename(p)):
        hatalar.append(f"{p}: {WIN32_ADRESLENEMEZ} — dokunulmadı")
        return 0
    if not icinde_mi(p, kok_rp):
        hatalar.append(f"{p}: .tmp dışına çözülüyor — dokunulmadı")
        return 0
    try:
        st = os.lstat(p)
    except OSError as e:
        hatalar.append(f"{p}: {e}")
        return 0
    try:
        if _bag_mi_st(st):
            hedef = bag_hedefi(p)
            _bag_kaldir(p, st)
            if baglar is not None:
                baglar.append(f"{p} → {hedef}")
            return 0
        if stat.S_ISDIR(st.st_mode):
            silinen = 0
            _yazilabilir_yap(p, st)
            with os.scandir(p) as it:
                cocuklar = [c.path for c in it]
            for c in cocuklar:
                silinen += kaldir(c, kok_rp, hatalar, baglar)
            os.rmdir(p)
            return silinen
        try:
            os.unlink(p)
        except PermissionError:
            os.chmod(p, stat.S_IWRITE | stat.S_IREAD)  # salt okunur dosya
            os.unlink(p)
        return st.st_size
    except OSError as e:
        hatalar.append(f"{p}: {e}")
        return 0


# ── izin kuralı ön koşulu ──────────────────────────────────────────────────────────────────────────────────────
def global_config_yolu() -> Path:
    """`install.config_path()` ile AYNI (eşliği test denetler; install modülü burada içe aktarılmaz)."""
    base = os.environ.get("XDG_CONFIG_HOME")
    return (Path(base) if base else Path.home() / ".config") / "axet-code" / "axet-code.json"


def _bash_kurallari(f: Path, notlar: list[str]) -> dict:
    if not f.is_file():
        return {}
    try:
        veri = json.loads(f.read_text(encoding="utf-8-sig"))
        kurallar = (((veri or {}).get("permissions") or {}).get("rules") or {}).get("bash") or {}
    except Exception as e:
        notlar.append(f"{f} okunamadı: {type(e).__name__}")
        return {}
    return kurallar if isinstance(kurallar, dict) else {}


def kazanan_karar(kurallar: dict, metin: str) -> str | None:
    """Metne uyan kurallardan kazanan karar (aXet: uzun desen kazanır — ölçüldü 2026-09-14/17). Bir `ask`, uyan her
    başka karardaki desenden sabit karakterde VE toplam uzunlukta KESİN uzunsa 'ask'; eşitlikte kazanan ÖNGÖRÜLEMEZ
    (ölçüldü) → 'belirsiz'. Hiç kural uymazsa None. Eşleşme fnmatchcase ile simüle edilir (motorla birebir aynılığı
    ÖLÇÜLMEDİ)."""
    uyan = [(p, v) for p, v in kurallar.items() if isinstance(p, str) and fnmatch.fnmatchcase(metin, p)]
    if not uyan:
        return None
    for a, karar in uyan:
        if karar == "ask" and all(len(a.replace("*", "")) > len(d.replace("*", "")) and len(a) > len(d)
                                  for d, v in uyan if v != "ask"):
            return "ask"
    en_uzun = max(uyan, key=lambda x: (len(x[0].replace("*", "")), len(x[0])))
    return en_uzun[1] if en_uzun[1] != "ask" else "belirsiz"


def izin_kurali(proj: Path) -> tuple[str | None, list[str]]:
    """Silme komutunun her bilinen yazımında kazanan kural `ask` mı → (kaynak açıklaması | None, notlar)."""
    notlar: list[str] = []
    kurallar = dict(_bash_kurallari(global_config_yolu(), notlar))
    kurallar.update(_bash_kurallari(proj / ".axet-code.json", notlar))  # seviye önceliği ÖLÇÜLMEDİ
    bicimler = [SIL_KOMUTU, f"python {BETIK} --sil", f'{SIL_KOMUTU} --project-dir "{Path(proj).as_posix()}"',
                f"{SIL_KOMUTU} --json"]
    for b in bicimler:
        k = kazanan_karar(kurallar, b)
        if k != "ask":
            notlar.append(f"{b!r} → kazanan karar: {k or 'kural yok'}")
            return None, notlar
    return f"bash ask ({len(bicimler)} yazımda kazanan) — global config + proje .axet-code.json", notlar


# ── çalışma kipi (`axet-code run` mı) ──────────────────────────────────────────────────────────────────────────
_DEGERLI_UZUN = ("--agent", "--cwd", "--data-dir", "--model", "--small-model", "--output-format", "--resume")
_DEGERLI_KISA = "cDm"
# Windows oturum kökleri: zincir bunlardan birine ulaştıysa TAM okunmuştur (üstleri normalde zaten kapanmıştır).
_WIN_KOKLER = ("explorer.exe", "services.exe", "svchost.exe", "winlogon.exe", "wininit.exe")
Zincir = list[tuple[str, "list[str] | None"]]


class ZincirOkunamadi(Exception):
    """Üst süreç zinciri oturum köküne kadar okunamadı."""


def alt_komut(argv: list[str]) -> str | None:
    """`axet-code` argümanlarındaki (program adı hariç) ilk konumsal argüman; yoksa None (= etkileşimli). Değer alan
    bayrakların değeri atlanır: `-c C:/run` alt komut değildir, `-c C:/x run "…"` öyledir."""
    i = 0
    while i < len(argv):
        x = argv[i]
        if not x.startswith("-") or x == "-":
            return x
        if x.startswith("--"):
            i += 2 if x in _DEGERLI_UZUN else 1
            continue
        degerli = next((k for k, h in enumerate(x[1:], 1) if h in _DEGERLI_KISA), None)
        i += 2 if degerli == len(x) - 1 else 1
    return None


def _axet_mi(ad: str) -> bool:
    return ad.casefold().startswith("axet-code")  # yeniden adlandırılmış / sürümlü kopya da motordur


def zincir_yuru(pid: int, ust, argv_oku, tam_kok) -> Zincir:
    """`pid`in üst süreçleri, yakından uzağa; ilk aXet sürecinde ya da oturum kökünde durur. `ust(pid)` → (üst pid, üst
    adı) | None · `tam_kok(pid, ad)` → zincir burada tam mı. Köke varmadan koparsa ZincirOkunamadi."""
    zincir: Zincir = []
    gorulen = {pid}
    while True:
        u = ust(pid)
        if u is None or u[0] in gorulen:
            son = zincir[-1][0] if zincir else "bu süreç"
            raise ZincirOkunamadi(f"zincir yarım: {son} sürecinin üst süreci bulunamadı")
        pid, ad = u
        gorulen.add(pid)
        if _axet_mi(ad):
            return zincir + [(ad, argv_oku(pid))]
        zincir.append((ad, None))
        if tam_kok(pid, ad):
            return zincir


def win_ust(tablo: dict[int, tuple[int, int, str]], no: int) -> tuple[int, str] | None:
    """`tablo[pid] = (üst pid, başlangıç, ad)` → (üst pid, üst adı). Windows süreç numarasını yeniden kullanır:
    çocuğundan SONRA başlamış "üst" süreç gerçek üst değildir → None."""
    kendi = tablo.get(no)
    u = tablo.get(kendi[0]) if kendi and kendi[0] else None
    return (kendi[0], u[2]) if kendi and u and u[1] <= kendi[1] else None


def _zincir_windows(pid: int) -> Zincir:
    import ctypes
    from ctypes import wintypes as w

    class Metin(ctypes.Structure):
        _fields_ = [("boy", w.USHORT), ("azami", w.USHORT), ("tampon", ctypes.c_void_p)]

    class Surec(ctypes.Structure):  # SYSTEM_PROCESS_INFORMATION'ın baş kısmı
        _fields_ = [("sonraki", w.ULONG), ("is_parcacigi", w.ULONG), ("_a", ctypes.c_byte * 24),
                    ("baslangic", ctypes.c_longlong), ("_b", ctypes.c_longlong * 2), ("ad", Metin),
                    ("oncelik", w.LONG), ("pid", ctypes.c_size_t), ("ust", ctypes.c_size_t)]

    k32 = ctypes.WinDLL("kernel32")
    k32.OpenProcess.restype = w.HANDLE
    k32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    k32.CloseHandle.argtypes = [w.HANDLE]
    k32.LocalFree.argtypes = [ctypes.c_void_p]
    ntdll = ctypes.WinDLL("ntdll")
    sistem, surec = ntdll.NtQuerySystemInformation, ntdll.NtQueryInformationProcess
    sistem.restype = surec.restype = ctypes.c_long
    sistem.argtypes = [ctypes.c_int, ctypes.c_void_p, w.ULONG, ctypes.POINTER(w.ULONG)]
    surec.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.ULONG, ctypes.POINTER(w.ULONG)]
    ayir = ctypes.WinDLL("shell32").CommandLineToArgvW
    ayir.restype = ctypes.POINTER(w.LPWSTR)
    ayir.argtypes = [w.LPCWSTR, ctypes.POINTER(ctypes.c_int)]

    gerek = w.ULONG(0)
    boy = 1 << 20
    for _ in range(8):
        tampon = ctypes.create_string_buffer(boy)
        durum = sistem(5, tampon, boy, ctypes.byref(gerek))  # SystemProcessInformation
        if durum & 0xFFFFFFFF != 0xC0000004:  # STATUS_INFO_LENGTH_MISMATCH → büyüt
            break
        boy = max(boy * 2, gerek.value + 65536)
    if durum != 0:
        raise ZincirOkunamadi(f"süreç tablosu alınamadı (0x{durum & 0xFFFFFFFF:08X})")
    tablo: dict[int, tuple[int, int, str]] = {}
    konum = 0
    while True:
        g = Surec.from_buffer(tampon, konum)
        ad = ctypes.wstring_at(g.ad.tampon, g.ad.boy // 2) if g.ad.tampon else ""
        tablo[g.pid] = (g.ust, g.baslangic, ad)
        if not g.sonraki:
            break
        konum += g.sonraki

    def argv_oku(no: int) -> list[str] | None:
        h = k32.OpenProcess(0x1000, False, no)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return None
        try:
            n = w.ULONG(0)
            surec(h, 60, None, 0, ctypes.byref(n))  # ProcessCommandLineInformation
            if not n.value:
                return None
            t = ctypes.create_string_buffer(n.value)
            if surec(h, 60, t, n.value, ctypes.byref(n)) != 0:
                return None
            m = Metin.from_buffer(t)
            satir = ctypes.wstring_at(m.tampon, m.boy // 2) if m.boy else ""
        finally:
            k32.CloseHandle(h)
        if not satir.strip():
            return None
        adet = ctypes.c_int(0)
        dizi = ayir(satir, ctypes.byref(adet))
        if not dizi:
            return None
        try:
            return [dizi[i] for i in range(adet.value)]
        finally:
            k32.LocalFree(dizi)

    return zincir_yuru(pid, lambda no: win_ust(tablo, no), argv_oku, lambda _no, ad: ad.casefold() in _WIN_KOKLER)


def _zincir_proc(pid: int, kok: str = "/proc") -> Zincir:
    """Linux `/proc`."""
    def oku(no: int) -> tuple[str, int]:
        metin = Path(f"{kok}/{no}/stat").read_text(encoding="utf-8", errors="replace")
        ad, kalan = metin[metin.index("(") + 1:metin.rindex(")")], metin[metin.rindex(")") + 1:].split()
        return ad, int(kalan[1])

    def ust(no: int) -> tuple[int, str] | None:
        u = oku(no)[1]
        return (u, oku(u)[0]) if u else None

    def argv_oku(no: int) -> list[str] | None:
        parca = Path(f"{kok}/{no}/cmdline").read_bytes().split(b"\0")[:-1]
        return [os.fsdecode(x) for x in parca] or None

    return zincir_yuru(pid, ust, argv_oku, lambda no, _ad: no == 1 or oku(no)[1] == 0)


def _zincir_ps(pid: int) -> Zincir:
    """macOS ve `/proc`suz sistemler. `ps` argüman sınırlarını vermez: boşluklu değer alt komutu bozarsa karar
    'okunamadi' olur (ret), 'etkileşimli' olmaz."""
    def ps(*a: str) -> str:
        r = subprocess.run(["ps", *a], capture_output=True, timeout=10)
        if r.returncode != 0:
            raise ZincirOkunamadi("ps hata verdi")
        return r.stdout.decode("utf-8", "replace")

    tablo: dict[int, tuple[int, str]] = {}
    for satir in ps("-A", "-o", "pid=,ppid=,comm=").splitlines():
        p = satir.split(None, 2)
        if len(p) == 3:
            tablo[int(p[0])] = (int(p[1]), p[2].strip())

    def ust(no: int) -> tuple[int, str] | None:
        u = tablo.get(tablo[no][0]) if no in tablo else None
        return (tablo[no][0], os.path.basename(u[1])) if u else None

    def argv_oku(no: int) -> list[str] | None:
        satir, ad = ps("-ww", "-p", str(no), "-o", "args=").strip(), tablo[no][1]
        if not satir:
            return None
        return [ad] + satir[len(ad):].split() if satir.startswith(ad) else satir.split()

    return zincir_yuru(pid, ust, argv_oku, lambda no, _ad: no == 1 or tablo[no][0] == 0)


def ust_surecler(pid: int | None = None) -> Zincir:
    no = os.getpid() if pid is None else pid
    if os.name == "nt":
        return _zincir_windows(no)
    return _zincir_proc(no) if os.path.isdir("/proc/self") else _zincir_ps(no)


def calisma_kipi() -> tuple[str, str]:
    """("run" | "etkilesimli" | "terminal" | "okunamadi", açıklama). `--sil` "run" ve "okunamadi"da reddeder."""
    try:
        zincir = ust_surecler()
    except ZincirOkunamadi as e:
        return "okunamadi", str(e)
    except Exception as e:
        return "okunamadi", f"süreç bilgisi alınamadı: {type(e).__name__}"
    if not zincir:
        return "okunamadi", "üst süreç bilgisi boş"
    ad, argv = zincir[-1]
    if not _axet_mi(ad):
        return "terminal", "üst süreçlerde aXet yok"
    if not argv:
        return "okunamadi", "aXet sürecinin komut satırı alınamadı"
    komut = alt_komut(argv[1:])
    if komut is None:
        return "etkilesimli", "etkileşimli aXet oturumu"
    return ("run", "`axet-code run` altında") if komut == "run" else ("okunamadi", f"aXet alt komutu tanınmadı: {komut!r}")


# ── plan ───────────────────────────────────────────────────────────────────────────────────────────────────────
def plan_yolu(proj: Path) -> Path:
    return proj / TMP_DIZINI / PLAN_ADI


def plan_yaz(proj: Path, r: dict, simdi: float) -> Path:
    p = plan_yolu(proj)
    veri = {"surum": 1, "zaman": simdi, "zaman_iso": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(simdi)),
            "proje": _nc(os.path.realpath(proj)), "gun": r["gun"],
            "adaylar": [{k: a[k] for k in ("yol", "tur", "boyut", "en_yeni_mtime", "kimlik")} for a in r["adaylar"]]}
    gecici = p.with_name(f"{PLAN_ADI}.{os.getpid()}.yaz")
    gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(gecici, p)
    return p


def _plan_oku(proj: Path, simdi: float) -> tuple[Path, dict, int, list[str]]:
    pf = plan_yolu(proj)
    if not pf.is_file():
        raise Red(f'plan yok — önce listele: python "{BETIK}"')
    try:
        plan = json.loads(pf.read_text(encoding="utf-8"))
    except Exception as e:
        raise Red(f"plan okunamadı: {e}")
    if not isinstance(plan, dict) or plan.get("surum") != 1:
        raise Red("plan biçimi tanınmıyor")
    if plan.get("uygulandi"):
        raise Red("plan zaten uygulandı — yeniden listele")
    try:
        yas_dk = (simdi - float(plan["zaman"])) / 60
        gun = int(plan["gun"])
    except Exception:
        raise Red("plan zaman/gün alanı geçersiz")
    if yas_dk > PLAN_OMRU_DK or yas_dk < -5:
        raise Red(f"plan {yas_dk:.0f} dk eski (sınır {PLAN_OMRU_DK} dk) — yeniden listele")
    if gun < 1:
        raise Red("plan gün eşiği geçersiz")
    if plan.get("proje") != _nc(os.path.realpath(proj)):
        raise Red("plan başka bir projeye ait")
    adaylar = plan.get("adaylar")
    if not isinstance(adaylar, list):
        raise Red("plan aday listesi geçersiz")
    # ⛔ Silmeden ÖNCE: tek yol silme alanı dışındaysa TÜM silme reddedilir (elle düzenlenmiş plan).
    yollar = [a.get("yol") if isinstance(a, dict) else None for a in adaylar]
    for y in yollar:
        if not izinli_mi(y):
            raise Red(f"plan yolu silme alanı dışında: {y!r} — hiçbir şey silinmedi")
    return pf, plan, gun, yollar


def sil(proj: Path, simdi: float, kip: str) -> dict:
    calisma, neden = calisma_kipi()
    if calisma == "run":
        raise Red("etkileşimsiz `axet-code run` kipi: kullanıcı onayı alınamaz (soru cevapsız döner, `ask` kuralı "
                  "sormadan geçer) — hiçbir şey silinmedi. Kapanış tablosuna \"bırakıldı\" yaz; silme etkileşimli "
                  "oturumda `%gun-sonu` ile yapılır.")
    if calisma == "okunamadi":
        raise Red(f"çalışma kipi ölçülemedi ({neden}) — ölçülemeyen durum onay sayılmaz, hiçbir şey silinmedi. "
                  "Kullanıcı isterse silmeyi KENDİSİ yapar: kendi açtığı cmd ya da PowerShell penceresinde (Git Bash "
                  "değil), proje kökünde bu betiği önce argümansız (listele), sonra `--sil` ile koşar.")
    kaynak, notlar = izin_kurali(proj)
    if not kaynak:
        raise Red("izin kuralı YOK ya da etkisiz — silme komutuna uyan en uzun aXet bash kuralı `ask` değil. "
                  f"`install.py`'yi yeniden koş (ask desenleri: {', '.join(SIL_IZIN_DESENLERI)})"
                  + (" · " + " · ".join(notlar) if notlar else ""))
    tmp = proj / TMP_DIZINI
    pf, plan, gun, adlar = _plan_oku(proj, simdi)
    if kip != "json":
        print(f"PLAN ({len(adlar)} yol, {pf.name}):")
        for ad in adlar:
            print(f"  .tmp/{ad}")
    planli = {a["yol"]: a for a in plan["adaylar"]}
    kok_rp = os.path.realpath(tmp)
    # ⛔ TAKMA AD REDDİ: plan adı `.tmp`'deki bir girdinin adıyla BİREBİR (büyük/küçük harf duyarlı) aynı olmalı.
    # Windows sondaki noktayı atar (`sap_scratch.` → `sap_scratch`) ve 8.3 kısa adı çözer (`SAP_SC~1`); harf farkı
    # da aynı girdiye çözülür. KORU/çapa/ters bağ denetimleri adla yapıldığı için takma ad onları atlatırdı (bağımsız
    # inceleme 2026-12-15, ölçüldü). Bir girdiye çözülen ama birebir olmayan tek ad → silmenin TAMAMI reddedilir
    # (elle düzenlenmiş plan). Hiçbir girdiye çözülmeyen ad "artık yok" sayılır (liste ile silme arasında kalkmış).
    gercek = {e.name for e in os.scandir(kok_rp)}
    for ad in adlar:
        if ad not in gercek and os.path.lexists(os.path.join(kok_rp, ad)):
            raise Red(f"plan adı {ad!r} .tmp'deki hiçbir girdinin adıyla birebir aynı değil ama bir girdiye çözülüyor "
                      "(takma ad: sondaki nokta / kısa ad / harf farkı) — hiçbir şey silinmedi")
    esik = simdi - gun * 86400
    desenler, metinler, capa_okunan, capa_yok = capa_desenleri(proj)
    okunamayan = [y for y in capa_yok if y.endswith(OKUNAMADI)]
    if okunamayan:
        raise Red(f"iş listesi/devir notu okunamadı: {', '.join(okunamayan)} — açık iş bilinmiyor, hiçbir şey silinmedi")
    yollar = {ad: os.path.join(kok_rp, ad) for ad in adlar if ad in gercek and not adreslenemez_mi(ad)}
    ters, bilgi = ters_bag_taramasi(proj, yollar)
    if bilgi["kismi"]:
        raise Red(f"ters bağ taraması {TERS_GIRDI_TAVANI} girdi tavanına takıldı — kanıt yok, silme yapılmadı")
    if bilgi["okunamayan_bag"]:
        raise Red("hedefi okunamayan bağ var, silinecek girdiye işaret ediyor olabilir: "
                  + " · ".join(bilgi["okunamayan_bag"][:3]) + " — hiçbir şey silinmedi")
    refs, belge_kapsam = belge_referanslari(proj, list(yollar))
    r = {"proje": str(proj), "tmp": str(tmp), "gun": gun, "izin": kaynak, "silinen": [], "kismi": [],
         "atlanan": [], "silinen_bayt": 0, "capa_okunan": capa_okunan, "capa_yok": capa_yok, "ters": bilgi,
         "belge_kapsam": belge_kapsam, "plan": adlar, "tmp_var": True, "calisma_kipi": neden}
    for ad in adlar:
        p = os.path.join(kok_rp, ad)
        if ad not in gercek:
            r["atlanan"].append({"yol": ad, "sebep": "artık yok"})
            continue
        if adreslenemez_mi(ad):
            r["atlanan"].append({"yol": ad, "sebep": WIN32_ADRESLENEMEZ})
            continue
        if not icinde_mi(p, kok_rp):
            r["atlanan"].append({"yol": ad, "sebep": ".tmp dışına çözülüyor"})
            continue
        if koru_mu(ad):
            r["atlanan"].append({"yol": ad, "sebep": "KORU"})
            continue
        kaynak_capa = capali_mi(ad, desenler, metinler)
        if kaynak_capa:
            r["atlanan"].append({"yol": ad, "sebep": f"açık iş çapası ({kaynak_capa})"})
            continue
        if ad in ters:
            r["atlanan"].append({"yol": ad, "sebep": "şu bağ buraya işaret ediyor: " + " · ".join(ters[ad][:3])})
            continue
        try:
            o = olc(p)
        except OSError as e:
            r["atlanan"].append({"yol": ad, "sebep": f"ölçülemedi: {e}"})
            continue
        if o["hata"]:
            r["atlanan"].append({"yol": ad, "sebep": "ölçülemedi (alt girdi okunamadı / adreslenemedi)"})
            continue
        if o["mtime"] >= esik:
            r["atlanan"].append({"yol": ad, "sebep": "plan sonrası değişti (eşikten yeni)"})
            continue
        farkli = [ad_ for ad_, k in (("tür", "tur"), ("boyut", "boyut"), ("en yeni tarih", "en_yeni_mtime"),
                                    ("kimlik", "kimlik"))
                  if planli[ad].get(k) != (o["mtime"] if k == "en_yeni_mtime" else o[k])]
        if farkli:
            r["atlanan"].append({"yol": ad, "sebep": f"plan sonrası değişti ({', '.join(farkli)} plandakiyle aynı değil)"})
            continue
        hatalar: list[str] = []
        baglar: list[str] = []
        bayt = kaldir(p, kok_rp, hatalar, baglar)
        r["silinen_bayt"] += bayt
        kayit = {"yol": ad, "boyut": bayt, "tur": o["tur"], "baglar": baglar, "referans": refs.get(ad, [])}
        if hatalar:
            kayit.update(hata=len(hatalar), ilk=hatalar[0])
            r["kismi"].append(kayit)
        else:
            r["silinen"].append(kayit)
    try:
        plan["uygulandi"] = simdi
        pf.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError as e:
        r.setdefault("not", []).append(f"plan işaretlenemedi: {e}")
    return r


# ── çıktı ──────────────────────────────────────────────────────────────────────────────────────────────────────
def _mb(b: int) -> str:
    return f"{b / 1048576:.1f} MB"


def silme_alani(proj: Path) -> list[str]:
    tmp = os.path.join(os.path.abspath(proj), TMP_DIZINI)
    return [f"SİLME ALANI: {tmp}{os.sep}<ad> (yalnız .tmp'nin doğrudan alt girdileri) — başka yere dokunulmaz",
            "ASLA: .tmp dışındaki her şey · .tmp'nin kendisi · KORU sınıfları (" + ", ".join(koru_desenleri())
            + ") · iş listesi/devir notunda anılanlar · kendisine bağ işaret eden adaylar · bağların HEDEFLERİ "
            "(bağ yalnız bağ olarak kaldırılır)"]


def kapsam(r: dict) -> str:
    capa = (f"çapa dosyaları {len(r['capa_okunan'])} okundu"
            + (f" (yok: {', '.join(r['capa_yok'])})" if r["capa_yok"] else ""))
    bakti = (".tmp kökünün doğrudan alt girdileri (bağların içine girilmedi; bağ yalnız bağ olarak aday)"
             if r.get("tmp_var", True) else ".tmp YOK — bakılacak bir şey yok")
    t = r.get("ters") or {}
    if t.get("koklar") and (t.get("girdi") or t.get("kismi")):
        ters = (f"ters bağ: proje kökü, derinlik {t['derinlik']}, {t['girdi']} girdi / {t['bag']} bağ"
                + (" — KISMİ (tavan)" if t.get("kismi") else "")
                + (f", {t['okunamayan']} okunamadı" if t.get("okunamayan") else "")
                + f", {'/'.join(TERS_ATLANAN_DIZIN)} içine girilmedi")
    else:
        ters = "ters bağ: aday yok, taranmadı"
    return (f"KAPSAM: BAKTI: {bakti} · {capa} · {ters} · {r.get('belge_kapsam', '')} · BAKMADI: .tmp dışındaki "
            "dosyaların silinmesi (hiç), OS TEMP, proje dışındaki bağlar ve derinlik "
            f"{TERS_DERINLIK} ötesi, izlenmeyen .md'lerdeki atıflar, .tmp içeriğinin git'te izlenip izlenmediği, komut metninin yazımı (tırnaklı "
            "--sil, çift boşluk, sekme argv'de görünmez; onay desenine uymaz) · "
            "ONAY: `ask` kuralı `axet-code run` kipinde sormadan onaylar (ölçüldü 1.6.1; bu yüzden --sil o kipte "
            "reddedilir), TUI'de pencere açar (ölçüldü 1.6.1) — asıl onay %gun-sonu'nun ask_user sorusudur")


def _korunan_ozet(r: dict) -> dict:
    oz = {"arac": 0, "capa": 0, "ters-bag": 0, "yeni": 0, "olculemedi": 0}
    for k in r["korunan"]:
        oz[k["sebep"]] = oz.get(k["sebep"], 0) + 1
    return oz


def _tur_metni(tur: str) -> str:
    return {"klasor": "klasör", "dosya": "dosya", "bag": "bağ"}.get(tur, tur)


def listele_yaz(r: dict, kip: str, plan: Path | None, proj: Path) -> None:
    toplam = sum(a["boyut"] for a in r["adaylar"])
    oz = _korunan_ozet(r)
    if kip == "json":
        print(json.dumps({"kip": "listele", "silme_alani": silme_alani(proj), "proje": r["proje"], "tmp": r["tmp"],
                          "gun": r["gun"], "tmp_var": r["tmp_var"], "aday_sayisi": len(r["adaylar"]),
                          "aday_boyut": toplam, "adaylar": r["adaylar"], "korunan": r["korunan"],
                          "korunan_ozet": oz, "plan": str(plan) if plan else None, "capa_okunan": r["capa_okunan"],
                          "capa_yok": r["capa_yok"], "ters": r["ters"], "kapsam": kapsam(r)},
                         ensure_ascii=False, indent=1))
        return
    oz_metin = " · ".join(f"{k} {v}" for k, v in oz.items())
    if kip == "ozet":
        ref = sum(1 for a in r["adaylar"] if a["referans"])
        print(f"gecici_temizlik: SİLME ALANI yalnız {r['tmp']}{os.sep}<ad> · {len(r['adaylar'])} aday · "
              f"{_mb(toplam)} · korunan {len(r['korunan'])} ({oz_metin}) · belge referanslı aday {ref} · eşik "
              f"{r['gun']} gün · plan: {'yazıldı' if plan else 'yazılmadı'} · kapsam: yalnız .tmp (bağ içi yok)")
        return
    print(f"[gecici_temizlik] LİSTELE — proje: {r['proje']} · eşik: {r['gun']} gün (hiçbir şey silinmedi)")
    print(f"ADAY: {len(r['adaylar'])} · toplam {_mb(toplam)}")
    for a in r["adaylar"]:
        tarih = time.strftime("%Y-%m-%d", time.localtime(a["en_yeni_mtime"]))
        ek = f" → {a['hedef']} (yalnız bağ kalkar)" if a["tur"] == "bag" else ""
        print(f"  {_tur_metni(a['tur']):<6} {_mb(a['boyut']):>10}  {tarih}  .tmp/{a['yol']}{ek}")
        if a["referans"]:
            print(f"      kırılacak referans: {', '.join(a['referans'][:5])}"
                  + (f" (+{len(a['referans']) - 5})" if len(a["referans"]) > 5 else ""))
    print(f"KORUNAN: {len(r['korunan'])} ({oz_metin})")
    for k in r["korunan"]:
        if k["sebep"] in ("capa", "olculemedi", "ters-bag"):
            print(f"  {k['sebep']:<10} .tmp/{k['yol']}  — {k['ayrinti']}")
    if plan:  # silme komutu basılmaz: komutu `%gun-sonu` bilir, kullanıcıya hazır komut verilmez
        print(f"PLAN: yazıldı: {plan} ({PLAN_OMRU_DK} dk geçerli)")
    else:
        print("PLAN: yazılmadı (--plan-yok ya da .tmp yok)")
    print(kapsam(r))


def sil_yaz(r: dict, kip: str) -> None:
    if kip == "json":
        print(json.dumps({"kip": "sil", **r, "kapsam": kapsam(r)}, ensure_ascii=False, indent=1))
        return
    print(f"[gecici_temizlik] SİL — proje: {r['proje']} · izin: {r['izin']}")
    print(f"KİP: {r['calisma_kipi']}")
    print(f"SİLİNEN: {len(r['silinen'])} · {_mb(r['silinen_bayt'])}")
    for k in r["silinen"] + r["kismi"]:
        durum = "SİLİNDİ" if "hata" not in k else f"KISMİ ({k['hata']} hata, ilki: {k['ilk']})"
        print(f"  {durum}  .tmp/{k['yol']} · {_mb(k['boyut'])} · {_tur_metni(k['tur'])}")
        for b in k["baglar"][:20]:
            print(f"      BAĞ kaldırıldı, hedef korunarak: {b}")
        if len(k["baglar"]) > 20:
            print(f"      (+{len(k['baglar']) - 20} bağ daha)")
        if k["referans"]:
            print(f"      kırılan referans: {', '.join(k['referans'][:5])}")
    print(f"ATLANDI: {len(r['atlanan'])}")
    for a in r["atlanan"]:
        print(f"  .tmp/{a['yol']}  — {a['sebep']}")
    for n in r.get("not", []):
        print(f"NOT: {n}")
    print(kapsam(r))


# ── giriş ──────────────────────────────────────────────────────────────────────────────────────────────────────
KULLANIM = (f'kullanım: python "{BETIK}" [--project-dir DİZİN] [--gun N] [--json | --ozet] [--plan-yok]\n'
            f"          {SIL_KOMUTU} [--project-dir DİZİN] [--json]\n"
            "          (--sil betikten sonraki İLK argüman olmak ZORUNDA)")


def _argv_coz(argv: list[str]) -> dict:
    a = {"sil": False, "gun": VARSAYILAN_GUN, "kip": "metin", "plan": True, "gun_verildi": False, "proje": None}
    if "--sil" in argv[2:]:
        raise Red("--sil yalnız betikten sonraki İLK argüman olabilir (izin deseni `.py --sil` ile eşleşir): "
                  + SIL_KOMUTU)
    kalan = list(argv[1:])
    if kalan and kalan[0] == "--sil":
        a["sil"] = True
        kalan.pop(0)
    while kalan:
        x = kalan.pop(0)
        if x in ("-h", "--help"):
            print(__doc__)
            raise SystemExit(0)
        if x in ("--json", "--ozet"):
            if a["kip"] != "metin":
                raise Red("--json ve --ozet birlikte verilemez")
            a["kip"] = x[2:]
        elif x == "--plan-yok":
            a["plan"] = False
        elif x == "--gun":
            if not kalan or not kalan[0].isdigit() or int(kalan[0]) < 1:
                raise Red("--gun pozitif tam sayı ister (≥1)")
            a["gun"] = int(kalan.pop(0))
            a["gun_verildi"] = True
        elif x == "--project-dir":
            if not kalan or not kalan[0] or a["proje"] is not None:
                raise Red("--project-dir tek bir dizin ister")
            a["proje"] = kalan.pop(0)
        else:
            raise Red(f"bilinmeyen argüman: {x!r}\n{KULLANIM}")
    if a["sil"] and (a["gun_verildi"] or not a["plan"] or a["kip"] == "ozet"):
        raise Red("--sil yalnız --project-dir ve --json alır (eşik plandan gelir)")
    return a


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    try:
        a = _argv_coz(argv)
        proj = Path(os.path.abspath(a["proje"] or os.getcwd()))
        if a["kip"] == "metin":  # her koşumun BAŞINDA (ön koşul reddinden de önce)
            for s in silme_alani(proj):
                print(s)
        on_kosul(proj)
        simdi = time.time()
        if a["sil"]:
            sil_yaz(sil(proj, simdi, a["kip"]), a["kip"])
            return 0
        r = tara(proj, a["gun"], simdi)
        plan = plan_yaz(proj, r, simdi) if (a["plan"] and r["tmp_var"]) else None
        listele_yaz(r, a["kip"], plan, proj)
        return 0
    except Red as e:
        print(f"[RED] {e}", file=sys.stderr)
        return 2
    except SystemExit:
        raise
    except Exception as e:  # beklenmeyen
        print(f"[HATA] beklenmeyen: {type(e).__name__}: {e}", file=sys.stderr)
        return 1


# ── KORU taraması (tests/test_gecici_temizlik.py kullanır) ────────────────────────────────────────────────────
_TARAMA_YOL_RE = re.compile(r"\.tmp[/\\]+([A-Za-z0-9_.\-]+)")
# `/` biçimi (pathlib) her yerde; `,` biçimi YALNIZ `join(` içinde — yoksa küme literalleri sahte ad üretir.
_TARAMA_JOIN_RE = re.compile(
    r"""(?:["']\.tmp["']\s*/|join\([^()\n]*["']\.tmp["']\s*,)\s*\(?\s*f?["']([^"'\n]*)["'](\s*\+)?""")
_TARAMA_AD_RE = re.compile(r"^[A-Za-z0-9_.\-]+\*?$")
TARAMA_UZANTILARI = ("*.py", "*.ps1", "*.cmd", "*.sh", "*.js", "*.mjs")


def koru_taramasi(kok: Path) -> list[tuple[str, str]]:
    """`scripts/` + `skills/` + `skills-sap/` altındaki betiklerde (`tests` klasörleri hariç) `.tmp/<ad>` ve
    `".tmp" / "<ad>"` literalleri → [(ad ya da önek*, kaynak dosya:satır)]. Değişken dolaylı yollar GÖRÜNMEZ
    (bilinen sınır); Markdown talimatlarındaki `.tmp/` atıfları kullanıcı çıktısıdır, taranmaz."""
    dosyalar: list[Path] = []
    for alt in ("scripts", "skills", "skills-sap"):
        k = kok / alt
        if k.is_dir():
            for uz in TARAMA_UZANTILARI:
                dosyalar += [p for p in k.rglob(uz) if not {"node_modules", "__pycache__", "tests"} & set(p.parts)]
    bulunan: list[tuple[str, str]] = []
    for f in sorted(set(dosyalar)):
        try:
            metin = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = f.relative_to(kok).as_posix()
        for m in _TARAMA_YOL_RE.finditer(metin):
            ad = m.group(1).rstrip(".")
            if ad:
                bulunan.append((ad, f"{rel}:{metin.count(chr(10), 0, m.start()) + 1}"))
        for m in _TARAMA_JOIN_RE.finditer(metin):
            s = m.group(1)
            ad = s[:s.index("{")] + "*" if "{" in s else (s + "*" if m.group(2) else s)
            ad = re.split(r"[/\\]", ad)[0]
            if ad != "*" and _TARAMA_AD_RE.match(ad):
                bulunan.append((ad, f"{rel}:{metin.count(chr(10), 0, m.start()) + 1}"))
    return bulunan


def siniflanmamis(bulunan: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Taramada bulunup SINIFLAMA'da karşılığı olmayan adlar (önek* desenleri birebir aranır)."""
    desenler = {d.casefold() for d, _, _ in SINIFLAMA}
    return [(ad, kaynak) for ad, kaynak in bulunan
            if (ad.casefold() not in desenler if ad.endswith("*") else sinif(ad) is None)]


if __name__ == "__main__":
    sys.exit(main())
