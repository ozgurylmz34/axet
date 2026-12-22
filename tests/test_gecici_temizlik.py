# -*- coding: utf-8 -*-
"""gecici_temizlik.py (Z259 C3, 2026-12-15) — listele → plan → `--sil` yalnız son planı uygular; ön koşul reddi,
izin kuralı ön koşulu, bağ güvenliği, çapa ve KORU taraması.

YALITIM (test edilen koddan BAĞIMSIZ): gerçek silme yalnız `self.tmp` altındaki proje kopyasında koşar; ev dizini
(USERPROFILE/HOME), LOCALAPPDATA ve XDG_CONFIG_HOME test tarafında `self.tmp` altına yamalanır — araç bir korumayı
kaybetse bile gerçek kullanıcı dizinlerine erişecek yol bulamaz.

KAPSAM — bakılmayanlar: aXet motorunun `ask` desenini fiilen nasıl eşlediği (fnmatchcase simülasyonu) · TUI'de onay
penceresi · Linux/macOS bağ türleri (Windows junction ölçülür; symlink yalnız yetki varsa) · salt okunur dizin dalı.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import types
import unicodedata
import unittest
from pathlib import Path
from unittest import mock

from _helpers import AXET_HOME, SCRIPTS, GeciciTest

sys.path.insert(0, str(SCRIPTS))
import gecici_temizlik as gt  # noqa: E402

BETIK = "gecici_temizlik.py"
ESKI = 30  # gün


def eskit(p: Path, gun: int = ESKI) -> None:
    """`p` ve altındaki her şeyin mtime'ını `gun` gün geriye alır (bağ izlenmez)."""
    t = time.time() - gun * 86400
    for kok, dizinler, dosyalar in os.walk(p, topdown=False):
        for ad in dosyalar + dizinler:
            os.utime(os.path.join(kok, ad), (t, t))
    os.utime(p, (t, t))


def junction(bag: Path, hedef: Path) -> bool:
    if os.name != "nt":
        try:
            os.symlink(hedef, bag, target_is_directory=True)
            return True
        except OSError:
            return False
    import _winapi
    _winapi.CreateJunction(str(hedef), str(bag))
    return True


class GeciciTemizlikTest(GeciciTest):
    def setUp(self) -> None:
        super().setUp()
        for ad, anahtarlar in (("_ev", ("USERPROFILE", "HOME")), ("_lad", ("LOCALAPPDATA",))):
            d = self.tmp / ad
            d.mkdir()
            for k in anahtarlar:
                self.env[k] = str(d)
        self.hamlar: list[tuple[str, bool]] = []
        self.p = self.tmp / "proje"
        self.p.mkdir()
        self.git(self.p, "init", "-q")
        self.t = self.p / ".tmp"
        self.t.mkdir()

    # --- yardımcılar ---------------------------------------------------------------------------------------------
    def listele(self, *ek: str):
        r = self.calistir(BETIK, "--project-dir", str(self.p), *ek)
        self.assertEqual(r.returncode, 0, self.cikti(r))
        return r

    def sil(self, *ek: str, zincir=(("cmd.exe", None), ("explorer.exe", None))):
        """`--sil`i ayrı süreçte koşar. Üst süreç zinciri burada SABİTLENİR (varsayılan: kullanıcının terminali): sonuç
        testin nereden koştuğuna (aXet `run`, Git Bash, CI) bağlı olmasın. `zincir` metinse ZincirOkunamadi fırlatılır.
        Üründe böyle bir anahtar YOKTUR; gerçek zincir `KipTest`te ölçülür."""
        if isinstance(zincir, str):
            taklit = f"def z(pid=None): raise gt.ZincirOkunamadi({zincir!r})\n"
        else:
            taklit = f"def z(pid=None): return {list(zincir)!r}\n"
        kod = (f"import sys; sys.path.insert(0, {str(SCRIPTS)!r})\nimport gecici_temizlik as gt\n{taklit}"
               "gt.ust_surecler = z\nsys.exit(gt.main([gt.BETIK] + sys.argv[1:]))\n")
        return subprocess.run([sys.executable, "-c", kod, "--sil", "--project-dir", str(self.p), *ek],
                              cwd=str(self.tmp), env=self.env, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", stdin=subprocess.DEVNULL, timeout=300)

    def izin_ver(self) -> None:
        self.global_config()

    def plan(self) -> dict:
        return json.loads((self.t / gt.PLAN_ADI).read_text(encoding="utf-8"))

    def kur(self) -> None:
        """eski klasör + eski dosya + yeni dosya + KORU (sap_scratch, eski) + .tmp dışı eski dosya."""
        (self.t / "eski").mkdir()
        self.yaz(self.t / "eski" / "a.txt", "a")
        self.yaz(self.t / "kok.log", "k")
        self.yaz(self.t / "yeni.txt", "y")
        (self.t / "sap_scratch").mkdir()
        self.yaz(self.t / "sap_scratch" / "x.abap", "x")
        self.yaz(self.p / "dis.txt", "d")
        for ad in ("eski", "kok.log", "sap_scratch"):
            eskit(self.t / ad)
        eskit(self.p / "dis.txt")

    # --- listele -------------------------------------------------------------------------------------------------
    def test_listele_silmez_plan_yalniz_eski_ve_korusuz(self):
        self.kur()
        r = self.listele()
        self.assertTrue(r.stdout.startswith("SİLME ALANI:"), r.stdout[:200])
        self.assertIn("KAPSAM: BAKTI:", r.stdout)
        for ad in ("eski", "kok.log", "yeni.txt", "sap_scratch"):
            self.assertTrue((self.t / ad).exists(), ad)
        self.assertEqual(sorted(a["yol"] for a in self.plan()["adaylar"]), ["eski", "kok.log"])
        for komut in ('.py" --sil', ".py --sil", "gecici_temizlik.py"):   # Ö1: hazır silme komutu basılmaz
            self.assertNotIn(komut, r.stdout)
        self.assertIn("PLAN: yazıldı:", r.stdout)

    def test_tmp_yoksa_plan_yazilmaz(self):
        os.rmdir(self.t)
        r = self.listele()
        self.assertIn(".tmp YOK", r.stdout)
        self.assertFalse(self.t.exists())

    # --- sil -----------------------------------------------------------------------------------------------------
    def test_sil_yalniz_plani_uygular(self):
        self.kur()
        self.izin_ver()
        self.listele()
        self.yaz(self.t / "sonradan.txt", "s")       # plan SONRASI gelen eski girdi: planda yok → silinmez
        eskit(self.t / "sonradan.txt")
        r = self.sil()
        self.assertEqual(r.returncode, 0, self.cikti(r))
        self.assertFalse((self.t / "eski").exists())
        self.assertFalse((self.t / "kok.log").exists())
        for kalan in (self.t / "yeni.txt", self.t / "sap_scratch" / "x.abap", self.t / "sonradan.txt",
                      self.p / "dis.txt", self.t):
            self.assertTrue(kalan.exists(), kalan)
        self.assertIn("SİLİNEN: 2", r.stdout)

    def test_sil_izin_kurali_yoksa_red_kontrol_grubu_ile(self):
        self.kur()
        self.listele()
        r = self.sil()
        self.assertEqual(r.returncode, 2, self.cikti(r))
        self.assertIn("izin kuralı YOK", r.stderr)
        self.assertTrue((self.t / "eski").exists())
        self.izin_ver()                                   # kontrol grubu: kural kurulunca aynı plan silinir
        self.assertEqual(self.sil().returncode, 0)
        self.assertFalse((self.t / "eski").exists())

    def test_sil_ilk_arguman_degilse_ve_kisaltmada_red(self):
        self.kur()
        self.izin_ver()
        self.listele()
        for args in (("--project-dir", str(self.p), "--sil"), ("--json", "--sil", "--project-dir", str(self.p)),
                     ("--si", "--project-dir", str(self.p)), ("--sil", "--gun", "3", "--project-dir", str(self.p))):
            r = self.calistir(BETIK, *args)
            self.assertEqual(r.returncode, 2, (args, self.cikti(r)))
        self.assertTrue((self.t / "eski").exists())

    def test_plan_alan_disi_tek_yol_tum_silmeyi_reddeder(self):
        self.kur()
        self.izin_ver()
        self.listele()
        for kotu in ("../dis.txt", "eski/a.txt", "..", "C:dis"):
            plan = self.plan()
            plan["adaylar"].append({"yol": kotu, "tur": "dosya", "boyut": 1, "en_yeni_mtime": 0})
            (self.t / gt.PLAN_ADI).write_text(json.dumps(plan), encoding="utf-8")
            r = self.sil()
            self.assertEqual(r.returncode, 2, (kotu, self.cikti(r)))
            self.assertIn("silme alanı dışında", r.stderr)
            self.assertTrue((self.t / "eski" / "a.txt").exists() and (self.p / "dis.txt").exists(), kotu)
            self.listele()

    def test_plana_elle_eklenen_koru_ve_capali_ad_silinmez(self):
        self.kur()
        self.izin_ver()
        self.listele()
        plan = self.plan()
        plan["adaylar"].append({"yol": "sap_scratch", "tur": "klasor", "boyut": 1, "en_yeni_mtime": 0})
        (self.t / gt.PLAN_ADI).write_text(json.dumps(plan), encoding="utf-8")
        self.yaz(self.p / ".axet-code" / "memory" / "project_is-listesi.md", "- iş — ayrıntı: .tmp/kok.log\n")
        r = self.sil()
        self.assertEqual(r.returncode, 0, self.cikti(r))
        self.assertIn(".tmp/sap_scratch  — KORU", r.stdout)
        self.assertIn(".tmp/kok.log  — açık iş çapası", r.stdout)
        self.assertTrue((self.t / "sap_scratch" / "x.abap").exists() and (self.t / "kok.log").exists())
        self.assertFalse((self.t / "eski").exists())

    # --- F1 (bağımsız inceleme 2026-12-15): plandaki takma ad KORU / çapa / ters bağ korumasını atlatmamalı ---
    def takma_ad_kur(self) -> None:
        self.kur()
        self.yaz(self.p / ".axet-code" / "memory" / "project_is-listesi.md", "- iş — ayrıntı: .tmp/keepme\n")
        (self.t / "keepme").mkdir()
        (self.t / "target").mkdir()
        self.yaz(self.t / "keepme" / "k.txt", "k")
        self.yaz(self.t / "target" / "t.txt", "t")
        eskit(self.t / "keepme")
        eskit(self.t / "target")
        self.bag_var = junction(self.p / "baglanti", self.t / "target")
        self.izin_ver()

    def plana_ekle(self, ad: str) -> None:
        self.listele()
        plan = self.plan()
        plan["adaylar"].append({"yol": ad, "tur": "klasor", "boyut": 1, "en_yeni_mtime": 0})
        (self.t / gt.PLAN_ADI).write_text(json.dumps(plan), encoding="utf-8")

    def test_F1_takma_ad_tum_silmeyi_reddeder_birebir_ad_kontrol_grubu(self):
        self.takma_ad_kur()
        vakalar = [("sap_scratch", "sap_scratch/x.abap", "KORU"), ("keepme", "keepme/k.txt", "açık iş çapası")]
        if self.bag_var:
            vakalar.append(("target", "target/t.txt", "şu bağ buraya işaret ediyor"))
        for ad, kanit, sebep in vakalar:
            for takma in (ad + ".", ad.upper()):
                self.plana_ekle(takma)
                r = self.sil()
                self.assertEqual(r.returncode, 2, (takma, self.cikti(r)))
                self.assertIn("takma ad", r.stderr)
                self.assertTrue((self.t / kanit).exists(), takma)
                self.assertTrue((self.t / "kok.log").exists(), takma)       # tüm silme reddedildi
            self.plana_ekle(ad)                                               # kontrol grubu: birebir ad
            r = self.sil()
            self.assertEqual(r.returncode, 0, (ad, self.cikti(r)))
            self.assertIn(f".tmp/{ad}  — {sebep}", r.stdout)
            self.assertTrue((self.t / kanit).exists(), ad)
            self.yaz(self.t / "kok.log", "k")
            eskit(self.t / "kok.log")
        if not self.bag_var:
            self.skipTest("ters bağ vakası ÖLÇÜLEMEDİ: bağ yaratılamadı (KORU + çapa vakaları koştu)")

    def test_F1_kisa_ad_8_3_reddedilir(self):
        if os.name != "nt":
            self.skipTest("8.3 kısa ad yalnız Windows")
        import ctypes
        self.takma_ad_kur()
        tampon = ctypes.create_unicode_buffer(1024)
        n = ctypes.windll.kernel32.GetShortPathNameW(str(self.t / "sap_scratch"), tampon, 1024)
        kisa = Path(tampon.value).name if n else ""
        if not kisa or kisa == "sap_scratch":
            self.skipTest("ÖLÇÜLEMEDİ: bu birimde 8.3 kısa ad kapalı")
        self.plana_ekle(kisa)
        r = self.sil()
        self.assertEqual(r.returncode, 2, (kisa, self.cikti(r)))
        self.assertIn("takma ad", r.stderr)
        self.assertTrue((self.t / "sap_scratch" / "x.abap").exists())

    def test_F1_kalkmis_girdi_artik_yok_tum_silmeyi_reddetmez(self):
        self.kur()
        self.izin_ver()
        self.listele()
        os.unlink(self.t / "kok.log")
        r = self.sil()
        self.assertEqual(r.returncode, 0, self.cikti(r))
        self.assertIn(".tmp/kok.log  — artık yok", r.stdout)
        self.assertFalse((self.t / "eski").exists())

    # --- adı gerçekten '.' / ' ' ile biten girdi (Windows: normal yol komşuya çözülür) ---
    @staticmethod
    def ham(p: Path, ad: str) -> str:
        """Win32 ad normalleştirmesini atlayan yol; POSIX'te normal yol."""
        return ("\\\\?\\" if os.name == "nt" else "") + str(p) + os.sep + ad

    def ham_yaz(self, p: Path, ad: str, klasor: bool = False) -> str:
        y = self.ham(p, ad)
        if klasor:
            os.mkdir(y)
        else:
            with open(y, "w", encoding="utf-8") as f:
                f.write("GERCEK")
        t = time.time() - ESKI * 86400
        os.utime(y, (t, t))
        self.hamlar.append((y, klasor))
        return y

    def tearDown(self) -> None:
        for y, klasor in reversed(self.hamlar):               # normal yolla silinemezler → geçici kök kalırdı
            if os.path.lexists(y):
                (os.rmdir if klasor else os.unlink)(y)
        super().tearDown()

    def test_sonda_nokta_ya_da_bosluk_komsuyu_sildirmez(self):
        for ad in ("sap_scratch.", "kok.log ", "..."):
            with self.subTest(ad=ad):
                self.p = self.tmp / f"proje{len(ad)}{ad[0]}".replace(".", "n")
                self.t = self.p / ".tmp"
                self.t.mkdir(parents=True)
                self.git(self.p, "init", "-q")
                self.kur()
                self.izin_ver()
                y = self.ham_yaz(self.t, ad)
                self.listele()
                adaylar = [a["yol"] for a in self.plan()["adaylar"]]
                if os.name == "nt":
                    self.assertNotIn(ad, adaylar)
                    self.plana_ekle(ad)                       # plana elle konsa da tek tek atlanır
                    r = self.sil()
                    self.assertEqual(r.returncode, 0, self.cikti(r))
                    self.assertIn(f".tmp/{ad}  — {gt.WIN32_ADRESLENEMEZ}", r.stdout)
                    self.assertTrue(os.path.lexists(y))
                else:                                         # POSIX: sıradan ad, kendisi silinir
                    self.assertIn(ad, adaylar)
                    r = self.sil()
                    self.assertEqual(r.returncode, 0, self.cikti(r))
                    self.assertFalse(os.path.lexists(y))
                self.assertTrue((self.t / "sap_scratch" / "x.abap").exists())
                self.assertFalse((self.t / "eski").exists())  # kontrol grubu: geçerli aday silindi

    def test_icinde_adreslenemez_ad_olan_klasor(self):
        self.kur()
        self.izin_ver()
        y = self.ham_yaz(self.t / "eski", "a.txt.")
        z = self.ham_yaz(self.t / "eski", "...", klasor=True)
        eskit_t = time.time() - ESKI * 86400
        os.utime(self.t / "eski", (eskit_t, eskit_t))
        self.listele()
        r = self.sil()
        self.assertEqual(r.returncode, 0, self.cikti(r))
        if os.name == "nt":                                   # hiç dokunulmaz: yarım silme yok
            self.assertTrue((self.t / "eski" / "a.txt").exists() and os.path.lexists(y) and os.path.lexists(z))
            hatalar: list[str] = []
            gt.kaldir(os.path.join(str(self.t / "eski"), "a.txt."), os.path.realpath(self.t), hatalar)
            self.assertEqual(len(hatalar), 1, hatalar)        # kaldir'ın kendi koruması
            self.assertTrue((self.t / "eski" / "a.txt").exists())
        else:
            self.assertFalse((self.t / "eski").exists())
        self.assertFalse((self.t / "kok.log").exists())

    def test_basta_bosluklu_ad_silmeyi_kilitlemez(self):
        self.kur()
        self.izin_ver()
        self.yaz(self.t / " bas", "b")
        eskit(self.t / " bas")
        self.listele()
        r = self.sil()
        self.assertEqual(r.returncode, 0, self.cikti(r))
        self.assertFalse((self.t / " bas").exists() or (self.t / "kok.log").exists())

    def test_capa_sondaki_noktasi_atilmis_atif_noktali_girdiyi_de_korur(self):
        self.assertEqual(gt.capali_mi("rapor.", [("rapor", "k")], []), "k")
        self.assertIsNone(gt.capali_mi("rapor2", [("rapor", "k")], []))

    # --- iş listesinde gerçek adıyla anılan girdi (CAPA_RE boşluk, parantez, virgülde keser) ---
    def test_capa_boslukla_kesilen_ad_da_korunur(self):
        nfd = unicodedata.normalize("NFD", "Çıktı İşi (2), son")
        adlar = {"benim rapor": "- iş: `.tmp/benim rapor/a`", "Çıktı İşi (2), son": f"- iş: .tmp/{nfd}/x",
                 "BÜYÜK ad": "- iş: .TMP\\büyük AD\\x", "DIŞ İŞ": "- .tmp/dış iş/x", "yuzde ad": "- [x](.tmp/yuzde%20ad/x)",
                 "alt_cizgi ad": "- .tmp/alt\\_cizgi ad", "joker adı 1": "- .tmp/joker ad*"}
        self.kur()
        self.izin_ver()
        for ad in [*adlar, "rapor", "serbest ad"]:
            self.yaz(self.t / ad / "a", "a")
            eskit(self.t / ad)
        # kontrol grubu: daha uzun adın başı olan ad ve hiç anılmayan ad korunmaz
        liste = "\n".join([*adlar.values(), "- .tmp/rapor2 · .tmp/rapor-eski · .tmp/rapor.txt"])
        self.yaz(self.p / "is.md", liste)
        self.git(self.p, "add", "is.md")
        self.listele()
        plan = {a["yol"] for a in self.plan()["adaylar"]}
        self.assertLessEqual(set(adlar) | {"rapor", "serbest ad"}, plan)              # iş listesi yokken hepsi aday
        veri = json.loads(self.listele("--json").stdout)
        ref = {a["yol"]: a["referans"] for a in veri["adaylar"]}
        for no, ad in enumerate(adlar, 1):                                            # aynı eşleme: kırılacak referans
            self.assertEqual(ref[ad], [f"is.md:{no}"], ad)
        self.assertEqual((ref["rapor"], ref["serbest ad"]), ([], []))
        self.yaz(self.p / ".axet-code" / "memory" / "project_is-listesi.md", liste)   # listeleme SONRASI yazıldı
        r = self.sil()
        self.assertEqual(r.returncode, 0, self.cikti(r))
        for ad in adlar:
            self.assertTrue((self.t / ad / "a").exists(), ad)
            self.assertIn(f".tmp/{ad}  — açık iş çapası", r.stdout)
        self.assertFalse((self.t / "rapor").exists() or (self.t / "serbest ad").exists())
        self.listele()
        self.assertFalse(set(adlar) & {a["yol"] for a in self.plan()["adaylar"]})

    def test_kabuk_ve_bitisik_yazimla_anilan_ad_korunur(self):
        for ad, metin in (("benim rapor", ".tmp/benim\\ rapor/a"), ("rapor (1)", ".tmp/rapor\\ \\(1\\)/a"),
                          ("benim rapor", '.tmp/"benim rapor"/a'), ("benim rapor", "_.tmp/benim rapor_"),
                          ("benim rapor", ".tmp/benim rapor.Sonra"), ("benim rapor", ".tmp/benim raporda"),
                          ("alt_c ad", ".tmp/alt\\_c%20ad")):
            self.assertEqual(gt.capali_mi(ad, [], [(gt.atif_metinleri(metin), "k")]), "k", metin)
        for ad, metin in (("rapor", ".tmp/rapor2"), ("benim rapor", ".tmp/benim ad")):       # kontrol grubu
            self.assertIsNone(gt.capali_mi(ad, [], [(gt.atif_metinleri(metin), "k")]), metin)

    def test_capa_dosyasi_kodlamasi(self):
        for kodlama in ("utf-8", "utf-8-sig", "cp1254", "utf-16"):
            metin = gt.metin_coz("- .tmp/ışık şemsiye/a".encode(kodlama))
            self.assertEqual(gt.capali_mi("ışık şemsiye", [], [(gt.atif_metinleri(metin), "k")]), "k", kodlama)

    def icerden_sil(self, **yamalar) -> dict:
        """`sil`i bu süreçte, kip ve izin ön koşulu sağlanmış sayarak koşar; `yamalar` = değiştirilecek adlar."""
        hepsi = {"calisma_kipi": lambda: ("terminal", "deneme"), "izin_kurali": lambda _p: ("deneme", []), **yamalar}
        with mock.patch.dict(os.environ, self.env, clear=True), mock.patch.multiple(gt, **hepsi):
            return gt.sil(self.p, time.time(), "json")

    def test_okunamayan_capa_dosyasi_silmeyi_reddeder(self):
        self.kur()
        self.yaz(self.p / ".axet-code" / "memory" / "project_is-listesi.md", "- iş\n")
        self.listele()
        with mock.patch.object(Path, "read_bytes", side_effect=PermissionError("x")):
            with self.assertRaises(gt.Red) as cm:
                self.icerden_sil()
        self.assertIn("okunamadı", str(cm.exception))
        self.assertTrue((self.t / "eski" / "a.txt").exists())
        self.icerden_sil()                                                             # kontrol grubu: okunabiliyor
        self.assertFalse((self.t / "eski").exists())

    # --- ters bağ: adı normal yolla görünmeyen bağ ---
    def ham_bag(self, dizin: Path, ad: str, hedef: Path) -> None:
        gecici = self.tmp / f"gecici-bag-{len(self.hamlar)}"
        if not junction(gecici, hedef):
            self.skipTest("ÖLÇÜLEMEDİ: bağ yaratılamadı (yetki)")
        y = self.ham(dizin, ad)
        os.rename(self.ham(self.tmp, gecici.name), y)
        self.hamlar.append((y, os.name == "nt"))

    def test_ters_bag_adi_nokta_ile_biten_uc_vaka(self):
        for no, vaka in enumerate(("bağın adı", "klasörün adı", ".tmp içinde, komşusu aday")):
            with self.subTest(vaka=vaka):
                self.p = self.tmp / f"ters{no}"
                self.t = self.p / ".tmp"
                self.t.mkdir(parents=True)
                self.git(self.p, "init", "-q")
                self.kur()
                self.izin_ver()
                self.yaz(self.t / "hedef" / "h.txt", "h")
                eskit(self.t / "hedef")
                self.listele()                                                         # bağ plan SONRASI geldi
                if no == 0:
                    self.ham_bag(self.p, "bag.", self.t / "hedef")
                elif no == 1:
                    self.ham_yaz(self.p, "alt.", klasor=True)
                    self.ham_bag(Path(self.ham(self.p, "alt.")[4:] if os.name == "nt" else self.p / "alt."), "bag",
                                 self.t / "hedef")
                else:
                    self.ham_bag(self.t, "eski.", self.t / "hedef")
                r = self.sil()
                self.assertEqual(r.returncode, 0, self.cikti(r))
                self.assertIn(".tmp/hedef  — şu bağ buraya işaret ediyor", r.stdout)
                self.assertTrue((self.t / "hedef" / "h.txt").exists())
                self.assertFalse((self.t / "eski").exists())                           # kontrol grubu
                self.listele()
                self.assertNotIn("hedef", [a["yol"] for a in self.plan()["adaylar"]])

    def test_hedefi_okunamayan_bag_silmeyi_durdurur(self):
        self.kur()
        self.listele()
        if not junction(self.p / "bag", self.p):
            self.skipTest("ÖLÇÜLEMEDİ: bağ yaratılamadı (yetki)")
        with self.assertRaises(gt.Red) as cm:
            self.icerden_sil(bag_hedefi=lambda _p: "?")
        self.assertIn("hedefi okunamayan bağ", str(cm.exception))
        self.assertTrue((self.t / "eski" / "a.txt").exists())
        with mock.patch.dict(os.environ, self.env, clear=True), mock.patch.object(gt, "bag_hedefi", return_value="?"):
            r = gt.tara(self.p, 7, time.time())
        self.assertEqual(r["adaylar"], [])                                             # silinemeyecek şey sorulmaz
        self.icerden_sil()                                                             # kontrol grubu
        self.assertFalse((self.t / "eski").exists())

    def test_yola_isaret_etmeyen_reparse_noktasi_bag_sayilmaz(self):
        def st(etiket):
            return types.SimpleNamespace(st_mode=0o040777, st_file_attributes=0x410, st_reparse_tag=etiket)
        self.assertTrue(gt._baglanti_mi(st(0xA0000003)))                               # junction
        self.assertFalse(gt._baglanti_mi(st(0x9000001A)))                              # bulut yer tutucusu

    # --- plan ile silme arasında değişen aday ---
    def test_plandaki_tur_boyut_tarih_farkliysa_atlanir(self):
        self.kur()
        self.izin_ver()
        for alan, deger, ad in (("tur", "dosya", "tür"), ("boyut", 999, "boyut"), ("en_yeni_mtime", 1.0, "en yeni tarih"),
                                ("kimlik", "0:0", "kimlik")):
            self.listele()
            plan = self.plan()
            next(a for a in plan["adaylar"] if a["yol"] == "eski")[alan] = deger
            (self.t / gt.PLAN_ADI).write_text(json.dumps(plan), encoding="utf-8")
            r = self.sil()
            self.assertEqual(r.returncode, 0, self.cikti(r))
            self.assertIn(f".tmp/eski  — plan sonrası değişti ({ad} plandakiyle aynı değil)", r.stdout)
            self.assertTrue((self.t / "eski" / "a.txt").exists())
        self.listele()                                   # gerçek vaka: aynı boyut ve tarihte BAŞKA klasör aynı ada geldi
        ns = os.stat(self.t / "eski").st_mtime_ns
        os.rename(self.t / "eski", self.p / "kenara")
        self.yaz(self.t / "eski" / "baska.txt", "b")
        for y in (self.t / "eski" / "baska.txt", self.t / "eski"):
            os.utime(y, ns=(ns, ns))
        self.assertIn("plan sonrası değişti (kimlik plandakiyle", self.sil().stdout)
        self.assertTrue((self.t / "eski" / "baska.txt").exists())
        self.listele()                                                                 # kontrol grubu
        self.assertEqual(self.sil().returncode, 0)
        self.assertFalse((self.t / "eski").exists())

    def test_aygit_adli_girdi_yarim_silme_uretmez(self):
        if os.name != "nt":
            self.skipTest("aygıt adları yalnız Windows")
        self.kur()
        self.izin_ver()
        self.ham_yaz(self.t / "eski", "nul")
        t = time.time() - ESKI * 86400
        os.utime(self.t / "eski", (t, t))
        self.listele()
        self.assertEqual([a["yol"] for a in self.plan()["adaylar"]], ["kok.log"])
        self.assertEqual(self.sil().returncode, 0)
        self.assertTrue((self.t / "eski" / "a.txt").exists())

    # --- Z263: çalışma kipi — dört kol ---
    def test_kip_dort_kol(self):
        self.kur()
        self.izin_ver()
        self.listele()
        axet = "C:/x/axet-code.exe"
        for zincir, kanit in (
                ([("cmd.exe", None), ("axet-code.exe", [axet, "run", "--quiet", "gün sonu"])], "`axet-code run` kipi"),
                ("zincir yarım: deneme", "zincir yarım: deneme"),
                ([], "üst süreç bilgisi boş"),
                ([("axet-code.exe", None)], "komut satırı alınamadı"),
                ([("axet-code", ["axet-code", "tanimsiz"])], "tanınmadı")):
            r = self.sil(zincir=zincir)
            self.assertEqual(r.returncode, 2, (zincir, self.cikti(r)))
            self.assertIn(kanit, r.stderr)
            self.assertIn("hiçbir şey silinmedi", r.stderr)
            self.assertTrue((self.t / "eski" / "a.txt").exists() and (self.t / "kok.log").exists(), zincir)
        self.listele()                                        # listeleme etkilenmez, ret planı bozmaz
        for zincir, not_ in (([("axet-code.exe", [axet])], "KİP: etkileşimli aXet oturumu"),
                             ([("cmd.exe", None), ("explorer.exe", None)], "KİP: üst süreçlerde aXet yok")):
            r = self.sil(zincir=zincir)
            self.assertEqual(r.returncode, 0, (zincir, self.cikti(r)))
            self.assertIn(not_, r.stdout)
            self.assertFalse((self.t / "eski").exists())
            self.yaz(self.t / "eski" / "a.txt", "a")
            eskit(self.t / "eski")
            self.listele()

    # --- Ö2: sağ kalan mutantları öldüren testler ---
    def test_olc_bagin_icine_girmez(self):
        hedef = self.tmp / "dis-hedef"
        hedef.mkdir()
        self.yaz(hedef / "buyuk.bin", "x" * 1000)
        (self.t / "aday").mkdir()
        self.yaz(self.t / "aday" / "f.txt", "f")
        if not junction(self.t / "aday" / "bag", hedef):
            self.skipTest("ÖLÇÜLEMEDİ: bağ yaratılamadı (yetki)")
        o = gt.olc(str(self.t / "aday"))
        self.assertEqual((o["dosya"], o["boyut"], o["bag"]), (1, 1, 1), o)

    def test_on_kosul_realpath_dali_bag_tespiti_kacirsa_da_reddeder(self):
        os.rmdir(self.t)
        hedef = self.tmp / "baska"
        hedef.mkdir()
        if not junction(self.t, hedef):
            self.skipTest("ÖLÇÜLEMEDİ: bağ yaratılamadı (yetki)")
        with mock.patch.dict(os.environ, self.env, clear=True), mock.patch.object(gt, "bag_mi", return_value=False):
            with self.assertRaises(gt.Red) as cm:
                gt.on_kosul(self.p)
        self.assertIn("proje kökü dışında", str(cm.exception))

    def test_plan_bayat_ve_uygulanmis_plan_red(self):
        self.kur()
        self.izin_ver()
        self.listele()
        plan = self.plan()
        plan["zaman"] -= (gt.PLAN_OMRU_DK + 1) * 60
        (self.t / gt.PLAN_ADI).write_text(json.dumps(plan), encoding="utf-8")
        r = self.sil()
        self.assertEqual(r.returncode, 2, self.cikti(r))
        self.assertIn("dk eski", r.stderr)
        self.assertTrue((self.t / "eski").exists())
        self.listele()
        self.assertEqual(self.sil().returncode, 0)
        r = self.sil()
        self.assertEqual(r.returncode, 2)
        self.assertIn("zaten uygulandı", r.stderr)

    def test_plan_sonrasi_degisen_aday_atlanir(self):
        self.kur()
        self.izin_ver()
        self.listele()
        self.yaz(self.t / "eski" / "taze.txt", "t")        # aday plan sonrası değişti
        r = self.sil()
        self.assertEqual(r.returncode, 0, self.cikti(r))
        self.assertIn("plan sonrası değişti", r.stdout)
        self.assertTrue((self.t / "eski" / "a.txt").exists())
        self.assertFalse((self.t / "kok.log").exists())

    # --- korumalar ------------------------------------------------------------------------------------------------
    def test_is_listesi_ve_devir_notu_capasi_korur(self):
        self.kur()
        hafiza = self.p / ".axet-code" / "memory"
        self.yaz(hafiza / "project_is-listesi.md", "- rapor — durum: test · ayrıntı: `.tmp/eski/a.txt`\n")
        self.yaz(hafiza / "project_devir-x.md", "Kanıt .tmp/kok.log içinde.\n")
        r = self.listele()
        self.assertEqual(self.plan()["adaylar"], [])
        self.assertIn("capa       .tmp/eski", r.stdout)
        self.assertIn("capa       .tmp/kok.log", r.stdout)

    def test_ters_bag_adayi_korur_ve_hedefe_dokunulmaz(self):
        self.kur()
        if not junction(self.p / "bag", self.t / "eski"):
            self.skipTest("ÖLÇÜLEMEDİ: bağ yaratılamadı (yetki)")
        self.izin_ver()
        r = self.listele()
        self.assertIn("ters-bag   .tmp/eski", r.stdout)
        self.assertEqual([a["yol"] for a in self.plan()["adaylar"]], ["kok.log"])
        self.assertEqual(self.sil().returncode, 0)
        self.assertTrue((self.t / "eski" / "a.txt").exists())

    def test_kaldir_bagin_icine_girmez_hedef_korunur(self):
        hedef = self.tmp / "dis-hedef"
        hedef.mkdir()
        self.yaz(hedef / "degerli.txt", "v")
        (self.t / "aday").mkdir()
        self.yaz(self.t / "aday" / "f.txt", "f")
        if not junction(self.t / "aday" / "bag", hedef):
            self.skipTest("ÖLÇÜLEMEDİ: bağ yaratılamadı (yetki)")
        hatalar: list[str] = []
        baglar: list[str] = []
        with mock.patch.dict(os.environ, self.env, clear=True):
            gt.kaldir(str(self.t / "aday"), os.path.realpath(self.t), hatalar, baglar)
        self.assertEqual(hatalar, [])
        self.assertFalse((self.t / "aday").exists())
        self.assertTrue((hedef / "degerli.txt").exists())
        self.assertEqual(len(baglar), 1, baglar)

    def test_kaldir_tmp_disina_cozulen_yolu_silmez(self):
        self.yaz(self.p / "dis.txt", "d")
        hatalar: list[str] = []
        with mock.patch.dict(os.environ, self.env, clear=True):
            gt.kaldir(str(self.p / "dis.txt"), os.path.realpath(self.t), hatalar)
            gt.kaldir(str(self.t), os.path.realpath(self.t), hatalar)       # .tmp'nin kendisi
        self.assertTrue((self.p / "dis.txt").exists() and self.t.is_dir())
        self.assertEqual(len(hatalar), 2, hatalar)

    # --- ön koşul reddi -------------------------------------------------------------------------------------------
    def red(self, proje: Path, *ek: str):
        r = self.calistir(BETIK, "--project-dir", str(proje), *ek)
        self.assertEqual(r.returncode, 2, self.cikti(r))
        return r.stderr

    def test_on_kosul_ev_dizini_kanitsiz_ve_template(self):
        self.env["USERPROFILE"] = self.env["HOME"] = str(self.p)
        self.assertIn("ev dizini", self.red(self.p))
        self.env["USERPROFILE"] = self.env["HOME"] = str(self.tmp / "_ev")
        kanitsiz = self.tmp / "kanitsiz"
        (kanitsiz / ".tmp").mkdir(parents=True)
        self.assertIn("kanıtlanamıyor", self.red(kanitsiz))
        # Gerçek dizinler: `--plan-yok` — koruma bir mutasyonla düşse bile oraya plan dosyası yazılmaz.
        self.assertIn("template klonunun kendisi", self.red(AXET_HOME, "--plan-yok"))
        self.assertIn("sürücü kökü", self.red(Path(os.path.abspath(os.sep)), "--plan-yok"))
        self.listele()                                                     # kontrol grubu: geçerli proje

    def test_on_kosul_baska_yazimla_verilen_ev_ve_template(self):
        if os.name != "nt":
            self.skipTest("yol yazımları yalnız Windows")
        self.assertEqual(gt.sade_yol("\\\\?\\C:\\x\\y."), "C:\\x\\y.")
        self.assertEqual(gt.sade_yol("\\\\localhost\\C$\\x"), "C:\\x")
        self.assertEqual(gt.sade_yol("\\\\?\\UNC\\localhost\\C$"), "C:\\")
        self.assertEqual(gt.sade_yol("\\\\sunucu\\C$\\x"), "\\\\sunucu\\C$\\x")               # başka makine: dokunma
        self.assertEqual(gt.sade_yol(gt.ham_yol("\\\\sunucu\\p\\x")), "\\\\sunucu\\p\\x")
        bicimler = [lambda y: "\\\\?\\" + str(y), lambda y: "\\\\localhost\\" + str(y).replace(":", "$", 1)]
        ev = self.tmp / "_ev"
        self.git(ev, "init", "-q")
        self.yaz(ev / ".tmp" / "x", "x")
        for bicim in bicimler:
            if not os.path.isdir(bicim(ev)):
                continue                                       # yönetim paylaşımı kapalı olabilir; metin eşlemesi yukarıda
            self.assertIn("ev dizini", self.red(bicim(ev), "--plan-yok"))
            self.assertIn("template klonunun kendisi", self.red(bicim(AXET_HOME), "--plan-yok"))
            r = self.calistir(BETIK, "--project-dir", bicim(self.p), "--plan-yok")     # kontrol grubu
            self.assertEqual(r.returncode, 0, self.cikti(r))

    def test_on_kosul_tmp_bag_ya_da_dosya(self):
        os.rmdir(self.t)
        hedef = self.tmp / "baska"
        hedef.mkdir()
        if not junction(self.t, hedef):
            self.skipTest("ÖLÇÜLEMEDİ: bağ yaratılamadı (yetki)")
        self.assertIn("bir bağ", self.red(self.p))
        os.rmdir(self.t) if os.name == "nt" else os.unlink(self.t)
        self.yaz(self.t, "dosya")
        self.assertIn("dizin değil", self.red(self.p))

    # --- izin kuralı -----------------------------------------------------------------------------------------------
    def test_izin_desenleri_permissions_json_ile_ayni_ve_config_yolu_install_ile_ayni(self):
        import install
        kurallar = json.loads((AXET_HOME / "config" / "permissions.json").read_text(encoding="utf-8"))["rules"]
        for d in gt.SIL_IZIN_DESENLERI:
            self.assertEqual(kurallar["bash"].get(d), "ask", d)
        with mock.patch.dict(os.environ, self.env, clear=True):
            self.assertEqual(gt.global_config_yolu(), install.config_path())
            del os.environ["XDG_CONFIG_HOME"]
            self.assertEqual(gt.global_config_yolu(), install.config_path())

    def test_kazanan_karar_uzunluk_ve_esitlik(self):
        m = 'python "x/gecici_temizlik.py" --sil'
        self.assertEqual(gt.kazanan_karar({'*py" --sil*': "ask"}, m), "ask")
        self.assertIsNone(gt.kazanan_karar({"*rm -r *": "ask"}, m))
        self.assertEqual(gt.kazanan_karar({'*py" --sil*': "ask", "*temizlik.py*": "deny"}, m), "deny")
        self.assertEqual(gt.kazanan_karar({'*py" --sil*': "ask", "*x/gecici_*": "allow"}, m), "belirsiz")

    def test_proje_configindeki_uzun_allow_ask_i_ezerse_red(self):
        self.kur()
        self.izin_ver()
        self.yaz(self.p / ".axet-code.json", json.dumps(
            {"permissions": {"rules": {"bash": {"*gecici_temizlik.py*": "allow"}}}}))
        self.listele()
        r = self.sil()
        self.assertEqual(r.returncode, 2, self.cikti(r))
        self.assertIn("kazanan karar: allow", r.stderr)
        self.assertTrue((self.t / "eski").exists())

    # --- KORU taraması ---------------------------------------------------------------------------------------------
    def test_koru_taramasi_siniflanmamis_ad_yok_ve_kalibre(self):
        bulunan = gt.koru_taramasi(AXET_HOME)
        self.assertIn("sap_scratch", {a for a, _ in bulunan})              # doğru-pozitif: bilinen araç adı
        self.assertEqual(gt.siniflanmamis(bulunan), [], "yeni .tmp adı → SINIFLAMA'ya sınıfıyla ekle")
        sahte = self.tmp / "sahte"
        self.yaz(sahte / "scripts" / "a.py", 'p = kok / ".tmp" / "yeni_durum.json"\nq = ".tmp/baska-ad"\n')
        self.yaz(sahte / "scripts" / "tests" / "t.py", 'x = ".tmp/test-fikstur"\n')    # tests hariç
        eksik = {a for a, _ in gt.siniflanmamis(gt.koru_taramasi(sahte))}
        self.assertEqual(eksik, {"yeni_durum.json", "baska-ad"})


class KipTest(GeciciTest):
    """Üst süreç zinciri okuması. KAPSAM — bakılmayan: gerçek aXet motoru (adı `axet-code` yapılan Python kopyası)."""

    def test_alt_komut(self):
        for argv, beklenen in (
                ([], None), (["-d", "-y"], None), (["-c", "C:/run"], None), (["--cwd", "run"], None),
                (["--cwd=run"], None), (["-dc", "run"], None), (["-cC:/x", "run"], "run"),
                (["run", "x"], "run"), (["-c", "C:/a b", "run", "--quiet"], "run"), (["-d", "run"], "run"),
                (["--agent", "x", "-D", "y", "run"], "run"), (["team"], "team")):
            self.assertEqual(gt.alt_komut(argv), beklenen, argv)

    def test_zincir_yuru_yarim_tam_ve_en_yakin_axet(self):
        def yuru(tablo, kok=1):
            return gt.zincir_yuru(9, lambda n: tablo.get(n), lambda n: [f"argv{n}"], lambda n, _a: n == kok)
        self.assertEqual(yuru({9: (5, "sh"), 5: (1, "init")}), [("sh", None), ("init", None)])
        for yarim in ({}, {9: (5, "sh")}, {9: (5, "sh"), 5: (9, "py")}):       # kopuk · kopuk · döngü
            with self.assertRaises(gt.ZincirOkunamadi):
                yuru(yarim)
        # en yakın aXet'te durur; üstü okunamasa da karar verilebilir
        self.assertEqual(yuru({9: (5, "sh"), 5: (4, "axet-code.exe"), 4: (3, "axet-code.exe")}),
                         [("sh", None), ("axet-code.exe", ["argv4"])])

    def test_yeniden_kullanilan_surec_numarasi_ust_sayilmaz(self):
        # 9 → 5 (motor). 5'in başlangıcı 9'dan SONRA ise numara yeniden kullanılmıştır: motor gerçek üst değildir.
        for baslangic, beklenen in ((50, (5, "axet-code.exe")), (100, (5, "axet-code.exe")), (101, None)):
            tablo = {9: (5, 100, "python.exe"), 5: (1, baslangic, "axet-code.exe")}
            self.assertEqual(gt.win_ust(tablo, 9), beklenen, baslangic)
        self.assertIsNone(gt.win_ust({9: (5, 100, "python.exe")}, 9))                  # üst kapanmış
        self.assertIsNone(gt.win_ust({9: (0, 100, "x"), 0: (0, 0, "")}, 9))            # üst kaydı yok

    def test_yeniden_adlandirilmis_motor_da_motordur(self):
        for ad in ("axet-code.exe", "axet-code", "AXET-CODE-1.6.1.exe", "axet-code_yeni.exe"):
            with mock.patch.object(gt, "ust_surecler", return_value=[(ad, [ad, "run", "x"])]):
                self.assertEqual(gt.calisma_kipi()[0], "run", ad)
        self.assertFalse(gt._axet_mi("python.exe"))

    def test_posix_okuyuculari_sahte_veriyle(self):
        """Linux/macOS okuyucuları gerçek sistemde ÖLÇÜLMEDİ (CI yalnız Windows); ayrıştırma sahte `/proc` ve `ps` ile."""
        proc = self.tmp / "proc"
        for no, ad, ust, argv in ((9, "python3", 5, ["python3"]), (5, "axet-code", 4, ["axet-code", "-c", "/a b", "run"]),
                                  (7, "a) b", 6, ["x"]), (6, "bash", 1, ["bash"]), (1, "systemd", 0, ["init"])):
            self.yaz(proc / str(no) / "stat", f"{no} ({ad}) S {ust} 1 1\n")
            self.yaz(proc / str(no) / "cmdline", "\0".join(argv) + "\0")
        self.assertEqual(gt._zincir_proc(9, str(proc)), [("axet-code", ["axet-code", "-c", "/a b", "run"])])
        self.assertEqual([a for a, _ in gt._zincir_proc(7, str(proc))], ["bash", "systemd"])

        def karar(args_satiri: str) -> str:
            def ps(komut, **_k):
                metin = args_satiri if "-p" in komut else "9 5 python3\n5 1 /My Apps/axet-code\n1 0 /sbin/launchd\n"
                return subprocess.CompletedProcess(komut, 0, metin.encode(), b"")
            with mock.patch.object(gt.subprocess, "run", ps):
                zincir = gt._zincir_ps(9)
            with mock.patch.object(gt, "ust_surecler", return_value=zincir):
                return gt.calisma_kipi()[0]
        self.assertEqual(karar("/My Apps/axet-code run merhaba"), "run")
        self.assertEqual(karar("/My Apps/axet-code -d"), "etkilesimli")
        self.assertEqual(karar("/My Apps/axet-code -c /a b run x"), "okunamadi")   # sınır yok → ret yönü

    def test_calisma_kipi_beklenmeyen_hatada_okunamadi(self):
        with mock.patch.object(gt, "ust_surecler", side_effect=OSError("x")):
            self.assertEqual(gt.calisma_kipi()[0], "okunamadi")

    def sahte_axet(self) -> Path:
        """Adı `axet-code` olan gerçek süreç. Windows: `venv` başlatıcısının kopyası + `pyvenv.cfg` (adı değişmiş
        python.exe kopyası bu makinede uygulama denetimine takılıyor, 0xE0000027); yorumlayıcıyı alt süreç olarak açar,
        argümanlar aynen geçer. POSIX: yorumlayıcıya bağ."""
        d = self.tmp / "sahte"
        d.mkdir()
        if os.name != "nt":
            (d / "axet-code").symlink_to(Path(sys.executable).resolve())
            return d / "axet-code"
        nt = Path(sys.base_prefix) / "Lib" / "venv" / "scripts" / "nt"
        kaynak = next((nt / ad for ad in ("python.exe", "venvlauncher.exe") if (nt / ad).is_file()), None)
        if kaynak is None:
            self.skipTest(f"ÖLÇÜLEMEDİ: venv başlatıcısı yok: {nt}")
        shutil.copy2(kaynak, d / "axet-code.exe")
        self.yaz(d / "pyvenv.cfg", f"home = {sys.base_prefix}\n")
        return d / "axet-code.exe"

    def test_gercek_surec_zinciri(self):
        axet = self.sahte_axet()
        ic = f"import sys; sys.path.insert(0, {str(SCRIPTS)!r}); import gecici_temizlik as gt; print(gt.calisma_kipi()[0])"
        dis = f"import subprocess, sys; sys.exit(subprocess.run([{sys.executable!r}, '-c', {ic!r}]).returncode)"
        betik = self.yaz(self.tmp / "dis.py", dis)
        # `-c <değer>` hem Python'un hem aXet'in değer alan bayrağıdır: aynı komut satırı ikisinde de anlamlı.
        calistir = f"exec(open({str(betik)!r}, encoding='utf-8').read())"
        for ek, beklenen in ((["run", "gün sonu"], "run"), ([], "etkilesimli")):
            r = subprocess.run([str(axet), "-c", calistir, *ek], env=self.env, cwd=str(self.tmp), capture_output=True,
                               text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=120)
            if sys.platform == "darwin" and r.stdout.strip() == "okunamadi":
                continue   # macOS `ps` argüman sınırı vermez → ret yönünde belirsizlik kabul
            self.assertEqual(r.stdout.strip(), beklenen, (ek, self.cikti(r)))


if __name__ == "__main__":
    unittest.main()
