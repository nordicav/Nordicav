# Regler för AVradar

## Hellre tomt än fel
Gäller all data och all text, även det som skrivs av AI och nattliga jobb.

- Vet vi inte vem som berörs skriver vi "Berör: Okänt".
- Finns inget stöd för en åtgärd skriver vi "Ingen verifierad åtgärd".
- Räcker underlaget inte för en bedömning skriver vi "Ingen bedömning".
- Ingen AI-gissning. Ingen utfyllnad för att alla poster ska se lika ut.

## Källkedjan: rådata, källa, tolkning, åtgärd
- Varje påstående och rekommendation ska gå att spåra till en exakt källänk. Öppna länken och se att uppgiften står där.
- Fakta från källan och AVradars bedömning hålls isär.
- Gäller en rättning flera versionsserier anges alla, inte bara en.

## Leverantörsmallen (Cisco är referens)
Vad har hänt, Berör, Vad betyder det, Åtgärd, Källa (fältet `detail` i data.json).
Inför den på en leverantör i taget, efter att källorna är lästa. Lägg leverantören i `NYMALL` i scripts/build_pages.py.
Ägaren godkänner innan något nytt publiceras.
