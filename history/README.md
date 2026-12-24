# AVradars historik

**AVradars historik börjar 21 december 2026.** Historiken visar när AVradar har observerat en uppgift.
Den är inte en komplett historik över tillverkarens publiceringar före detta datum.

`log.jsonl` är en logg som bara växer: en JSON-rad per uppgift. Ingen rad ändras eller tas bort.
Den skrivs bara av nattkörningen. Rättelser läggs till för hand.

| Rad | Betyder |
|---|---|
| `observation` | Ett värde AVradar visade. `change`: `baseline` (fanns vid start), `new`, `value` (nytt värde), `text` (bara text, källa eller status) |
| `removed` | Uppgiften visas inte längre i AVradar. Säger inget om tillverkaren |
| `verified` | Värden som den dagen lästes i källan. Senaste datumet är `last_seen` |
| `correction` | En tidigare rad var AVradars fel |

- En ändring här är **inte** i sig ett släpp hos tillverkaren. Räkna bara rader som är `verified` och inte rättade.
- Saknas `verified` har värdet inte kunnat kontrolleras automatiskt.
- Senaste version och rättad säkerhetsversion hålls isär i fältet `field`.
