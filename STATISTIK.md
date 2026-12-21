# Statistik och personuppgifter

**Mål:** kunna visa en leverantör hur mycket den syns och söks på, utan att samla in personuppgifter.

## Så görs det
- Verktyg: GoatCounter (öppen källkod, inga cookies, sparar ingen IP-adress). Alternativ: Plausible eller Cloudflare Web Analytics. Lägg adressen i `stats.js` (STATS_URL). Tom adress betyder ingen statistik.
- Besökaren får inga cookies och ingen lokal lagring för statistiken, så inget cookiebanner behövs för den. Kontrollera detta mot din egen tolkning och vid behov med jurist, särskilt om du lägger till fler verktyg.
- Respekterar Do Not Track och Global Privacy Control.

## Vad som räknas (bara räknare, aldrig personer)
| Räknare | Exempel | Används till |
|---|---|---|
| Sidvisningar | `/` | Trafik totalt |
| Tillverkare i filtret | `/h/vy/yealink` | Hur ofta en tillverkare väljs |
| Klick på källänk | `/h/kalla/neat` | Hur ofta besökare går vidare till tillverkarens sida |
| Sökträff på känt namn | `/h/sok/q-sys` | Vad som söks, utan fritext |
| Partnerkort | `/h/partner/goteborg` | Intresse per ort |

## Regler
1. Fritext från sökrutan skickas aldrig. Bara träffar mot en känd lista över tillverkare och produkter räknas.
2. Min vy sparas bara hos besökaren och skickas inte.
3. Rapportera aldrig siffror under 10 per period, så att ingen enskild besökare kan pekas ut.
4. Tala om för besökare vad som räknas, i en kort text längst ned på sidan.
5. Partner-anmälan innehåller bara företagsuppgifter. Ärenden på GitHub är offentliga, så be inte om personnamn, e-post eller telefon.

## Rapport till tillverkare
Månadsvis sammanställning: visningar av tillverkarens rad, klick på dess källänkar, antal gånger den valts i Min vy-filtret och antal sökträffar. Siffrorna är mätningar av NordicAV, inte försäljningsdata. Skriv det i rapporten.
