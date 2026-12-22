#!/usr/bin/env python3
"""Şablonun aXet.code kancalarını (hook) kullanıcının global ayarındaki `hooks` bölümüne yazar, eşitler, kaldırır.

Tanım tablosu TEK yerdedir: `config/kancalar.json`. Bu modülü install.py (kur · `--paketler` · `--uninstall`) ve doctor.py
kullanır; yeni kanca eklemek için onlara kod eklenmez.

Komut biçimi (`komut()`) — iki ölçüme dayanır (aXet.code 1.6.1, `run` kipi, 2026-12-22):
  · Motor `command` metnini yalnız BOŞLUKTAN böler, tırnağı tanımaz: `python "C:/bos luk/k.py"` açılamadı. Bu yüzden yol
    yüzde-kodlanır ve komutun hiçbir parçasında boşluk yoktur.
  · Python betiği bulamayınca 2 ile çıkar; motor 2'yi "engelle" sayar ⇒ klon taşınır ya da silinirse HER mesaj reddedilirdi
    (ölçüldü: "prompt blocked by hook"). Betik bu yüzden `-c` içinden `run_path` ile açılır: dosya yoksa çıkış 1 olur ve
    motor kancayı yok sayar (ölçüldü).

Sahiplik: `ONEK` ile başlayan id VE komutta bir klonun `/scripts/kancalar/` yolu. İkisini birden taşımayan kayıt
kullanıcınındır; dokunulmaz. Kayıt başka ve HÂLÂ VAR olan bir klonu gösteriyorsa da dokunulmaz (aynı id iki kez yazılmaz).
`hooks_enabled` hiçbir kipte değiştirilmez: kullanıcının kapattığı kanca kapalı kalır.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import quote, unquote

import ajan_kurulum as ak

AXET_HOME = Path(__file__).resolve().parents[1]
TABLO = AXET_HOME / "config" / "kancalar.json"
BETIK_DIZINI = AXET_HOME / "scripts" / "kancalar"
ONEK = "axet-sablon-"
OLAYLAR = ("session.start", "response.before", "response.step", "response.after", "tool.execute.before",
           "tool.execute.after", "compact.before")
_ID = re.compile(r"^axet-sablon-[a-z0-9]+(?:-[a-z0-9]+)*$")
_YOL = re.compile(r"unquote\('([^']+)/scripts/kancalar/([^'/]+)'\)")


class TabloHatasi(ValueError):
    pass


def tablo_oku(yol: Path | None = None) -> list[dict]:
    """Tanım tablosu; biçim hatasında TabloHatasi (yarım tablo kurulmaz)."""
    try:
        kayitlar = json.loads((yol or TABLO).read_text(encoding="utf-8"))["kancalar"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise TabloHatasi(f"{(yol or TABLO).name} okunamadı ({type(exc).__name__}: {exc})") from exc
    gorulen: set[str] = set()
    for k in kayitlar:
        kid = k.get("id")
        if not isinstance(kid, str) or not _ID.match(kid) or kid in gorulen:
            raise TabloHatasi(f"geçersiz ya da yinelenen kanca id: {kid!r}")
        gorulen.add(kid)
        if k.get("olay") not in OLAYLAR:
            raise TabloHatasi(f"{kid}: bilinmeyen olay {k.get('olay')!r}")
        if not isinstance(k.get("betik"), str) or not re.fullmatch(r"[a-z0-9_]+\.py", k["betik"]):
            raise TabloHatasi(f"{kid}: geçersiz betik {k.get('betik')!r}")
        if k.get("tools") and not k["olay"].startswith("tool.execute."):
            raise TabloHatasi(f"{kid}: `tools` yalnız tool.execute.* olaylarında kullanılır")
        if ak.surum_coz(k.get("asgari_motor")) is None:
            raise TabloHatasi(f"{kid}: asgari_motor okunamadı")
    return kayitlar


def komut(betik: str, klon: Path | None = None) -> str:
    yol = quote(f"{(klon or AXET_HOME).as_posix()}/scripts/kancalar/{betik}", safe="/:")
    return ("python -I -S -X utf8 -c __import__('runpy').run_path(__import__('urllib.parse').parse.unquote('"
            + yol + "'),run_name='__main__')")


def ayar_kaydi(k: dict) -> dict:
    kayit = {"id": k["id"], "command": komut(k["betik"]), "description": k.get("aciklama", "")}
    if k.get("timeout"):
        kayit["timeout"] = k["timeout"]
    if k.get("tools"):
        kayit["tools"] = list(k["tools"])
    return kayit


def kuran_klon(kayit: object) -> str | None:
    """Şablon kancasıysa kuran klonun yolu, değilse (kullanıcının kancası) None."""
    if not isinstance(kayit, dict) or not str(kayit.get("id") or "").startswith(ONEK):
        return None
    m = _YOL.search(str(kayit.get("command") or ""))
    return unquote(m.group(1)) if m else None


def sahiplik(kayit: object) -> str:
    """'kullanici' · 'bu' · 'baska' (başka, hâlâ var olan klon) · 'sahipsiz' (kuran klon artık yok)."""
    klon = kuran_klon(kayit)
    if klon is None:
        return "kullanici"
    return ak.sahiplik(f"{ak.İŞARET} {klon}/agents/x.md -->")  # aynı klon-varlık ölçümü (kopuk disk ≠ silinmiş klon)


def bolum(cfg: dict) -> dict | None:
    """`hooks` bölümü; yoksa {}. Beklenen biçimde değilse None (dokunulmaz). `null` boş sayılır: aksi
    hâlde tek bir null olay, kaldırmada bütün şablon kancalarını ayarda bırakırdı."""
    h = {} if cfg.get("hooks") is None else cfg["hooks"]
    return h if isinstance(h, dict) and all(v is None or isinstance(v, list) for v in h.values()) else None


def istenen(sap: bool, motor: tuple[int, int, int] | None) -> list[dict]:
    """Bu makineye kurulacak kancalar. Motor sürümü ölçülemediyse hiçbiri (eski motor `hooks` alanını tanımaz)."""
    if motor is None:
        return []
    return [k for k in tablo_oku() if (sap or not k.get("sap")) and motor >= ak.surum_coz(k["asgari_motor"])]


def uygula(cfg: dict, kancalar: list[dict]) -> dict:
    """`cfg`deki şablon kancalarını `kancalar` kümesine eşitler (boş liste = kaldır). Kullanıcının kayıtları, sırası ve
    `hooks_enabled` değişmez. Dönüş: {"eklenen","guncellenen","ayni","kaldirilan","baska"} → id listeleri."""
    rapor: dict = {"eklenen": [], "guncellenen": [], "ayni": [], "kaldirilan": [], "baska": []}
    hooks = bolum(cfg)
    if hooks is None:
        raise TabloHatasi("global ayardaki `hooks` bölümü beklenen biçimde değil (olay → liste)")
    hedef = {k["id"]: (k["olay"], ayar_kaydi(k)) for k in kancalar}
    kalan = dict(hedef)
    for olay in list(hooks):
        yeni = []
        for kayit in hooks[olay] or []:
            sah = sahiplik(kayit)
            if sah == "kullanici":
                yeni.append(kayit)
                continue
            kid = kayit["id"]
            if sah == "baska":
                rapor["baska"].append(kid)
                kalan.pop(kid, None)
                yeni.append(kayit)
            elif kid in kalan and kalan[kid][0] == olay:
                yeni.append(kalan.pop(kid)[1])   # yerinde güncelle: sıra korunur, ikinci kurulum aynı metni üretir
                rapor["ayni" if yeni[-1] == kayit else "guncellenen"].append(kid)
            elif kid not in hedef:
                rapor["kaldirilan"].append(kid)
        if yeni:
            hooks[olay] = yeni
        elif hooks[olay]:
            del hooks[olay]
    for kid, (olay, kayit) in kalan.items():
        hooks[olay] = [*(hooks.get(olay) or []), kayit]
        rapor["eklenen"].append(kid)
    if hooks:
        cfg["hooks"] = hooks
    elif rapor["kaldirilan"]:
        cfg.pop("hooks", None)
    return rapor


def ozet(rapor: dict) -> str:
    adlar = (("eklenen", "eklendi"), ("guncellenen", "güncellendi"), ("ayni", "güncel"), ("kaldirilan", "kaldırıldı"),
             ("baska", "başka klonun (dokunulmadı)"))
    return " · ".join(f"{ad} {len(rapor[k])}" for k, ad in adlar if rapor[k]) or "kanca yok"


def motor_mesaji(motor: tuple[int, int, int] | None, sap: bool) -> str:
    """Kurulamayan kancaların nedeni; '' = hepsi kurulabilir."""
    tablo = [k for k in tablo_oku() if sap or not k.get("sap")]
    if motor is None:
        return "aXet.code sürümü ölçülemedi, kancalar yazılmadı (aXet'te %guncelle yeniden dener)"
    eski = [k for k in tablo if motor < ak.surum_coz(k["asgari_motor"])]
    if not eski:
        return ""
    gerek = ak.surum_metni(max(ak.surum_coz(k["asgari_motor"]) for k in eski))
    return (f"aXet.code {ak.surum_metni(motor)} < {gerek}: {len(eski)} kanca kurulmadı; bugünkü yöntem (kural metni ve "
            f"skill'ler) sürer. aXet.code {gerek} ya da üstüne yükselince %guncelle kancaları kurar")
