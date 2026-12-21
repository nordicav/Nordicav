# NordicAV

Sida för tekniker som underhåller mötesrum i Norden. Statisk sida (`index.html`) som läser `data.json` och `kev.json`.

## Vad som uppdateras automatiskt varje natt
- `kev.json`: CISA:s lista över aktivt utnyttjade sårbarheter, filtrerad på leverantörerna i `data.json`.
- `data.json`: nya mötesrumsrelease från Shures arkiv läggs till i listan över släpp.
- `feed.xml`: Atom-flöde över alla släpp.

## Vad som fortfarande är manuellt
Tabellraderna (senaste version per produkt), säkerhetsposter, jämförelsetabellen och sammanfattningarna. Se `scripts/PROCEDURE.md`.

## Sätta upp
1. Skapa ett publikt repo på GitHub och ladda upp allt i den här mappen.
2. Settings, Pages: Source "Deploy from a branch", branch `main`, mapp `/ (root)`.
3. Settings, Actions, General, Workflow permissions: "Read and write permissions".
4. Actions, "Uppdatera NordicAV", Run workflow för att testa direkt.

Sidan ligger sedan på `https://<ditt-konto>.github.io/<repo>/`.

## Partnerlista och statistik
- **Syns här:** besökare anmäler sitt företag via ärendeformuläret (`.github/ISSUE_TEMPLATE/syns-har.yml`). Du granskar ärendet och lägger etiketten `godkänd`. Då lägger `scripts/add_partner.py` in företaget i `partners.json` och stänger ärendet. Skriptet avvisar e-post, telefonnummer och adresser som inte är https. Ändra `site.repo` i `data.json` till `ditt-konto/ditt-repo` så visas länken på sidan.
- **Borttagning:** företag som vill bort skriver i formuläret "Ta bort eller ändra". Du tar bort posten i `partners.json`.
- **Statistik:** se `STATISTIK.md`. Sätt `STATS_URL` i `stats.js` när du har skapat ett GoatCounter-konto. Tom adress betyder ingen statistik.
- Etiketterna `partner-anmälan` och `godkänd` måste skapas i repot en gång (Issues, Labels).
