"""response.before — oturumun ilk mesajında açılış özetini (`scripts/session_brief.py`) koşar ve çıktısını bağlama ekler.

Modelin aynı komutu ayrıca çalıştırması gerekmez. Yalnız aXet projesinde (AGENTS.md'de session_brief.py geçen klasör) ve
oturumda bir kez. Süre bütçesi aşılır ya da betik hata verirse bağlama "kendin çalıştır" notu gider: özet hiçbir durumda
sessizce atlanmaz. Kanca kapalıysa ya da motor eskiyse çekirdekteki yöntem (model komutu kendisi çalıştırır) sürer.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _ortak import KLON, bir_kez, calistir  # noqa: E402

BUTCE = 20      # saniye; ölçülen: 6 sn (fetch'siz) · 9 sn (fetch'li)
AZAMI = 7000    # karakter; tam metin zaten .axet-code/acilis-brief.md'de
SATIR_AZAMI = 500
ETIKET = "[aXet şablonu kancası: oturum özeti] "


def kisalt(metin):
    """AZAMI'yi aşan özette EN UZUN bölümün satırlarını azaltır; hiçbir bölüm düşmez. Sondan kesmek sağlık, SAP ve iş
    listesini düşürüyordu ve model eksik bölümü eski özetten tamamlıyordu (ekranda ölçüldü 2026-12-22)."""
    if len(metin) <= AZAMI:
        return metin
    bolumler = []
    for satir in metin.splitlines():
        satir = satir if len(satir) <= SATIR_AZAMI else satir[:SATIR_AZAMI] + "…"
        if not bolumler or (satir[:1].strip() and satir.endswith(":")):
            bolumler.append([])
        bolumler[-1].append(satir)
    atilan = [0] * len(bolumler)

    def birlestir():
        return "\n".join("\n".join(b + ([f"  … {n} satır daha (tamamı .axet-code/acilis-brief.md)"] if n else []))
                         for b, n in zip(bolumler, atilan))
    while len(birlestir()) > AZAMI:
        i = max(range(len(bolumler)), key=lambda j: sum(map(len, bolumler[j])) if len(bolumler[j]) > 2 else 0)
        if len(bolumler[i]) <= 2:
            break
        bolumler[i].pop()
        atilan[i] += 1
    return birlestir()


def is_(yuk):
    proje = Path(str(yuk.get("cwd") or "."))
    agents = proje / "AGENTS.md"
    if not agents.is_file() or "session_brief.py" not in agents.read_text(encoding="utf-8-sig", errors="replace"):
        return None
    if not bir_kez(yuk, "oturum-ozeti"):
        return None
    betik = KLON / "scripts" / "session_brief.py"
    kendin = f'Oturum özetini kendin çalıştır: python "{betik.as_posix()}"'
    # Çıktı boruya değil dosyaya: süre aşımında betik öldürülse de başlattığı `git` boruyu açık tutar ve okuma, bütçeyi yok
    # sayarak onun bitmesini beklerdi. Bütçe burada tutulur; motorun `timeout` alanı kancayı kesmiyor.
    with tempfile.TemporaryFile() as cikti:
        p = subprocess.Popen([sys.executable, str(betik), "--project-dir", str(proje)], cwd=str(proje), stdout=cikti,
                             stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                             env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        try:
            kod = p.wait(timeout=BUTCE)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()   # yalnız doğrudan süreç; torunu beklemez
            return {"context": f"{ETIKET}Özet {BUTCE} saniyede bitmedi. {kendin}"}
        cikti.seek(0)
        metin = cikti.read().decode("utf-8", "replace").strip()
    if kod != 0 or not metin:
        return {"context": f"{ETIKET}Özet üretilemedi (çıkış {kod}). {kendin}"}
    metin = kisalt(metin)
    return {"context": f"{ETIKET}session_brief.py bu oturum için az önce çalıştırıldı, ilk yanıtın için YENİDEN ÇALIŞTIRMA "
                       "(oturum ortasındaki %basla taze çalıştırır). Çekirdeğin oturum açılışı kuralındaki özet budur; ilk "
                       f"yanıtında ondan aktar:\n\n{metin}"}


if __name__ == "__main__":
    calistir("oturum_ozeti", is_)
