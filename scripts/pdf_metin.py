#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pdf_metin.py — metin katmanlı PDF'in metnini UTF-8 basar (aXet `read_pdf` boş/hata dönünce).

Kullanım: python pdf_metin.py <dosya.pdf> [--cikti <metin.txt>]

`pdftotext` önce PATH'te, sonra Git for Windows kökünde (`ucrt64/bin`, `mingw64/bin`) aranır: Git onu getirir ama
PATH'e koymaz (ölçüldü, Git 2.56.1: yalnız `Git\\cmd` PATH'te). Çağrı daima `-enc UTF-8 -layout` ile yapılır;
bayraksız Windows'ta Türkçe harfler bozulur (ölçüldü: `Ş` düşer, `ı` → `i`).
Çıkış: 0 metin var · 2 dosya yok / pdftotext hata verdi · 3 metin boş · 4 pdftotext bulunamadı.
Boş metin belgenin taranmış olduğunu GÖSTERMEZ; yalnız bu aracın metin çıkaramadığını söyler.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

GIT_ALT_DIZINLER = ("ucrt64", "mingw64")
ARAC_ADI = "pdftotext.exe"


def _git_exec_path() -> str | None:
    """`git --exec-path` (ör. `C:/Program Files/Git/mingw64/libexec/git-core`); git yoksa None."""
    git = shutil.which("git")
    if not git:
        return None
    try:
        r = subprocess.run([git, "--exec-path"], capture_output=True, text=True, timeout=30,
                           stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return r.stdout.strip() or None


def git_kok_adaylari() -> list[Path]:
    """Git kurulum kökü adayları: `git` ikilisinin ve `--exec-path`'in üst klasörleri (en çok 4 düzey)."""
    adaylar: list[Path] = []
    for kaynak in (shutil.which("git"), _git_exec_path()):
        if not kaynak:
            continue
        for ust in list(Path(kaynak).parents)[:4]:
            if ust not in adaylar:
                adaylar.append(ust)
    return adaylar


def pdftotext_bul() -> tuple[str | None, str]:
    """(yol, nereden): PATH → Git kökü altı `ucrt64/bin` | `mingw64/bin`; bulunamazsa (None, 'yok')."""
    yol = shutil.which("pdftotext")
    if yol:
        return yol, "PATH"
    for kok in git_kok_adaylari():
        for alt in GIT_ALT_DIZINLER:
            aday = kok / alt / "bin" / ARAC_ADI
            if aday.is_file():
                return str(aday), f"Git kökü ({alt}/bin)"
    return None, "yok"


def komut(arac: str, pdf: Path) -> list[str]:
    return [arac, "-enc", "UTF-8", "-layout", str(pdf), "-"]


def main(argv: list[str] | None = None) -> int:
    for akis in (sys.stdout, sys.stderr):
        try:
            akis.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="Metin katmanlı PDF → UTF-8 metin (pdftotext)")
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--cikti", type=Path, help="metni bu dosyaya yaz (UTF-8); verilmezse ekrana bas")
    a = ap.parse_args(argv)
    if not a.pdf.is_file():
        print(f"HATA: dosya yok: {a.pdf}", file=sys.stderr)
        return 2
    arac, nereden = pdftotext_bul()
    if not arac:
        print("HATA: pdftotext bulunamadı (PATH'te yok; Git for Windows kökünde ucrt64/bin ve mingw64/bin altında da "
              "yok). PDF'i okuyamadım: kullanıcıdan metni ya da kaynak belgeyi iste.", file=sys.stderr)
        return 4
    try:
        r = subprocess.run(komut(arac, a.pdf), capture_output=True, timeout=300, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"HATA: pdftotext çalıştırılamadı ({arac}): {exc}", file=sys.stderr)
        return 2
    if r.returncode != 0:
        hata = r.stderr.decode("utf-8", errors="replace").strip()
        print(f"HATA: pdftotext çıkış {r.returncode} ({arac}): {hata}", file=sys.stderr)
        return 2
    metin = r.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n")  # Windows pdftotext CRLF basar
    if not metin.replace("\f", "").strip():
        print(f"BOŞ: pdftotext bu PDF'ten metin çıkarmadı ({arac}). Bu, belgenin taranmış olduğunu göstermez; "
              "kullanıcıya sor ya da metni/kaynak belgeyi iste.", file=sys.stderr)
        return 3
    if a.cikti:
        a.cikti.parent.mkdir(parents=True, exist_ok=True)
        a.cikti.write_text(metin, encoding="utf-8", newline="")  # LF; işletim sistemine göre çevrilmez
        print(f"pdf_metin: {len(metin)} karakter → {a.cikti} (pdftotext: {nereden})", file=sys.stderr)
    else:
        sys.stdout.write(metin)
        print(f"pdf_metin: {len(metin)} karakter (pdftotext: {nereden})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
