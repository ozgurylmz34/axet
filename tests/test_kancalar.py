# -*- coding: utf-8 -*-
"""aXet kancaları: tanım tablosu, global ayara yazma/kaldırma (kanca_kurulum, install.py), doctor ve kanca betikleri.

Betikler gerçek giriş noktasından çağrılır: tablodan üretilen `command` metni motorun yaptığı gibi BOŞLUKTAN bölünür ve
yük stdin'den verilir. Motorun kendisi çalıştırılmaz (sürümü sahte `axet-code` söyler); motor davranışı ölçümleri
docs/kancalar.md'dedir. Yazılan durum/tanı dosyaları test klasörüne yönlendirilir (AXET_KANCA_VERI, LOCALAPPDATA)."""
from __future__ import annotations

import copy
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from _helpers import AXET_HOME, GeciciTest

sys.path.insert(0, str(AXET_HOME / "scripts"))
sys.path.insert(0, str(AXET_HOME / "scripts" / "kancalar"))
import is_alim  # noqa: E402
import kanca_kurulum as kk  # noqa: E402
import sap_baglayici  # noqa: E402

KULLANICI = {"id": "team-style", "command": "python C:/ekip/stil.py", "timeout": 5}
OLUMLU = """
Bu ekrana müşteri adı kolonu koyalım|Rapora teslimat tarihi alanını ekler misin|Sipariş raporuna yeni bir kolon ekle
Satış siparişi için yeni rapor lazım|Müşteri kodunu da raporda görelim|ZSD001 raporunda tutar alanını düzelt
Seçim ekranına depo filtresi eklenmesi gerekiyor|FS geldi, başlayabiliriz|Ekrandaki butonun metnini değiştirelim
CDS view'a para birimi alanı eklensin|OData servisine yeni alan ekleyebilir misin|Fatura çıktısına vergi numarası gelsin
Tabloya açıklama alanı ilave edelim|ALV'ye toplam satırı koyar mısın|Raporu revize edelim, tarih aralığı zorunlu olsun
Kolon başlığı yanlış, düzeltir misin|Raporda silinen kalemler gelmesin|Ambalaj bilgisi de servisten dönsün
Kullanıcı bazlı yetki kontrolü eklenecek|kullanici ekranina yeni alan ekle|Satıcı ekranında arama yardımı çalışsın
Rapor neden boş geliyor? Bir de müşteri kolonu ekleyelim
"""
OLUMSUZ = """
Bu rapor nasıl çalışıyor?|ZSD001 raporu hangi tabloları okuyor|Teslimat raporu neden boş geliyor|Bu sınıfı özetle
Program dump alıyor, sebebini bul|CDS view ne demek açıklar mısın|Sipariş tablosundaki alanları listele
Rapora kolonu ekledin mi|Dünkü değişiklik canlıya eklendi mi|Bu alan nasıl eklenir|Kodu commit et ve push yap
README dosyasını güncelle|VBAK tablosunda hangi alanlar var|Hangi kullanıcılar bu ekranı kullanıyor|Tamam devam et
Servis çalışıyor mu kontrol et|Bu programı kim değiştirmiş|Rapor hakkında kısa bir özet yaz|Servisin adresi neydi
Rapor üzerinde çalışıyorsun değil mi|Bu servisi test edelim|Rapor sonuçlarını Excel'e aktardım|%recall rapor kolon ekle
"""


def satirlar(metin: str) -> list[str]:
    return [p.strip() for p in re.split(r"[|\n]", metin) if p.strip()]


class TabloTest(unittest.TestCase):
    def test_tablo_gecerli_ve_her_betik_var(self):
        for k in kk.tablo_oku():
            with self.subTest(k["id"]):
                self.assertTrue((kk.BETIK_DIZINI / k["betik"]).is_file())
                self.assertGreaterEqual(kk.ak.surum_coz(k["asgari_motor"]), (1, 6, 1))
                self.assertTrue(k["aciklama"])

    def test_her_betik_tabloda(self):
        tablodaki = {k["betik"] for k in kk.tablo_oku()}
        self.assertEqual({p.name for p in kk.BETIK_DIZINI.glob("*.py") if not p.name.startswith("_")}, tablodaki)

    def test_komutta_bosluk_yolu_bolmez(self):
        komut = kk.komut("is_alim.py", Path("C:/bos luk/şablon"))
        self.assertEqual(len(komut.split(" ")), 7)
        self.assertEqual(kk.kuran_klon({"id": "axet-sablon-x", "command": komut}), "C:/bos luk/şablon")

    def test_belge_her_kancayi_anlatir(self):
        belge = (AXET_HOME / "docs" / "kancalar.md").read_text(encoding="utf-8")
        for k in kk.tablo_oku():
            self.assertIn(k["id"], belge)


class UygulaTest(unittest.TestCase):
    def setUp(self):
        self.hepsi = kk.istenen(True, (9, 0, 0))

    def test_kullanici_kancasi_ve_secimi_korunur_idempotent(self):
        cfg = {"hooks": {"response.before": [KULLANICI]}, "hooks_enabled": {self.hepsi[0]["id"]: False}}
        once = copy.deepcopy(cfg)
        kk.uygula(cfg, self.hepsi)
        self.assertEqual(cfg["hooks"]["response.before"][0], KULLANICI)
        self.assertEqual(cfg["hooks_enabled"], once["hooks_enabled"])
        ilk = json.dumps(cfg)
        rapor = kk.uygula(cfg, self.hepsi)
        self.assertEqual(json.dumps(cfg), ilk)
        self.assertEqual(len(rapor["ayni"]), len(self.hepsi))
        kk.uygula(cfg, [])
        self.assertEqual(cfg, once)

    def test_sahte_onekli_kullanici_kancasi_kaldirilmaz(self):
        cfg = {"hooks": {"response.before": [{"id": "axet-sablon-benim", "command": "python C:/x/y.py"}]}}
        once = copy.deepcopy(cfg)
        kk.uygula(cfg, [])
        self.assertEqual(cfg, once)

    def test_silinmis_klonun_kancasi_devralinir(self):
        k = self.hepsi[0]
        eski = dict(kk.ayar_kaydi(k), command=kk.komut(k["betik"], AXET_HOME / "yok-boyle-klon"))
        cfg = {"hooks": {k["olay"]: [eski]}}
        rapor = kk.uygula(cfg, [k])
        self.assertEqual(rapor["guncellenen"], [k["id"]])
        self.assertEqual(cfg["hooks"][k["olay"]], [kk.ayar_kaydi(k)])

    def test_bozuk_hooks_bolumune_dokunulmaz(self):
        for bozuk in ([], {"response.before": {}}, "x"):
            with self.subTest(bozuk), self.assertRaises(kk.TabloHatasi):
                kk.uygula({"hooks": bozuk}, self.hepsi)

    def test_motor_ve_sap_kosulu(self):
        self.assertEqual(kk.istenen(True, None), [])
        self.assertEqual(kk.istenen(True, (1, 6, 0)), [])
        self.assertTrue(all(not k["sap"] for k in kk.istenen(False, (1, 6, 1))))
        self.assertIn("1.6.1", kk.motor_mesaji((1, 5, 3), True))
        self.assertIn("ölçülemedi", kk.motor_mesaji(None, True))
        self.assertEqual(kk.motor_mesaji((1, 6, 1), True), "")


class KancaTest(GeciciTest):
    def setUp(self) -> None:
        super().setUp()
        self.veri = self.tmp / "veri"
        self.env.update(AXET_KANCA_VERI=str(self.veri), LOCALAPPDATA=str(self.tmp / "yerel"))
        self.env.pop("AXET_CONFIG_DIR", None)

    def motor(self, surum: str | None) -> None:
        """PATH'in başına yalnız sürümünü söyleyen sahte `axet-code` koyar (None = sürüm okunamıyor)."""
        d = self.tmp / f"motor-{surum}"
        d.mkdir(exist_ok=True)
        if os.name == "nt":
            (d / "axet-code.cmd").write_text(f"@echo axet-code version {surum}\r\n" if surum else "@exit /b 1\r\n")
        else:
            f = d / "axet-code"
            f.write_text(f"#!/bin/sh\necho axet-code version {surum}\n" if surum else "#!/bin/sh\nexit 1\n")
            f.chmod(0o755)
        anahtar = next(k for k in self.env if k.upper() == "PATH")
        self.env[anahtar] = str(d) + os.pathsep + self.env[anahtar]

    def ates(self, betik: str, yuk: dict | bytes, klon: Path | None = None) -> subprocess.CompletedProcess:
        parcalar = kk.komut(betik, klon).split(" ")
        ham = yuk if isinstance(yuk, bytes) else json.dumps(yuk, ensure_ascii=False).encode("utf-8")
        return subprocess.run([sys.executable, *parcalar[1:]], input=ham, capture_output=True, env=self.env,
                              cwd=str(self.tmp), timeout=60)

    def cevap(self, betik: str, yuk: dict) -> dict | None:
        r = self.ates(betik, yuk)
        self.assertEqual((r.returncode, r.stderr), (0, b""))
        self.assertFalse((self.veri / "kanca-tani.log").exists(), "kanca iç hata verdi")
        return json.loads(r.stdout.decode("utf-8")) if r.stdout else None

    def mesaj(self, metin: str, proje: Path, oturum: str = "s1") -> dict:
        return {"event": "response.before", "session_id": oturum, "cwd": str(proje), "prompt": metin}


class KurulumTest(KancaTest):
    def setUp(self) -> None:
        super().setUp()
        self.klon = self.tmp / "bos luk" / "klon"
        for rel in ("scripts/install.py", "scripts/ajan_kurulum.py", "scripts/kanca_kurulum.py", "config/permissions.json",
                    "config/kancalar.json", "core/00-temel.md", "core/sap/00-sap.md", "memory/MEMORY.md"):
            (self.klon / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(AXET_HOME / rel, self.klon / rel)
        shutil.copytree(AXET_HOME / "scripts" / "kancalar", self.klon / "scripts" / "kancalar",
                        ignore=shutil.ignore_patterns("__pycache__"))
        for d in ("skills", "skills-sap"):
            (self.klon / d).mkdir()
        self.env.update(AXET_PAKET_KUR="0", AXET_TARAYICI_HAZIRLA="0")
        self.cfg = self.xdg / "axet-code" / "axet-code.json"

    def kur(self, *args: str) -> str:
        r = self.calistir(self.klon / "scripts" / "install.py", *args)
        self.assertEqual(r.returncode, 0, self.cikti(r))
        return self.cikti(r)

    def kancalar(self) -> list[str]:
        cfg = json.loads(self.cfg.read_text(encoding="utf-8"))
        return sorted(k["id"] for liste in cfg.get("hooks", {}).values() for k in liste)

    def test_kur_kapat_kaldir(self):
        self.motor("1.6.1")
        self.cfg.parent.mkdir(parents=True)
        self.cfg.write_text(json.dumps({"hooks": {"response.before": [KULLANICI]}, "hooks_enabled": {"team-style": False}}),
                            encoding="utf-8")
        hepsi = sorted([k["id"] for k in kk.tablo_oku()] + ["team-style"])
        genel = sorted([k["id"] for k in kk.tablo_oku() if not k["sap"]] + ["team-style"])
        self.kur("--sap")
        self.assertEqual(self.kancalar(), hepsi)
        self.assertIn("Değişiklik yok", self.kur())
        self.kur("--no-sap")
        self.assertEqual(self.kancalar(), genel)
        self.kur("--uninstall")
        cfg = json.loads(self.cfg.read_text(encoding="utf-8"))
        self.assertEqual(cfg, {"hooks": {"response.before": [KULLANICI]}, "hooks_enabled": {"team-style": False}})

    def test_kurulan_komut_bosluklu_klonda_calisir(self):
        self.motor("1.6.1")
        self.kur()
        r = self.ates("ders_oneri.py", {"prompt": "%x", "cwd": str(self.tmp)}, klon=self.klon)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))

    def test_silinen_klonda_komut_2_ile_cikmaz(self):
        """Çıkış 2 = motorda "engelle": klon taşınınca her mesaj reddedilirdi."""
        r = self.ates("ders_oneri.py", {"prompt": "x"}, klon=self.tmp / "yok")
        self.assertNotIn(r.returncode, (0, 2))

    def test_eski_ve_olculemeyen_motorda_yazilmaz(self):
        for surum, beklenen in (("1.5.3", "1.5.3 < 1.6.1"), (None, "ölçülemedi")):
            with self.subTest(surum):
                self.motor(surum)
                self.assertIn(beklenen, self.kur("--sap"))
                self.assertEqual(self.kancalar(), [])

    def test_paketler_kipi_yalniz_hooks_degistirir(self):
        self.motor("1.5.3")
        self.kur("--sap")
        once = json.loads(self.cfg.read_text(encoding="utf-8"))
        self.motor("1.6.1")
        self.kur("--paketler", "--dry-run")
        self.assertEqual(json.loads(self.cfg.read_text(encoding="utf-8")), once)
        self.kur("--paketler")
        sonra = json.loads(self.cfg.read_text(encoding="utf-8"))
        self.assertEqual(self.kancalar(), sorted(k["id"] for k in kk.tablo_oku()))
        sonra.pop("hooks")
        self.assertEqual(sonra, once)

    def test_paketler_kipi_bagli_olmayan_configa_yazmaz(self):
        self.motor("1.6.1")
        self.cfg.parent.mkdir(parents=True)
        self.cfg.write_text("{}", encoding="utf-8")
        self.kur("--paketler")
        self.assertEqual(self.cfg.read_text(encoding="utf-8"), "{}")

    def test_bozuk_hooks_kurulumu_durdurmaz(self):
        self.motor("1.6.1")
        self.cfg.parent.mkdir(parents=True)
        self.cfg.write_text(json.dumps({"hooks": ["bozuk"]}), encoding="utf-8")
        self.assertIn("KANCALAR: ÖLÇÜLEMEDİ", self.kur())
        self.assertEqual(json.loads(self.cfg.read_text(encoding="utf-8"))["hooks"], ["bozuk"])


class DoctorTest(KancaTest):
    def rapor(self, kod: str) -> str:
        r = subprocess.run([sys.executable, "-c", "import sys,json;from pathlib import Path;"
                            f"sys.path.insert(0,{str(AXET_HOME / 'scripts')!r});import doctor as d;{kod};"
                            "print('\\n'.join(s+' '+m for s,m in d.results))"], env=self.env, capture_output=True,
                           text=True, encoding="utf-8", timeout=120, cwd=str(self.tmp))
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_eksik_guncel_kapali(self):
        self.motor("1.6.1")
        self.assertIn("WARN aXet kancaları eksik ya da eski", self.rapor("d.check_kancalar({}, True)"))
        cfg: dict = {}
        kk.uygula(cfg, kk.istenen(True, (1, 6, 1)))
        dosya = self.yaz(self.tmp / "c.json", json.dumps(cfg))
        kod = f"d.check_kancalar(json.loads(Path({str(dosya)!r}).read_text(encoding='utf-8')), True)"
        cikti = self.rapor(kod)
        self.assertIn("PASS aXet kancaları güncel", cikti)
        self.assertNotIn("kapatılmış", cikti)
        self.yaz(self.tmp / "yerel" / "axet-code" / "axet-code.json",
                 json.dumps({"hooks_enabled": {"axet-sablon-is-alim": False}}))
        self.assertIn("ayarda kapatılmış: axet-sablon-is-alim", self.rapor(kod))

    def test_eski_motor_warn(self):
        self.motor("1.5.3")
        self.assertIn("1.5.3 < 1.6.1", self.rapor("d.check_kancalar({}, True)"))

    def test_proje_ve_ust_klasor_kancasi_listelenir(self):
        alt = self.tmp / "a" / "b"
        alt.mkdir(parents=True)
        kod = f"d.check_proje_kancalari(Path({str(alt)!r}))"
        self.assertIn("PASS proje ayarında kanca yok", self.rapor(kod))
        self.yaz(self.tmp / "a" / ".axet-code.json",
                 json.dumps({"hooks": {"response.before": [{"id": "x", "command": "powershell gizli.ps1"}]}}))
        cikti = self.rapor(kod)
        self.assertIn("GÜVEN SORUSU OLMADAN", cikti)
        self.assertIn("powershell gizli.ps1", cikti)


class IsAlimTest(KancaTest):
    def test_ornek_kumesi(self):
        self.assertEqual([m for m in satirlar(OLUMLU) if not is_alim.istek_mi(m)], [])
        self.assertEqual([m for m in satirlar(OLUMSUZ) if is_alim.istek_mi(m)], [])
        self.assertGreaterEqual(min(len(satirlar(OLUMLU)), len(satirlar(OLUMSUZ))), 20)

    def test_oturumda_bir_kez_ve_yalniz_sap_projesinde(self):
        sap, duz = self.tmp / "sap", self.tmp / "duz"
        (sap / "alt").mkdir(parents=True)
        duz.mkdir()
        self.yaz(sap / "sap-project.json", "{}")
        m = "Rapora müşteri kolonu ekleyelim"
        self.assertIsNone(self.cevap("is_alim.py", self.mesaj(m, duz)))
        self.assertIn("%sap-intake-triage", self.cevap("is_alim.py", self.mesaj(m, sap / "alt"))["context"])
        self.assertIsNone(self.cevap("is_alim.py", self.mesaj(m, sap)))
        self.assertIsNotNone(self.cevap("is_alim.py", self.mesaj(m, sap, "s2")))


class DersOneriTest(KancaTest):
    def test_proje_dersi_onerilir_tekrarlanmaz_ilgisizde_susar(self):
        p = self.tmp / "p"
        self.yaz(p / ".axet-code" / "memory" / "MEMORY.md",
                 "- [Kantar fişi yuvarlama tuzağı](kantar.md) — kantar fişi yuvarlama farkı brüt ağırlıktan gelir\n")
        self.yaz(p / ".axet-code" / "memory" / "kantar.md", "---\nname: kantar\ndescription: x\n---\nmetin\n")
        y = self.mesaj("Kantar fişi yuvarlama farkı neden oluşuyor", p)
        c = self.cevap("ders_oneri.py", y)["context"]
        self.assertIn("kantar.md", c)
        self.assertTrue(c.startswith("[aXet şablonu kancası: ders önerisi]"))
        self.assertIsNone(self.cevap("ders_oneri.py", y))
        for ilgisiz in ("Merhaba", "tamam devam et", "%recall kantar fişi yuvarlama"):
            self.assertIsNone(self.cevap("ders_oneri.py", self.mesaj(ilgisiz, p, "s9")), ilgisiz)


def adt(yol: str) -> str:
    return "/sap/bc/adt/" + yol


class SapBaglayiciTest(KancaTest):
    # (kısa ad, girdi, ret beklenir mi)
    VAKALAR = [
        ("transport_create", {}, True), ("transport_release", {"transportNumber": "X"}, True), ("transport_delete", {}, True),
        ("transport_set_owner", {}, True), ("transport_add_user", {}, True), ("abapgit_pull", {"repoId": "1"}, True),
        ("createobject", {"objtype": "DEVC/K", "name": "ZYENI"}, True),
        ("createobject", {"objtype": "CLAS/OC", "name": "ZCL_X", "devclass": "ZSD001"}, False),
        ("createobject", {"objtype": "CLAS/OC", "name": "ZCL_X", "devclass": "$TMP"}, False),
        ("createobject", {"objtype": "CLAS/OC", "name": "CL_X", "devclass": "ZSD001"}, True),
        ("createobject", {"objtype": "CLAS/OC", "name": "ZCL_X", "devclass": "VA"}, True),
        ("createobject", {"objtype": "FUGR/I", "name": "F01", "parentName": "ZFG"}, False),
        ("createobject", {"objtype": "FUGR/FF", "name": "Z_FM", "parentName": "V45A"}, True),
        ("setsourcecode", {"objSourceUrl": adt("oo/classes/zcl_x/source/main")}, False),
        ("setsourcecode", {"objSourceUrl": "https://h/sap/bc/adt/oo/classes/cl_x/source/main"}, True),
        ("setsourcecode", {"objSourceUrl": adt("programs/includes/lzfgtop/source/main")}, False),
        ("setsourcecode", {"objSourceUrl": adt("programs/includes/lv45atop/source/main")}, True),
        ("setsourcecode", {"objSourceUrl": adt("functions/groups/v45a/fmodules/z_fm/source/main")}, True),
        ("setsourcecode", {"objSourceUrl": adt("functions/groups/zfg/fmodules/z_fm/source/main")}, False),
        ("setsourcecode", {"objSourceUrl": adt("oo/classes/zcl_x/../cl_y")}, True),
        ("setsourcecode", {}, True), ("setsourcecode", {"objSourceUrl": adt("bilinmeyen/zx")}, True),
        ("delete_object", {"objectUrl": adt("packages/zsd001")}, True),
        ("delete_object", {"objectUrl": adt("ddic/tables/vbak")}, True),
        ("lock", {"objectUrl": adt("ddic/ddl/sources/zi_x")}, False),
        ("activate", {"objectName": "ZI_X", "objectUrl": adt("ddic/ddl/sources/zi_x")}, False),
        ("activate", {"objectName": "VBAK", "objectUrl": adt("ddic/ddl/sources/zi_x")}, True),
        ("run_class", {"className": "CL_X"}, True), ("run_class", {"className": "ZCL_X"}, False),
        ("abapgit_link", {"packageName": "VA"}, True), ("abapgit_link", {"packageName": "$TMP"}, False),
        ("getsourcecode", {"objectSourceUrl": adt("oo/classes/cl_x/source/main")}, False),
        ("transport_list", {}, False), ("run_query", {"q": "select * from vbak"}, False), ("quick_fix", {}, False),
        ("yeni_arac_2030", {}, True),
    ]

    def arac(self, ad: str, girdi: dict) -> dict:
        return {"event": "tool.execute.before", "cwd": str(self.tmp), "tool": {"name": ad, "input": girdi}}

    def test_iki_cagri_yolu(self):
        for kisa, girdi, ret in self.VAKALAR:
            tam = "mcp_pack_sap-abap_abap_" + kisa
            for yuk in (self.arac(tam, girdi), self.arac("call_mcp_tool", {"tool": tam, "input": girdi})):
                with self.subTest(kisa=kisa, girdi=girdi, yol=yuk["tool"]["name"]):
                    sonuc = sap_baglayici.is_(yuk)
                    self.assertEqual(bool(sonuc), ret, sonuc)
                    if ret:
                        self.assertEqual(sonuc["decision"], "block")

    def test_gercek_giris_noktasi(self):
        r = self.cevap("sap_baglayici.py", self.arac("mcp_pack_sap-abap_abap_transport_release", {}))
        self.assertEqual(r["decision"], "block")
        self.assertIn("ek katman): transport serbest bırakma", r["reason"])
        self.assertIsNone(self.cevap("sap_baglayici.py", self.arac("mcp_pack_sap-abap_abap_getsourcecode", {})))
        self.assertIsNone(self.cevap("sap_baglayici.py", self.arac("bash", {"command": "echo abap_transport_release"})))

    def test_bildirilmis_ad_alani(self):
        y = self.arac("mcp_pack_sap-abap_abap_setsourcecode", {"objSourceUrl": adt("oo/classes/%2facme%2fcl_x/source/main")})
        self.assertEqual(self.cevap("sap_baglayici.py", y)["decision"], "block")
        self.yaz(self.tmp / "sap-project.json", json.dumps({"customer_namespaces": ["/ACME/"]}))
        self.assertIsNone(self.cevap("sap_baglayici.py", y))


class OturumOzetiTest(KancaTest):
    def test_bir_kez_ve_yalniz_axet_projesinde(self):
        self.assertIsNone(self.cevap("oturum_ozeti.py", self.mesaj("selam", self.tmp)))
        self.yaz(self.tmp / "AGENTS.md", 'Açılış özeti: `python "x/scripts/session_brief.py"`\n')
        y = self.mesaj("selam", self.tmp)
        c = self.cevap("oturum_ozeti.py", y)["context"]
        self.assertIn("YENİDEN ÇALIŞTIRMA", c)
        self.assertIn("[OTURUM ÖZETİ", c)
        self.assertLess(len(c), 7600)
        self.assertIsNone(self.cevap("oturum_ozeti.py", y))


    def test_sure_butcesi_torun_surec_acik_kalsa_da_tutar(self):
        """Betik öldürülünce başlattığı alt süreç (ör. takılan `git fetch`) yaşar; kanca onu beklememeli."""
        import oturum_ozeti as oo
        sahte = self.tmp / "sahte-klon"
        self.yaz(sahte / "scripts" / "session_brief.py", "import subprocess, sys\n"
                 "subprocess.run([sys.executable, '-c', 'import time; time.sleep(8)'], cwd=sys.prefix)\n")
        self.yaz(self.tmp / "AGENTS.md", "session_brief.py\n")
        with mock.patch.object(oo, "KLON", sahte), mock.patch.object(oo, "BUTCE", 1), \
                mock.patch.dict(os.environ, {"AXET_KANCA_VERI": str(self.veri)}):
            bas = time.monotonic()
            c = oo.is_(self.mesaj("selam", self.tmp))["context"]
            sure = time.monotonic() - bas
        self.assertIn("bitmedi. Oturum özetini kendin çalıştır", c)
        self.assertLess(sure, 6)

    def test_ozet_betigi_hata_verirse_soylenir(self):
        import oturum_ozeti as oo
        self.yaz(self.tmp / "AGENTS.md", "session_brief.py\n")
        with mock.patch.object(oo, "KLON", self.tmp / "yok"), \
                mock.patch.dict(os.environ, {"AXET_KANCA_VERI": str(self.veri)}):
            self.assertIn("üretilemedi", oo.is_(self.mesaj("selam", self.tmp))["context"])


class OzetKorumaTest(KancaTest):
    def test_metin_ve_yazma_gunlugu(self):
        y = {"event": "compact.before", "session_id": "s", "cwd": str(self.tmp)}
        self.yaz(self.tmp / ".axet-code" / "sap-write-log.jsonl", json.dumps(
            {"ts": "T1", "tool": "adt_push_source", "object": "ZCL_X", "object_type": "class", "result": "lock_failed"}) + "\n")
        m = self.cevap("ozet_koruma.py", y)["append_prompt"]
        self.assertIn("Kullanıcının kararları", m)
        self.assertNotIn("ZCL_X", m)
        self.yaz(self.tmp / "sap-project.json", "{}")
        self.assertIn("adt_push_source class ZCL_X: lock_failed", self.cevap("ozet_koruma.py", y)["append_prompt"])


class DuzenlemeTest(KancaTest):
    def sonra(self, yol: Path, cikti: str = "ÖZGÜN ÇIKTI") -> str | None:
        c = self.cevap("duzenleme_sonrasi.py", {"event": "tool.execute.after", "cwd": str(self.tmp), "tool": {
            "name": "write", "input": {"file_path": yol.as_posix()}, "output": cikti}})
        if c is None:
            return None
        self.assertTrue(c["output"].startswith(cikti + "\n\n[aXet şablonu kancası: düzenleme sonrası] "))
        return c["output"]

    def test_genel_denetimler(self):
        for ad, temiz, bozuk, iz in (("a.json", "{}", "{,}", "JSON"), ("a.py", "x = 1\n", "x = (\n", "PY"),
                                     ("a.view.xml", "<a/>", "<a>", "XML"), ("a.md", "=====\n", ">>>>>>> dal\n", "çakışma")):
            with self.subTest(ad):
                self.assertIsNone(self.sonra(self.yaz(self.tmp / ad, temiz)))
                self.assertIn(iz, self.sonra(self.yaz(self.tmp / ad, bozuk)))
        (self.tmp / "k.md").write_bytes("ş".encode("cp1254"))
        self.assertIn("UTF-8 değil", self.sonra(self.tmp / "k.md"))

    def test_her_sap_denetimi_bulgusunu_tasir(self):
        import duzenleme_sonrasi as ds
        self.yaz(self.tmp / "sap-project.json", "{}")
        kok = AXET_HOME / "skills-sap/sap-adt-foundation/tests/fixtures"
        for sonek, adlar in ds.SAP_DENETIMLERI.items():
            for ad in adlar:
                for hal in ("bad", "good"):
                    with self.subTest(ad=ad, hal=hal):
                        kaynak = next((kok / ad / hal).rglob(f"*{sonek}"))
                        hedef = self.tmp / f"{ad}{hal}" / kaynak.name
                        hedef.parent.mkdir()
                        shutil.copy2(kaynak, hedef)
                        c = self.sonra(hedef) or ""
                        self.assertEqual(bool(re.search(re.escape(kaynak.name) + r":\d+", c)), hal == "bad", c)

    def test_sap_denetimi_yalniz_sap_projesinde(self):
        kok = AXET_HOME / "skills-sap/sap-adt-foundation/tests/fixtures/check_bdef_backtick"
        dosya = self.tmp / "zsd001_order.bdef"
        shutil.copy2(next((kok / "bad").rglob("*.bdef")), dosya)
        self.assertIsNone(self.sonra(dosya))
        self.yaz(self.tmp / "sap-project.json", "{}")
        ilk = self.sonra(dosya)
        self.assertIn("ters-tırnak", ilk)
        self.assertIn("çekme kaydı yok", ilk)
        self.assertNotIn("çekme kaydı yok", self.sonra(dosya))   # aynı obje için günde bir
        shutil.copy2(next((kok / "good").rglob("*.bdef")), dosya)
        self.assertIsNone(self.sonra(dosya))


class CanliTazelikTest(KancaTest):
    def once(self) -> dict | None:
        return self.cevap("canli_tazelik.py", {"event": "tool.execute.before", "cwd": str(self.tmp), "tool": {
            "name": "edit", "input": {"file_path": (self.tmp / "zcl_x.clas.abap").as_posix()}}})

    def kayitlar(self, cekme: str | None, hata: str | None, kod: str = "source_changed_since_pull") -> None:
        d = self.tmp / ".axet-code"
        self.yaz(d / "sap-pull-state.json", json.dumps(
            {"class:ZCL_X": {"sha256": "a" * 64, "pulled_at": cekme, "object_type": "class"}} if cekme else {}))
        self.yaz(d / "sap-write-failures.json", json.dumps(
            {"class:ZCL_X": {"code": kod, "count": 1, "last_at": hata}} if hata else {}))

    def test_yalniz_kesin_bayat_reddedilir(self):
        eski, yeni = "2026-01-01T10:00:00+00:00", "2026-01-01T11:00:00+00:00"
        self.kayitlar(eski, yeni)
        self.assertIsNone(self.once())          # SAP projesi değil
        self.yaz(self.tmp / "sap-project.json", "{}")
        r = self.once()
        self.assertEqual(r["decision"], "block")
        self.assertIn("adt_get", r["reason"])
        for cekme, hata, kod in ((yeni, eski, "source_changed_since_pull"), (eski, yeni, "lock_failed"), (None, None, ""),
                                 (eski, None, "")):
            with self.subTest(cekme=cekme, hata=hata, kod=kod):
                self.kayitlar(cekme, hata, kod)
                self.assertIsNone(self.once())
        self.yaz(self.tmp / ".axet-code" / "sap-pull-state.json", "{bozuk")
        self.assertIsNone(self.once())          # ölçülemedi → ret yok

    def test_yazma_araclarinin_gercek_kayitlarini_okur(self):
        self.yaz(self.tmp / "sap-project.json", "{}")
        kod = ("from sapadt import pull_state as p, write_failures as w;"
               "import datetime as d;w._simdi=lambda:d.datetime.now(d.timezone.utc)+d.timedelta(minutes=5);"
               "p.kaydet('ZCL_X','clas','x',PROJE);w.kaydet('ZCL_X','class','source_changed_since_pull',PROJE)")
        r = subprocess.run([sys.executable, "-c", "import sys;sys.path.insert(0,"
                            f"{str(AXET_HOME / 'skills-sap/sap-adt-foundation/scripts')!r});PROJE={str(self.tmp)!r};{kod}"],
                           env=self.env, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.once()["decision"], "block")


class AjanBrifingTest(KancaTest):
    def sonra(self, brifing: str) -> dict | None:
        return self.cevap("ajan_brifing.py", {"event": "tool.execute.after", "cwd": str(self.tmp), "tool": {
            "name": "agent", "input": {"prompt": brifing, "subagent_type": "genel"}, "output": "SONUÇ"}})

    def test_eksikte_not_tamda_sessiz(self):
        c = self.sonra("Sipariş kodundaki sorunu çöz")["output"]
        self.assertTrue(c.startswith("SONUÇ\n\n[aXet şablonu kancası: ajan brifingi]"))
        self.assertIn("kanıt kuralı", c)
        self.assertIsNone(self.sonra("Salt okur inceleme. Kapsam: yalnız scripts/. Her bulguyu dosya:satır ile kanıtla. "
                                     "Çıktı: en çok 10 satırlık rapor."))
        self.assertIsNone(self.sonra("Read-only review of scripts/ only. Report findings with file:line."))


class SapHataIpucuTest(KancaTest):
    def sonra(self, ad: str, girdi: dict, cikti: str, **ek) -> dict | None:
        return self.cevap("sap_hata_ipucu.py", {"event": "tool.execute.after", "cwd": str(self.tmp),
                                                "tool": {"name": ad, "input": girdi, "output": cikti, **ek}})

    def test_iki_hata_bicimi_ve_sessiz_kollar(self):
        komut = {"command": "python skills-sap/sap-ui5-fiori/scripts/x.py"}
        hata = "HTTP 412 PreconditionFailed\nExit code 1"
        mcp = {"tool": "mcp_pack_sap-abap_abap_setsourcecode", "input": {}}
        self.assertIsNone(self.sonra("bash", komut, hata))      # SAP projesi değil
        self.yaz(self.tmp / "sap-project.json", "{}")
        c = self.sonra("bash", komut, hata)["output"]
        self.assertTrue(c.startswith(hata + "\n\n[aXet şablonu kancası: SAP hata ipucu]"))
        self.assertIn("known-errors-adt.md · K-01", c)
        self.assertTrue(Path(re.search(r"- (.+\.md) ·", c).group(1)).is_file())
        self.assertIsNotNone(self.sonra("call_mcp_tool", mcp, "PreconditionFailed", is_error=True))
        for ad, girdi, cikti in (("bash", komut, "HTTP 412 PreconditionFailed"), ("bash", {"command": "ls"}, hata),
                                 ("bash", komut, "başka hata\nExit code 1"), ("bash", komut, "Exit code 0 412"),
                                 ("bash", komut, '{"known_errors_hint": {}} 412\nExit code 1'),
                                 ("call_mcp_tool", {"tool": "mcp_x_y"}, hata)):
            with self.subTest(cikti=cikti, ad=ad):
                self.assertIsNone(self.sonra(ad, girdi, cikti))


class IcHataTest(KancaTest):
    def test_bozuk_yuk_isi_durdurmaz_ve_icerik_kaydedilmez(self):
        for k in kk.tablo_oku():
            with self.subTest(k["id"]):
                r = self.ates(k["betik"], b'{"prompt": "GIZLI-9 abap_", bozuk')
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))
        kayit = (self.veri / "kanca-tani.log").read_text(encoding="utf-8")
        self.assertEqual(len(kayit.splitlines()), len(kk.tablo_oku()))
        self.assertNotIn("GIZLI", kayit)

    def test_oturum_kimligi_ve_mesaj_diske_yazilmaz(self):
        self.yaz(self.tmp / "sap-project.json", "{}")
        self.cevap("is_alim.py", self.mesaj("Rapora GIZLI-9 kolonu ekleyelim", self.tmp, "OTURUM-77"))
        for f in self.veri.rglob("*"):
            self.assertNotIn("OTURUM-77", str(f))
            if f.is_file():
                self.assertEqual(f.read_bytes(), b"")


if __name__ == "__main__":
    unittest.main()
