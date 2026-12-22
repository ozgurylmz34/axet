# aXet kancaları

Kanca, aXet.code'un belirli bir anda kendiliğinden çalıştırdığı küçük bir betiktir. Şablon, unutulabilen hatırlatmaları ve hızlı
kontrolleri kancayla yapar; ayrı bir komut çalıştırman gerekmez.

**Kanca güvenlik kapısı değildir.** aXet.code hata veren kancayı yok sayar ve işi sürdürür (ölçüldü, 1.6.1). Seni koruyan
katmanlar değişmedi: SAP yazma kapısı, izin kurallarındaki yasaklar, SAP yetkilerin ve commit öncesi kontrol. Reddeden iki kanca bu
katmanlara **ek**tir, onların yerine geçmez.

## Hangi kancalar var

| Kanca | Ne zaman | Ne yapar | Nerede |
|---|---|---|---|
| `axet-sablon-oturum-ozeti` | oturumun ilk mesajı | Açılış özetini (`session_brief.py`) çalıştırıp modele verir. 20 saniyede bitmezse modele "kendin çalıştır" der. İlk yanıt özet süresi kadar bekler (ölçülen 6–9 sn). | aXet projeleri |
| `axet-sablon-is-alim` | mesaj gönderince | Geliştirme isteğine benzeyen ilk mesajda iş alım sınıflamasını (`%sap-intake-triage`) hatırlatır. Oturumda bir kez. | SAP projesi |
| `axet-sablon-ders-oneri` | mesaj gönderince | Ekip ve proje hafızasından mesajla ilgili en çok 3 dersi yoluyla önerir (`%recall` ile aynı arama). Aynı dersi oturumda bir kez. | her yer |
| `axet-sablon-sap-baglayici` | her araçtan önce | Yerel SAP ABAP bağlayıcısının (`abap_*` araçları) transport, paket ve standart obje yazmalarını reddeder. Okuma serbesttir. | SAP paketi açıkken |
| `axet-sablon-canli-tazelik` | dosya düzenlemeden önce | SAP'de değiştiği kayıtlı bir objenin bayat yerel kaynağını düzenletmez, çekme komutunu verir. Çekince ret kalkar. | SAP projesi |
| `axet-sablon-duzenleme-sonrasi` | dosya düzenledikten sonra | JSON/XML/Python ayrıştırılıyor mu, kodlama bozuk mu, çakışma işareti kalmış mı bakar. SAP projesinde hızlı kaynak kurallarını ve çekme kaydını da denetler. Bulgu yoksa susar. | her yer |
| `axet-sablon-ajan-brifing` | alt ajan bitince | Verilen brifingde kapsam, çıktı biçimi, kanıt kuralı gibi en az iki öge eksikse sonuca not düşer. | her yer |
| `axet-sablon-sap-hata-ipucu` | araç hata verince | Başarısız SAP betiğinin çıktısına bilinen hata maddesinin yolunu ekler. | SAP projesi |
| `axet-sablon-ozet-koruma` | konuşma özetlenirken | Yarım iş, ölçüm, karar, değişen dosya ve açık soruların özette korunmasını ister. | her yer |

"SAP projesi" = bulunduğun klasörde ya da üstünde `sap-project.json` olan proje. "Dosya düzenleme" = `write`, `edit` ve
`multiedit` araçları. Kancaların modele verdiği metin `[aXet şablonu kancası: …]` etiketiyle başlar; tek istisna SAP bağlayıcısının
reddidir, o `Kesin yasak (şablon kancası, ek katman): …` diye başlar.

`axet-sablon-canli-tazelik` yalnız bulunduğun projenin dosyalarına bakar. Projedeki bir klasör bağının gösterdiği dosya dışarıdaki asıl yoluyla açılırsa susar. Canlıyı çekemiyorsan (bağlantı yok ya da obje SAP'de
silindi) model sana sorar; yerel dosyayı yine de düzenletmek istersen kancayı aşağıdaki gibi kapat.

## Kurulum ve güncelleme

Kancaları `install.py` global aXet ayarına yazar; `%guncelle` her koşuda eşitler. Koşul: **aXet.code 1.6.1 ya da üstü**. Daha eski
sürümde ya da sürüm ölçülemezse kanca yazılmaz ve bugünkü yöntem (kural metni ve skill'ler) sürer. SAP kancaları yalnız SAP paketi
açıkken kurulur. `python scripts/install.py --uninstall` yalnız şablonun kancalarını kaldırır; senin kancalarına dokunmaz.
`doctor` kancaların kurulu ve güncel olup olmadığını söyler.

## Bir kancayı kapatmak

aXet.code'da komut paletini aç, **Hooks** ekranında kancayı seçip `enter`'a bas. Aynı şeyi ayar dosyasında da yapabilirsin:

```json
{ "hooks_enabled": { "axet-sablon-ders-oneri": false } }
```

Kurulum ve `%guncelle` bu tercihini değiştirmez. Şablon kancasının kaydında elle yaptığın başka değişiklikler (örneğin `timeout`)
kalıcı değildir: kurulum ve `%guncelle` kaydı şablondaki hâline döndürür.

## Projedeki kancalara dikkat

Bir projenin kendi ayar dosyası (`.axet-code.json` ya da `axet-code.json`) da kanca taşıyabilir ve aXet.code onları **güven sorusu
sormadan** çalıştırır (ölçüldü, 1.6.1). Dışarıdan aldığın bir projede aXet açmadan önce o klasörde `python scripts/doctor.py`
çalıştır: bulunduğun klasördeki ve üst klasörlerdeki proje kancalarını komutlarıyla listeler.

## Sır koruması (`secret-guard`)

aXet.code'un içinde gelen `secret-guard` kancası kapalı gelir, şablon da açmaz. Ölçtüğümüz: transport numarası, GUID, hash,
`.conn_adt` adı ve ABAP kodu içeren üç mesajda yanlış alarm vermedi; AWS ve GitHub anahtarı biçimini durdurdu; düz yazılmış
parolayı (`password=…`, adres içindeki parola, "şifrem …") **durdurmadı**. Açmanda sakınca görmedik, ama SAP parolanı koruduğunu
varsayma: parolayı mesaja hiç yazma.

## Sınırlar

- İş alım ve ajan brifingi sözcük eşleştirir. İş alım için daha önce görülmemiş son 40 örnekte: 20 istekten 2'si kaçtı, 20 soru ve
  okuma mesajında gereksiz hatırlatma çıkmadı. Kaçan istekte skill ve kural metni yine geçerlidir.
- SAP bağlayıcısı kancası yazılan kodun içeriğini okumaz (örneğin standart tabloya doğrudan yazan satırı görmez). SAP kaynağı yazmak
  için şablonun kapılı aracını kullan.
- `abap_*` araçları motor içinde denenmedi, kanca aynı biçimde hazırlanmış yükle sınandı.
- Hata ipucu, bağlayıcı aracı yalnız `call_mcp_tool` üzerinden çağrıldığında çalışır.
- Özet koruma motorun belgesine göre yazıldı; özetleme anında çalıştığı henüz ölçülmedi.
- `response.*` kancaları alt ajanlarda çalışmaz; araç kancaları çalışır.
- Her kanca ayrı bir Python başlatır (ölçülen 110–230 ms). Araç kancaları her araç çağrısında bu süreyi ekler.

## Sorun giderme

Kancanın kendi hatası işi durdurmaz; zamanı, kanca adı, hata türü ve kod satırı `%LOCALAPPDATA%\axet-code\sablon-kanca\kanca-tani.log`
dosyasına yazılır. Mesajının, araç girdisinin ya da hata metninin kendisi kaydedilmez.

## Yeni kanca eklemek (bakımcı)

`config/kancalar.json`'a bir kayıt, `scripts/kancalar/` altına bir betik, buradaki tabloya bir satır ve `tests/test_kancalar.py`'ye
test. `install.py` ve `doctor.py` tabloyu okur, onlara kod eklenmez. Ölçülen motor kuralları:

- Komut yalnız boşluktan bölünür, tırnak tanınmaz; komutu `kanca_kurulum.komut()` üretir, elle yazma.
- Çıkış kodu 2 "engelle" demektir ve Python eksik dosyada 2 ile çıkar. Ret yalnız JSON ile, çıkış 0'la verilir.
- `tools` tam araç adı ister, joker çalışmaz. Araç yükünde oturum kimliği yoktur.
- `tool.execute.before` modele metin iletemez, yalnız reddeder. `tool.execute.after`'daki `output` çıktının tamamını değiştirir: özgün
  metni koruyan `_ortak.ek()` kullanılır.
- `timeout` alanı kancayı güvenilir biçimde kesmez; betik kısa kalmalıdır.
- `append_prompt` (`compact.before`) etkileşimli ekranda bir özetlemede ölçüldü (1.6.1): istenen başlıklar özete girdi.
