# Regler för AVradar

## Hellre tomt än fel
Gäller all data och all text, även det som skrivs av AI och nattliga jobb.

- Vet vi inte vem som berörs skriver vi "Berör: Okänt".
- Finns inget stöd för en åtgärd skriver vi "Ingen verifierad åtgärd".
- Räcker underlaget inte för en bedömning skriver vi "Ingen bedömning".
- Ingen AI-gissning. Ingen utfyllnad för att alla poster ska se lika ut.

## Ordval
- Skriv "End of sale", inte "Slutsåld" eller "Slutsålda", även i svenska texter (ägaren 28 dec 2026). Gamla rader i historikloggen ändras inte.
- Livscykelstatus skrivs på engelska på alla fyra språken: "End of Sale (EOS)", "End of Life (EOL)", "End of Support". Förklaringen skrivs på sidans språk (ägaren 29 dec 2026). Kalla inget End of Life utan att källan gör det.

## Källkedjan: rådata, källa, tolkning, åtgärd
- Varje påstående och rekommendation ska gå att spåra till en exakt källänk. Öppna länken och se att uppgiften står där.
- Fakta från källan och AVradars bedömning hålls isär.
- Gäller en rättning flera versionsserier anges alla, inte bara en.
- En release note kan visa att en produkt fått en säkerhetsfix, men den bevisar inte att produkten är listad som berörd i CVE-posten. Håll isär de två. Nämner bara release noten produkten skriver vi det, och om en äldre version är berörd är ”Kan inte avgöras” tills CVE-posten eller en annan tydlig uppgift från tillverkaren kopplar dem.

## Källtyper (ägaren 1 jan 2027)
- Tillverkarens egna sidor är primärkälla. Bara de får stå som "enligt källan" i Vad har hänt, Berör och Åtgärd för en tillverkarpost.
- Externa källor (till exempel OpenCVE och NVD) får användas när de tillför något, men anges alltid som externa och presenteras aldrig som tillverkarens uppgift. Uppgiften står i `detail.external` (label, text) och källan i `sources` efter tillverkarens, med `"type": "extern"`.
- CISA KEV hålls isär från båda (`"type": "cisa-kev"`). Övriga: `"cisa"` och `"cve"` (CVE-registret). Varje källa som inte är tillverkarens egen ska ha `type`.
- Skriv vem värdet kommer från, till exempel "CVSS 4.0: 9,5 (kritisk) – enligt OpenCVE".

## Leverantörsmallen (Cisco är referens)
Vad har hänt, Berör, Vad betyder det, Åtgärd, Källa (fältet `detail` i data.json).
Mallen gäller alla leverantörssidor. Skriv `detail` först när källorna är lästa.
Ägaren godkänner innan något nytt publiceras.
Undantag (ägaren 24 dec 2026): det dagliga jobbet (före kl. 06) får publicera nyheter, nya versioner och varningar utan att fråga, när uppgiften är läst på tillverkarens eller myndighetens egen sida och har exakt källänk. Reglerna ovan gäller fullt ut. Osäkert, nya leverantörer och rättningar av gamla uppgifter föreslås bara.

## Historikloggen (history/log.jsonl)
- Bara växande. Ändra eller ta aldrig bort rader. Bara nattkörningen skriver observationer.
- Rättar vi ett eget fel i data: `python3 scripts/history.py rattelse <id> fel` (eller `ostyrkt`), så att det inte ser ut som att tillverkaren ändrat sig.
- Inga testvärden och inga interna förklaringar i loggen. Fyll inte på historik bakåt.
- Slutdatum ligger i `lifecycle.json`, tillverkarbesked i `statements.json`. Kalendern är inte publicerad förrän ägaren säger till.
- Ändra ett värde bara när det står ordagrant i källan. Ingen tolkning, inget uträknat datum.
- Ändras ett datum: uppdatera eller ta bort `previous_per_source` efter vad källan säger nu, så att en gammal uppgift inte hänger kvar.
- Går källan inte att läsa: rör varken värde, status eller `read`. Ta aldrig bort en post.
- "Tillverkaren ändrade datumet" får vi skriva bara om källan säger det (`previous_per_source`). "AVradar upptäckte ändringen" bara om en tidigare AVradar-observation finns i loggen (`previous_value`).

## Min utrustning (testversion, /min-utrustning/)
Regler från ägaren 28 dec 2026. Sidan byggs av `scripts/build_pages.py` (via `scripts/build_utrustning.py`).
- Efter build_pages.py ska `min-utrustning/index.html` alltid med i committen. Redigera den aldrig för hand.
- Versionerna följer data.json med samma verifieringsregler som övriga AVradar. Kan en källa inte verifieras ändras inget.
- Användarens sparade utrustning och registrerade version ändras aldrig. En nyare firmware visas som ny information bredvid.
- Säkerhetsbedömning visas bara där produktkopplingen är verifierad och godkänd av ägaren. I testversionen: ingen.
- "Källan senast läst" visas bara när läsningen faktiskt är loggad (provenance.json). Annars "Inget datum registrerat".
