"""tool.execute.before — yerel SAP ABAP bağlayıcı paketinin (`abap_*`, 2.3.0) yazan araçlarına kesin yasak EK KATMANI.

Şablonun yazma kapısı (`sapadt/gate.py`) yalnız kendi araçlarını görür; bu paketin araçları ondan geçmez. Kanca her araç
çağrısında koşar ve yalnız `abap_` araçlarında karar verir:
  · transport yaratma / serbest bırakma / silme / sahip ya da kullanıcı değiştirme → ret
  · abapGit pull → ret (hangi objelere yazacağı önceden bilinemez)
  · paket yaratma ya da pakete yazma → ret
  · hedefi müşteri ad alanında OLMAYAN ya da çözülemeyen yazma → ret (karar `ad_politikasi`, kopyası yok)
  · okuma araçları → serbest; pakette olmayan yeni bir `abap_*` aracı → ret (okuma mı yazma mı bilinmiyor)
Araç iki yoldan gelir: kendi adıyla (`mcp_<sunucu>_<araç>`) ya da `call_mcp_tool` `{"tool": …, "input": {…}}` ile.

SINIR: motor, hata veren kancayı yok sayıp aracı koşturur. Bu bir güvenlik kapısı değildir; asıl koruma SAP yetkisi, izin
kuralları ve kural metnidir. Kaynak kodun İÇERİĞİ (ör. standart tabloya doğrudan yazma) burada taranmaz.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _ortak import KLON, calistir, sap_projesi  # noqa: E402

OKUMA = frozenset("""
abapgit_external_info abapgit_list annotation_definitions atc_check_variant atc_contact atc_customizing atc_exempt_proposal
atc_results atc_run atc_users atc_worklists class_components class_hierarchy code_completion ddic_element
ddic_repository_access documentation find_definition find_references get_dump getsourcecode getstructure gettable gettypeinfo
list_dumps package_valuehelp pretty_print quick_fix rap_available rap_schema revisions run_query search syntaxcheckcode
system_users traces_db_access traces_hit_list traces_list traces_list_requests traces_statements transport_list
transport_reference transportinfo unit unit_occurrence_markers
""".split())
KOSULSUZ_RET = {
    "transport_create": "transport request yaratma", "transport_release": "transport serbest bırakma",
    "transport_delete": "transport silme", "transport_set_owner": "transport sahibini değiştirme",
    "transport_add_user": "transport'a kullanıcı ekleme",
    "abapgit_pull": "abapGit pull (hangi objelere yazacağı önceden bilinemez)",
}
# Yazan ama SAP objesi/transport/paket değiştirmeyen araçlar: kanca karışmaz, motorun izin sorusu geçerlidir.
KARISMAZ = frozenset({"abapgit_stage_push", "abapgit_switch_branch", "abapgit_unlink", "atc_change_contact",
                      "atc_request_exemption", "traces_delete"})
URL_ALANI = {"setsourcecode": "objSourceUrl", "delete_object": "objectUrl", "activate": "objectUrl", "lock": "objectUrl",
             "unlock": "objectUrl", "refactor_rename": "objectUrl", "refactor_extract_method": "objectUrl"}
AD_ALANI = {"run_class": "className", "publish_service_binding": "name", "unpublish_service_binding": "name",
            "rap_publish_service": "srvbName"}
BILINEN = OKUMA | KARISMAZ | set(KOSULSUZ_RET) | set(URL_ALANI) | set(AD_ALANI) | {"createobject", "abapgit_link"}
# ADT yol öneki → sonraki parça objenin adıdır. Listede olmayan yol "çözülemedi" sayılır.
YOLLAR = tuple(tuple(y.split("/")) for y in (
    "oo/classes oo/interfaces programs/programs programs/includes functions/groups ddic/ddl/sources ddic/ddlx/sources "
    "ddic/ddla/sources ddic/srvd/sources ddic/tables ddic/structures ddic/dataelements ddic/domains ddic/tabletypes "
    "ddic/views ddic/typegroups ddic/lockobjects/sources ddic/lockobjects acm/dcl/sources bo/behaviordefinitions "
    "businessservices/bindings messageclass enhancements/enhoxhb enhancements/enhoxhh enhancements/enhsxsb").split())


def arac_adi(ham):
    """(kısa ad, bu paketin aracı mı). `mcp_pack_sap-abap_abap_getsourcecode` → ('getsourcecode', True)."""
    ad = str(ham or "").strip().lower()
    for kisa in sorted(BILINEN, key=len, reverse=True):
        if ad == "abap_" + kisa or ad.endswith("_abap_" + kisa):
            return kisa, True
    if ad.startswith("abap_") or "sap-abap_abap_" in ad:
        return ad.rsplit("sap-abap_", 1)[-1][len("abap_"):], True
    return ad, False


def url_hedefi(url, unquote):
    """ADT adresi → ([(ad, tip)], hata). Hata doluysa hedef çözülemedi."""
    yol = str(url or "").split("?")[0].split("#")[0].strip()
    if "://" in yol:
        yol = "/" + yol.split("://", 1)[1].partition("/")[2]
    kok = "/sap/bc/adt/"
    if not yol.lower().startswith(kok):
        return [], "adres /sap/bc/adt/ ile başlamıyor"
    p = yol[len(kok):].rstrip("/").split("/")
    for x in map(unquote, p):
        # Çözülmüş parçada `/` yalnız `/ACME/CL_X` biçiminde olur; kalan `%` çift kodlamadır.
        if x in ("", ".") or ".." in x or "\\" in x or "%" in x or ("/" in x and not re.fullmatch(r"/[^/]+/[^/]+", x)):
            return [], "adres biçimi bozuk"
    kucuk = [x.lower() for x in p]
    if kucuk[0] in ("packages", "cts"):
        return [], "paket ya da transport adresi"
    for onek in YOLLAR:
        n = len(onek)
        if tuple(kucuk[:n]) == onek and len(p) > n:
            ad = unquote(p[n]).upper()
            hedefler = [(include_adi(ad) if onek == ("programs", "includes") else ad,
                         "enqu" if "lockobjects" in onek else None)]
            if onek == ("functions", "groups") and len(p) > n + 2 and kucuk[n + 1] in ("fmodules", "includes"):
                alt = unquote(p[n + 2]).upper()
                hedefler.append((include_adi(alt) if kucuk[n + 1] == "includes" else alt, None))
            return hedefler, ""
    return [], "tanınmayan adres türü"


def include_adi(ad):
    """Müşteri fonksiyon grubunun include'u grup adıyla denetlenir: LZFG… → ZFG…"""
    return ad[1:] if ad[:2] in ("LZ", "LY") else ad


def adsiz_karar(kisa, girdi):
    """Obje adına bakmadan verilen karar: ret nedeni · '' = karışmaz · None = ada bakılmalı."""
    if kisa in OKUMA or kisa in KARISMAZ:
        return ""
    if kisa in KOSULSUZ_RET:
        return KOSULSUZ_RET[kisa] + " aXet'ten yapılmaz; kullanıcı SAP'de yapar"
    if kisa not in BILINEN:
        return f"abap_{kisa} bu şablonun tanımadığı yeni bir araç; okuma mı yazma mı olduğu bilinmiyor"
    if kisa == "createobject" and str(girdi.get("objtype") or "").strip().upper().startswith("DEVC"):
        return "paket yaratma aXet'ten yapılmaz; kullanıcı SAP'de yapar"
    return None


def karar(kisa, girdi, politika):
    """Hedef adlarına göre ret nedeni ('' = karışmaz)."""
    if kisa in URL_ALANI:
        hedefler, hata = url_hedefi(girdi.get(URL_ALANI[kisa]), politika._unquote)
        if hata:
            return f"yazılacak obje adresten çözülemedi ({hata})"
        if kisa == "activate":
            ad = str(girdi.get("objectName") or "").strip().upper()
            hedefler.append((include_adi(ad), hedefler[0][1]))
    elif kisa in AD_ALANI:
        hedefler = [(girdi.get(AD_ALANI[kisa]), None)]
    elif kisa == "abapgit_link":
        hedefler = [(girdi.get("packageName"), "paket")]
    else:   # createobject
        tip = str(girdi.get("objtype") or "").strip().upper()
        ad, ust, paket = (str(girdi.get(x) or "").strip().upper() for x in ("name", "parentName", "devclass"))
        if tip in ("FUGR/I", "FUGR/FF"):        # üst = fonksiyon grubu
            hedefler = [(ust, None)] + [(paket, "paket")] * bool(paket)
            if tip == "FUGR/FF":
                hedefler.append((ad, None))
            elif len(ad) > 3:                   # kısa ad (TOP, F01) gruptan türetilir; tam ad ayrıca denetlenir
                hedefler.append((include_adi(ad), None))
        else:
            hedefler = [(ad, "enqu" if tip.startswith("ENQU") else None)]
            hedefler += [(x, "paket") for x in (paket, ust) if x] or [("", "paket")]
    for ad, tip in hedefler:
        ad = str(ad or "").strip()
        if tip == "paket" and ad.startswith("$"):
            continue   # yerel paket ($TMP)
        if not politika.musteri_adi_mi(ad, tip):
            return f"{ad or '(ad yok)'} müşteri ad alanında değil: standart obje{politika.red_gerekcesi(ad)}"
    return ""


def is_(yuk):
    arac = yuk.get("tool") if isinstance(yuk.get("tool"), dict) else {}
    ad, girdi = arac.get("name"), arac.get("input")
    if str(ad or "").lower() == "call_mcp_tool" and isinstance(girdi, dict):
        ad, girdi = girdi.get("tool"), girdi.get("input")
    kisa, bizim = arac_adi(ad)
    if not bizim:
        return None
    if isinstance(girdi, str):
        import json
        try:
            girdi = json.loads(girdi)
        except ValueError:
            girdi = {}
    girdi = girdi if isinstance(girdi, dict) else {}
    neden = adsiz_karar(kisa, girdi)   # önce: ad politikası yüklenemese de koşulsuz yasak reddedilir
    if neden is None:
        proje = sap_projesi(yuk.get("cwd"))
        # ad_politikasi projeyi bu değişkenden okur; kancanın kendi çalışma klasörü motorun ayar köküdür, proje değildir.
        os.environ["AXET_SAP_PROJECT_DIR"] = str(proje or yuk.get("cwd") or os.getcwd())
        sys.path.insert(0, str(KLON / "skills-sap" / "sap-adt-foundation" / "scripts" / "sapadt" / "lib" / "utils"))
        import ad_politikasi
        neden = karar(kisa, girdi, ad_politikasi)
    if not neden:
        return None
    return {"decision": "block", "reason": (
        f"Kesin yasak (şablon kancası, ek katman): {neden}. Aynı işlemi başka araçla deneme. Müşteri objesine yazmak için "
        "şablonun kapılı aracını kullan (%sap-adt-foundation); yasak bir işlemse kullanıcıya açıkla ve ondan iste.")}


if __name__ == "__main__":
    calistir("sap_baglayici", is_, on_eleme=b"abap_")
