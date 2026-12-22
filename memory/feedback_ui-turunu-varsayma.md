---
name: ui-turunu-varsayma
description: Fiori ya da RAP denince Fiori Elements varsayılmaz; UI türü ve OData sürümü projede aranır, yazılı değilse sorulur
type: feedback
---

"Fiori", "RAP" ya da "ekran" sözü UI türünü söylemez. Tasarımdan ya da brifingden önce UI türünü (freestyle UI5 · Fiori
Elements) ve OData sürümünü (V2 · V4) projede ara: `AGENTS.md`, `sap-project.json`, proje hafızası, aynı paketteki mevcut
uygulamalar. Karar yazılıysa onu uygula; değilse kullanıcıya sor.

**Neden:** Ekip dersinde kullanıcı "kapsam yalnız Fiori/RAP" dedi; model bunu "Fiori Elements, V4" diye genelledi ve varsayım
tasarıma, üç uygulama brifingine ve bir RAP istemine girdi. Ekip ise başından beri freestyle UI5 ve OData V2 kullanıyordu;
kural yazılıydı, aranmadı.
**Nasıl uygulanır:** UI ya da servis geçen her tasarım ve brifinge teknoloji satırını açıkça yaz (ör. "freestyle UI5 · OData
V2"). Brifingi alan yalnız orada yazanı bilir.
Önceki kayıt: yok (aranan: `core/`, `memory/`, `skills-sap/sap-intake-triage` — Fiori Elements, freestyle)
Son-doğrulama: 2026-12-22 (ekip dersinden uyarlandı; aXet'te ayrıca ölçülmedi)
Applies-to: UI5 ve RAP işleri
