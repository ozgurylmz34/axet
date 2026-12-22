"""Yerel SAP kaynak dosyası → obje adı/tipi ve çekme (pull) kaydının durumu. Kayıtlar SAP yazma araçlarınındır
(`sapadt/pull_state.py`, `sapadt/write_failures.py`); burada yalnız okunur, ağa çıkılmaz."""
import datetime as dt
import os
from pathlib import Path

from _ortak import sap_projesi, sapadt_yolu

# dosya soneki → adt_get object_type adayları (ilk = önerilen komutta kullanılan). Fonksiyon modülü ve tablo/DTEL gibi
# dosya adından tek objeye inmeyen türler bilerek yoktur: ölçülemeyen yerde susulur.
SONEKLER = ((".clas.locals_imp.abap", ("implementations",)), (".clas.locals_def.abap", ("definitions",)),
            (".clas.testclasses.abap", ("testclasses",)), (".clas.macros.abap", ("macros",)),
            (".ccimp.abap", ("implementations",)), (".ccdef.abap", ("definitions",)), (".ccau.abap", ("testclasses",)),
            (".ccmac.abap", ("macros",)), (".clas.abap", ("class",)), (".intf.abap", ("interface",)),
            (".prog.abap", ("program", "include")), (".ddls.asddls", ("cds",)), (".cds", ("cds",)),
            (".ddlx.asddlxs", ("metadataextension",)), (".dcls.asdcls", ("accesscontrol",)),
            (".bdef.asbdef", ("bdef",)), (".bdef", ("bdef",)), (".srvd.srvdsrv", ("servicedefinition",)),
            (".srvd", ("servicedefinition",)))


def obje(yol):
    ad = Path(str(yol).replace("\\", "/")).name
    for sonek, tipler in SONEKLER:
        if ad.lower().endswith(sonek):
            govde = ad[: -len(sonek)]
            if govde and "." not in govde:
                return govde.replace("#", "/").upper(), tipler
    return None, ()


def _zaman(metin):
    z = dt.datetime.fromisoformat(str(metin))
    return z if z.tzinfo else z.replace(tzinfo=dt.timezone.utc)


def durum(ad, tipler, proje):
    """(durum, tip): 'bayat' (SAP'nin çekmeden sonra değiştiği KAYITLI; tip = bayat kaydın tipi) · 'kayitsiz' (çekme kaydı
    yok) · 'olculemedi' · 'kayitli'. Bayat dışında tip ilk adaydır."""
    sapadt_yolu()
    from sapadt import pull_state, write_failures
    hatalar, hata = write_failures._oku(str(proje))
    sonuc = "kayitsiz"
    for tip in tipler:
        kayit, kayit_hatasi = pull_state.kayit_al(ad, tip, str(proje))
        if kayit_hatasi:
            return "olculemedi", tipler[0]
        h = hatalar.get(pull_state.anahtar(ad, tip)) if not hata else None
        if isinstance(h, dict) and h.get("code") == "source_changed_since_pull":
            if not kayit or _zaman(h.get("last_at")) > _zaman(kayit.get("pulled_at")):
                return "bayat", tip
        if kayit:
            sonuc = "kayitli"
    return sonuc, tipler[0]


def dosyanin_projesi(cwd, dosya):
    """Oturumun SAP projesi, yalnız dosya O projenin içindeyse; başka yerdeki aynı adlı dosya için None."""
    proje = sap_projesi(cwd)
    kendi = proje and sap_projesi(os.path.dirname(os.path.abspath(os.path.join(cwd, dosya))))
    return proje if kendi and os.path.samefile(kendi, proje) else None


def cekme_komutu(ad, tip):
    return f"""sap_adt_cli.py adt_get --args-json '{{"name":"{ad}","object_type":"{tip}","include_source":true}}'"""
