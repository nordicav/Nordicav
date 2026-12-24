# Var sajten ligger

**Nu:** GitHub Pages, domänen `avradar.org` (DNS hos Inleed). `avradar.eu` skickas vidare (301) av Inleeds domänfunktion.
**Senare, om vi köper webbhotell hos Inleed:** sajten är bara filer och kan flyttas utan omskrivning.

## Det som redan håller flytten enkel
- Inga servertjänster, ingen databas. Alla länkar är relativa eller byggs från `site.url` i `data.json`.
- Adresserna blir desamma, så sökmotorer och länkar påverkas inte.

## Vid flytt
1. Koppla `avradar.org` till webbhotellet och slå på https.
2. Ladda upp projektets filer (inte `.git`, `.github`, `scripts`).
3. GitHub kan fortsätta köra nattjobbet och skicka filerna till webbhotellet. Det kräver ett nytt steg i
   `.github/workflows/refresh.yml`. Inloggningen läggs in av ägaren som hemlighet i GitHub, aldrig i filerna.
4. Kontrollera att sidor, `data.json`, `feed.xml`, `sitemap.xml` och `history/log.jsonl` går att läsa,
   med rätt teckenkodning (UTF-8).
5. Byt DNS. Ta sedan bort domänen i GitHub Pages och filen `CNAME`.
6. `avradar.eu` kan då skickas vidare med `.htaccess` eller som i dag.

GitHub tillåter inte Pages för en betald nätbaserad tjänst, så flytten behövs före betaltjänster.
