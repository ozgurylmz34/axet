# -*- coding: utf-8 -*-
"""Ekran üreteci kiti (`sap-classic-abap/templates/screen-gen/`) — statik tutarlılık. SAP'ye bağlanmaz.

Ölçülen: FM imzası ↔ belge tablosu ↔ araç · Z/Y ve kip korumasının ilk yan etkili çağrıdan ÖNCE durması (`EV_RC=302`) ·
`WRITE` yolunda hedef programın menülerinin geri yazılması · donör ikilisi · metin havuzu ↔ `TEXT-mNN` · belgedeki satır atıfları.
KAPSAM — bakılmayanlar: FM'in SAP'de derlendiği ve çalışma anındaki davranışı (kit SAP'de derlenmedi — DOĞRULANMADI).
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
KLASIK = SKILLS / "sap-classic-abap"
KIT = KLASIK / "templates" / "screen-gen"
SCRIPTS = SKILLS / "sap-adt-foundation" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

YAN_ETKILI = ("RPY_DYNPRO_INSERT", "RS_SCRP_DELETE", "RS_CUA_INTERNAL_WRITE", "RS_CUA_GENERATE")


def _oku(yol: Path) -> str:
    return yol.read_text(encoding="utf-8")


def _kod(metin: str) -> str:
    """Yorum satırları boşaltılır (satır numaraları korunur), satır sonu yorumu kesilir, büyük harf."""
    out = []
    for s in metin.splitlines():
        if s.startswith("*") or s.lstrip().startswith('"'):
            s = ""
        out.append(re.sub(r'\s"\s.*$', "", s).upper().rstrip())
    return "\n".join(out)


FM = _oku(KIT / "ZBC000_FM_SCREEN_GEN.func.abap")
KOD = _kod(FM)
SATIRLAR = FM.splitlines()
KILAVUZ = _oku(KLASIK / "references" / "screen-gen-kit.md")


def _fm_imzasi() -> dict:
    """{PARAMETRE: (TİP, VARSAYILAN|None)} — `FUNCTION … .` bildiriminden."""
    bildirim = KOD[:re.search(r"OPTIONAL\.\s*$", KOD, re.M).end()]
    imza = {}
    for s in bildirim.splitlines():
        m = re.match(r"\s*(?:VALUE\((\w+)\)|(IT_\w+))\s+TYPE\s+([\w-]+)(?:\s+DEFAULT\s+('[^']*'))?", s)
        if m:
            imza[m.group(1) or m.group(2)] = (m.group(3), m.group(4))
    return imza


def _belge_imzasi() -> dict:
    blok = re.search(r"<!-- FM-IMZA: ZBC000_FM_SCREEN_GEN -->(.*?)<!-- /FM-IMZA -->", KILAVUZ, re.S).group(1)
    imza = {}
    for s in blok.splitlines():
        m = re.match(r"\| `(\w+)` \| `([\w-]+)`[^|]*\| ([^|]*)\|", s)
        if m:
            d = re.match(r"`('[^']*')`", m.group(3).strip())
            imza[m.group(1)] = (m.group(2).upper(), d.group(1).upper() if d else None)
    return imza


class ImzaTest(unittest.TestCase):
    def test_kit_imza_belge_tablosuyla_ayni(self):
        fm = _fm_imzasi()
        self.assertEqual(16, len(fm), sorted(fm))
        self.assertEqual(fm, _belge_imzasi())

    def test_kit_arac_yalniz_imzadaki_parametreleri_gonderir(self):
        kaynak = _oku(SCRIPTS / "sapadt" / "tools" / "screen.py")
        gonderilen = set(re.findall(r'\("(IV_\w+)"', kaynak)) | set(re.findall(r"<(IT_\w+)>", kaynak))
        self.assertEqual({p for p in _fm_imzasi() if p.startswith(("IV_", "IT_"))}, gonderilen)

    def test_kit_yapi_alanlari_arac_sirasiyla_ayni(self):
        from sapadt.tools import screen
        for ad, sira in (("BUTTON", screen.BUTTON_ORDER), ("FIELD", screen.FIELD_ORDER)):
            ddl = _oku(KIT / f"ZBC000_S_SCREEN_{ad}.structure.ddl")
            alanlar = re.findall(r"(?m)^\s+(\w+)\s*:\s*\w+;", ddl)
            self.assertEqual(sorted(sira), sorted(a.upper() for a in alanlar), ad)


class KipKorumasiTest(unittest.TestCase):
    def test_kit_302_dali_yan_etkili_cagridan_once_ve_doner(self):
        m = re.search(r"L_MODE = TO_UPPER\( IV_MODE \)\.\s+IF L_MODE IS INITIAL\.\s+L_MODE = 'WRITE'\.\s+ENDIF\.\s+"
                      r"IF (L_MODE <> .*?)\.\s+EV_RC = 302\.(.*?)ENDIF\.", KOD, re.S)
        self.assertIsNotNone(m, "IV_MODE büyük harfe çevrilip beyaz listeyle EV_RC=302 dönmüyor")
        self.assertEqual({"WRITE", "READ", "DELETE", "CUA_READ", "MENU"}, set(re.findall(r"<> '(\w+)'", m.group(1))))
        self.assertNotIn(" OR ", m.group(1))
        self.assertRegex(m.group(2), r"(?m)^\s*RETURN\.$")
        ilk = min(KOD.index(f"CALL FUNCTION '{f}'") for f in YAN_ETKILI)
        self.assertLess(KOD.index("EV_RC = 301."), m.start(), "Z/Y koruması kip denetiminden önce olmalı")
        self.assertLess(m.end(), ilk)

    def test_kit_ham_iv_mode_ile_dallanma_yok(self):
        self.assertEqual([], re.findall(r"IF IV_MODE\b.*", KOD))

    def test_kit_arac_yazan_ek_kipleri_agdan_once_reddeder(self):
        """`MENU` SAP'ye yazar, araca bilerek açılmadı."""
        from sapadt.tools import screen
        self.assertEqual(("WRITE", "READ", "DELETE"), screen.MODLAR)
        self.assertEqual("mode_invalid", screen.rc_bandi(302, False)[0])
        self.assertIn("`adt_screen_generate` bu iki kipi **göndermez**", KILAVUZ)

    def test_kit_menu_sinyali_ayristirilir(self):
        from sapadt.tools import screen
        s = screen.mesaj_sinyalleri("; cua_merge=ok kept_status=1 kept_title=1 menu_kept=2 stat_menu=1; DIKKAT: 1 menu")
        self.assertEqual("menu_kept=2 stat_menu=1", s["menu"])
        self.assertEqual(["DIKKAT: 1 menu"], s["dikkat"])
        self.assertIsNone(screen.mesaj_sinyalleri("cua_merge=ok kept_status=1")["menu"])


class MenuKorumasiTest(unittest.TestCase):
    def setUp(self):
        self.yol = KOD[KOD.index("IF L_MODE = 'DELETE'."):]
        self.temizle = self.yol.index("REFRESH: MEN, MTX, BUT.")
        self.yaz = self.yol.index("CALL FUNCTION 'RS_CUA_INTERNAL_WRITE'")

    def _arada(self, ifade: str) -> int:
        i = self.yol.find(ifade)
        self.assertNotEqual(-1, i, f"yok: {ifade}")
        self.assertTrue(self.temizle < i < self.yaz, f"REFRESH ile WRITE arasında değil: {ifade}")
        return i

    def test_kit_hedef_menuleri_refresh_sonrasi_write_oncesi_geri_yazilir(self):
        for ifade in ("APPEND LINES OF O_MEN TO MEN.", "APPEND LINES OF O_MTX TO MTX.",
                      "ADM-MENCODE = O_ADM-MENCODE."):
            self._arada(ifade)

    def test_kit_eski_menu_cubugu_silinmeden_once_okunur_ve_tasinir(self):
        oku = self._arada("READ TABLE O_STA INTO DATA(LS_M_OLD) WITH KEY CODE = L_STATUS.")
        topla = self._arada("APPEND LS_M_OACT TO LT_M_KEEP.")
        sil = self._arada("DELETE O_STA  WHERE CODE   = L_STATUS.")
        tasi = self._arada("MENUCODE = LS_M_KEEP-MENUCODE ) TO ACT.")
        self.assertTrue(oku < topla < sil < tasi, (oku, topla, sil, tasi))

    def test_kit_menu_izi_mesajda(self):
        self.assertIn("MENU_KEPT={ L_MENU_KEPT } STAT_MENU={ L_STAT_MENU }", self.yol[self.yaz:])


class DonorVeMetinTest(unittest.TestCase):
    def test_kit_varsayilan_donor_legacy_ikiliyle_ayni(self):
        sabit = dict(re.findall(r"(C_(?:DEF_SRC|LEGACY)_\w+)\s+TYPE\s+[\w-]+\s+VALUE\s+'(\w+)'", KOD))
        self.assertEqual({"C_LEGACY_PROG": "SAPLKKBL", "C_LEGACY_STATUS": "STANDARD",
                          "C_DEF_SRC_PROG": "SAPLKKBL", "C_DEF_SRC_STATUS": "STANDARD"}, sabit)
        self.assertEqual("'STANDARD'", _fm_imzasi()["IV_SRC_STATUS"][1])

    def test_kit_metin_havuzu_koddaki_sembollerle_ayni(self):
        dosya = _oku(KIT / "ZBC000_FG_SCREEN_GEN.textpool.txt")
        girisler = re.findall(r"(?m)^@MaxLength:(\d+)\n(\w{3})=(.+)$", dosya)
        self.assertEqual(set(re.findall(r"TEXT-(M\d\d)", KOD)), {k for _n, k, _t in girisler})
        self.assertEqual(7, len(girisler))
        for n, k, t in girisler:
            self.assertLessEqual(len(t), int(n), k)

    def test_kit_arti_esit_kullanmaz(self):
        """`+=` ve SELECT listesinde `@abap_true` yeni ABAP sürümü ister; kit `ecc` profilinde de kurulur."""
        self.assertNotIn("SELECT SINGLE @", KOD)
        self.assertEqual([], [s for s in KOD.splitlines() if re.search(r"\w\s+[-+*/]=\s", s)])

    def test_kit_belgedeki_satir_atiflari_tutar(self):
        for atif, parca in ((":359-364", "iv_src_status = c_def_src_status."), (":365", "l_legacy_donor = COND"),
                            (":123-124", "c_legacy_status TYPE"), (":376-379", "ELSE l_legacy_donor"),
                            (":1083-1086", "WHEN '12'. <p>-funcode = 'CANCEL'."), (":1111", "IF l_nav_remap = abap_true."),
                            (":1590", "nav_remap=ON(F3"), (":986-995", "DONOR STATUS BULUNAMADI")):
            self.assertIn(f"`{atif}`", KILAVUZ)
            u = [int(x) for x in atif[1:].split("-")]
            self.assertIn(parca, "\n".join(SATIRLAR[u[0] - 1:u[-1]]), atif)
        tablo = KILAVUZ[KILAVUZ.index("## 8."):KILAVUZ.index("**Donör tutarlılık analizi")]
        for no, parca in ((12, "DEFAULT 'STANDARD'"), (130, "c_def_src_status"), (280, "kesin yasak A"),
                          (361, "IF iv_src_status IS INITIAL."), (497, "lv_menu_cnt = lv_menu_cnt + 1."),
                          (472, "SELECT SINGLE task~trkorr INTO lv_menu_req"), (1631, "ve menuleri SILINDI")):
            self.assertRegex(tablo, rf"\n\| (?:{no}|{no - 1}-\d+) \|")
            self.assertIn(parca, SATIRLAR[no - 1], no)


if __name__ == "__main__":
    unittest.main()
