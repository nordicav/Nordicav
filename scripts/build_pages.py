#!/usr/bin/env python3
"""Bygger statiska leverantörssidor (leverantor/<namn>/), leverantörsindex, sitemap.xml och robots.txt ur data.json och kev.json.
Uppdaterar också länklistan och titeln i index.html. Använder bara standardbiblioteket. Körs efter build_feed.py:
    python3 scripts/build_pages.py
Svenska sidor ligger i leverantor/, engelska i leverantor/en/. Översättningen tas ur i18n/en.json (data) och EN nedan (mallens egna texter).
Sidor för leverantörer där ingen version är läst får noindex så att sökmotorer inte ser tomma sidor."""
import json, os, re, html, datetime
import sys
import build_products
import build_dates
import pilot_yealink

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = json.load(open(os.path.join(root, 'data.json'), encoding='utf-8'))
try:
    KV = json.load(open(os.path.join(root, 'kev.json'), encoding='utf-8'))
except Exception:
    KV = None
BASE = D.get('site', {}).get('url', 'https://nordicav.github.io/Nordicav/').rstrip('/') + '/'
UPD = D['updated']
try:
    PROV = json.load(open(os.path.join(root, 'provenance.json'), encoding='utf-8'))
except Exception:
    PROV = {}
MON = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'maj': 5, 'jun': 6, 'jul': 7, 'aug': 8, 'sep': 9, 'okt': 10, 'nov': 11, 'dec': 12}
MONN = ['jan', 'feb', 'mar', 'apr', 'maj', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec']


LANG = 'sv'
try:
    _I18N = json.load(open(os.path.join(root, 'i18n', 'en.json'), encoding='utf-8'))
except Exception:
    _I18N = {'data': {}, 'ui': {}}
MONEN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
_DRE = re.compile(r'^(\d{1,2}(?:–\d{1,2})? )?(jan|feb|mars?|apr|maj|juni?|juli?|aug|sep|okt|nov|dec)[a-z]* (\d{4})$', re.I)

# mallens egna texter: svenska -> engelska
EN = {
    'Säkerhet': 'Security', 'Påverkar drift': 'Affects operations', 'Nytt': 'New', 'Rättat': 'Fixed',
    'Huvudmeny': 'Main menu', 'AVradar, startsidan': 'AVradar, home', 'Startsidan': 'Home', 'Alla leverantörer': 'All vendors', 'Leverantörer': 'Vendors',
    'AVradar, nya releaser': 'AVradar, new releases', 'Att se upp med': 'Watch out for',
    'Uppgifterna är hämtade från tillverkarnas publika sidor och sammanfattningarna är AI-skrivna och inte granskade. Läs alltid tillverkarens egen release note innan du uppdaterar. AVradar tar med professionell mötesrumsutrustning, inte konsumentprodukter. Data uppdaterad %s.':
        'The information comes from the manufacturers\' public pages, and the summaries are AI-written and not reviewed. Always read the manufacturer\'s own release note before you update. AVradar covers professional meeting room equipment, not consumer products. Data updated %s.',
    ' Vissa rader är inlästa manuellt.': ' Some rows were entered manually.', ' Ej läsbara senast: %d.': ' Could not be read last time: %d.',
    'Kontrolleras varje natt': 'Checked every night', 'Senast %s.%s%s': 'Last %s.%s%s', 'Delvis automatisk': 'Partly automatic',
    'Releaselistan kontrolleras varje natt, senast %s. Tabellraderna uppdateras manuellt.': 'The release list is checked every night, last %s. The table rows are updated manually.',
    'Automatisk firmwarekontroll: ej tillgänglig': 'Automatic firmware check: not available', 'Ingen offentlig firmwarelista hittad.': 'No public firmware list found.',
    'Inläst manuellt': 'Entered manually', 'Kontrolleras inte automatiskt. Öppna källan för aktuell version.': 'Not checked automatically. Open the source for the current version.',
    'Inte läst': 'Not read', 'Ingen version är inläst.': 'No version has been read.', 'Delvis kontrollerad': 'Partly checked',
    'CISA:s lista över utnyttjade sårbarheter kontrolleras varje natt, senast %s. Tillverkarens egna besked läses manuellt.': 'CISA\'s list of exploited vulnerabilities is checked every night, last %s. The manufacturer\'s own advisories are read manually.',
    'Inte fullständigt kontrollerad': 'Not fully checked', 'Tillverkarens egna besked är inte inlästa. Att inget visas betyder inte att inget finns.': 'The manufacturer\'s own advisories have not been read. Nothing shown does not mean there is nothing.',
    'Kontrolleras inte automatiskt.': 'Not checked automatically.', 'Inte inläst': 'Not entered', 'Livscykel': 'Lifecycle', 'Certifiering': 'Certification', 'Produktnyheter': 'Product news', 'Datastatus': 'Data status', 'Vad AVradar har läst': 'What AVradar has read',
    '%s firmware och release notes: senaste versioner | AVradar': '%s firmware and release notes: latest versions | AVradar',
    '%s: produkter och firmware | AVradar': '%s: products and firmware | AVradar',
    '%s: senast publicerade version %s%s. Produkter, firmware, release notes, säkerhetsläge och nyheter samlade för tekniker.': '%s: latest published version %s%s. Products, firmware, release notes, security status and news collected for technicians.',
    '%s: produkter och firmware för mötesrum. AVradar har ännu inte läst någon version från tillverkaren.': '%s: meeting room products and firmware. AVradar has not yet read any version from the manufacturer.',
    '%s firmware och produkter': '%s firmware and products',
    'Senast publicerade version: <b>%s</b>%s. AVradar har läst %d av %d spår för %s. %s': 'Latest published version: <b>%s</b>%s. AVradar has read %d of %d release tracks for %s. %s',
    'Det finns nya uppgifter de senaste två veckorna.': 'There is new information from the last two weeks.', 'Inget nytt de senaste två veckorna.': 'Nothing new in the last two weeks.',
    'AVradar har inte läst någon version från %s ännu. Produkterna nedan är listade, men utan versionsuppgifter. Använd tillverkarens egen sida för nuvarande firmware.': 'AVradar has not read any version from %s yet. The products below are listed without version information. Use the manufacturer\'s own page for current firmware.',
    'ISE 2027, Barcelona: stand %s.': 'ISE 2027, Barcelona: booth %s.', 'Senaste versioner%s': 'Latest versions%s', ', nyast först': ', newest first',
    'Version': 'Version', 'Datum': 'Date', 'Källa': 'Source', 'Nytt senaste två veckorna': 'New in the last two weeks', 'Officiell källa': 'Official source', 'Ej verifierad av tillverkaren': 'Not verified by the vendor', 'Behöver kontrolleras': 'Needs checking',
    'Kontrollerad %s': 'Checked %s', 'Ingen sammanfattning: release notes inte lästa.': 'No summary: release notes not read.',
    'Sammanfattning (AI-skriven, ej granskad)': 'Summary (AI-written, not reviewed)', 'Produkter och deras firmware': 'Products and their firmware',
    'Senast publicerad:': 'Latest published:', 'Enhetsspecifikt stöd för %s är ännu inte verifierat.': 'Device-specific support for %s has not been verified yet.', 'den versionen': 'that version',
    'Version inte läst för just den här produkten': 'Version not read for this particular product', 'Versionshistorik': 'Version history',
    'Listan är inte komplett: äldre versioner och produkter vi inte har läst saknas.': 'The list is not complete: older versions and products we have not read are missing.',
    '%s, tillagd i CISA:s lista över utnyttjade sårbarheter %s': '%s, added to CISA\'s list of exploited vulnerabilities %s', 'CISA KEV hämtad %s.': 'CISA KEV retrieved %s.',
    'Nyheter från tillverkaren': 'News from the manufacturer', 'Utgående produkter': 'Discontinued products', 'Ladda ner rättad firmware (direktlänk från Yealinks bulletin)': 'Download the fixed firmware (direct link from Yealink’s bulletin)', 'End of Sale (EOS): produkten säljs inte längre. Det betyder inte automatiskt att supporten har upphört. End of Life (EOL): produktens livscykel är avslutad. Tillverkarens support och underhåll kan ha upphört. End of Support: supporten upphör eller har upphört.': 'End of Sale (EOS): the product is no longer sold. This does not automatically mean support has ended. End of Life (EOL): the product lifecycle has ended. The manufacturer’s support and maintenance may have ended. End of Support: support is ending or has ended.',
    'Leverantörer av mötesrumsutrustning: firmware och release notes | AVradar': 'Meeting room equipment vendors: firmware and release notes | AVradar',
    'Alla leverantörer i AVradar: videobars, kameror, ljud, styrsystem, plattformar, rumsbokning och hanteringsverktyg, med senaste kända firmware.': 'All vendors in AVradar: video bars, cameras, audio, control systems, platforms, room booking and management tools, with the latest known firmware.',
    'Programvara': 'Software', '%s: versioner och produkter': '%s: versions and products', '%s versioner och release notes | AVradar': '%s versions and release notes | AVradar',
    '%s: produkter och versioner | AVradar': '%s: products and versions | AVradar', '%s: produkter och versioner. AVradar har ännu inte läst någon version.': '%s: products and versions. AVradar has not read any version yet.',
    'Senast hittade version: <b>%s</b>%s. AVradar har läst %d av %d spår för %s. %s': 'Latest version found: <b>%s</b>%s. AVradar has read %d of %d release tracks for %s. %s',
    'Versioner finns per produkt nedan. De kontrolleras inte automatiskt.': 'Versions are listed per product below. They are not checked automatically.',
    'Delvis inläst': 'Partly read', 'Release notes med datum, utan versionsnummer.': 'Release notes with dates, without version numbers.',
    'Versionerna för %s står per produkt nedan. Det är de senast hittade, inte bekräftat de senaste.': 'The versions for %s are listed per product below. They are the latest found, not confirmed to be the latest.',
    'AVradar har läst release notes från %s, men de anger inga versionsnummer. Datumen står per produkt nedan.': 'AVradar has read release notes from %s, but they state no version numbers. The dates are listed per product below.',
    'Sidorna AVradar har läst om %s anger inga versionsnummer.': 'The pages AVradar has read about %s state no version numbers.',
    'Vad betyder det?': 'What does it mean?', 'Viktiga händelser i korthet': 'Key events in brief', 'Vad har hänt?': 'What happened?', 'Berör': 'Affects', 'Åtgärd': 'Action', 'AVradars bedömning': "AVradar's assessment", 'AVradars förslag': "AVradar's suggestion", 'enligt källan': 'according to the source', 'Okänt': 'Unknown', 'Ja': 'Yes', 'Senaste version för %s: <b>%%s</b>%%s. AVradar har läst %%d av %%d spår för %%s. %%s': 'Latest version for %s: <b>%%s</b>%%s. AVradar has read %%d of %%d release tracks for %%s. %%s',
    'Registrerad version ligger under versionsgränsen i CVE-informationen.': "The recorded version is below the version limit in the CVE information.", 'Åtgärdad version enligt CVE-uppgiften:': 'Fixed version per the CVE record:',
    'AVradar har ännu inte verifierat %s hos Samsung.': 'AVradar has not yet verified %s with Samsung.',
    'Senaste Windows-version: <b>%s</b>%s. AVradar har läst %d av %d spår för %s. %s': 'Latest Windows version: <b>%s</b>%s. AVradar has read %d of %d release tracks for %s. %s',
    '%s: senaste Windows-version %s%s. Produkter, firmware, release notes, säkerhetsläge och nyheter samlade för tekniker.': '%s: latest Windows version %s%s. Products, firmware, release notes, security status and news collected for technicians.', 'Registrerad version berörs enligt Yealinks säkerhetsbulletin.': "The recorded version is affected according to Yealink's security bulletin.",
    'extern källa': 'external source', 'CVE-registret': 'CVE registry', 'Registrerad firmware:': 'Recorded firmware:', 'Åtgärdad version enligt bulletin:': 'Fixed version per bulletin:', 'Berörs enligt Yealinks säkerhetsbulletin': "Affected per Yealink's security bulletin",
    'AVradar har ännu inte verifierat %s i Yealinks publika firmwarekälla eller release notes.': "AVradar has not yet verified %s in Yealink's public firmware source or release notes.",
    'Uppgifterna är inte tillräckligt samstämmiga för att vi ska ersätta firmwareversionen automatiskt.': 'The information is not consistent enough for us to replace the firmware version automatically.', 'Yealinks firmwaresida': 'Yealink firmware page', 'Yealinks release note': 'Yealink release note', 'Nej, källorna är inte samstämmiga': 'No, the sources do not agree', 'Går versionerna ihop?': 'Do the versions agree?', 'Går bulletiner och firmware ihop?': 'Do the bulletins and firmware agree?',
    'Berört enligt bulletin': 'Affected per bulletin', 'Fixad enligt bulletin': 'Fixed per bulletin', 'Registrerad i AVradar': 'Recorded in AVradar', 'Aviseringar från tillverkaren': 'Notices from the manufacturer',
    'Säkerhetsbulletinen anger %s som åtgärdad version. AVradars firmwarekälla visar för närvarande %s. Uppgifterna är inte tillräckligt samstämmiga för att vi ska ersätta firmwareversionen automatiskt.': 'The security bulletin gives %s as the fixed version. AVradar\'s firmware source currently shows %s. The information is not consistent enough for us to replace the firmware version automatically.',
    'Versionerna tillhör olika serier och går inte att jämföra. Okänt om den registrerade versionen är rättad.': 'The versions belong to different series and cannot be compared. It is unknown whether the recorded version is fixed.', 'Ingen bedömning': 'No assessment', 'Ingen verifierad åtgärd': 'No verified action',
    'Översikt': 'Overview', 'Leverantörer och deras firmware': 'Vendors and their firmware',
    'Välj en tillverkare för att se produkter, senaste versioner, release notes och säkerhetsläge. Sidor där vi ännu inte har läst någon version är markerade.': 'Choose a manufacturer to see products, latest versions, release notes and security status. Pages where we have not yet read any version are marked.',
    'Senast uppdaterade': 'Recently updated', 'inte läst': 'not read',
    'Grupperade efter typ, nyast datum först i varje grupp. End of sale sist.': 'Grouped by type, newest date first in each group. Discontinued last.',
}


EN.update({
    'Firmwareversioner för Yealink MeetingBar %s, %s: källänkar, release notes och säkerhetsbulletiner.': 'Firmware versions for Yealink MeetingBar %s, %s: source links, release notes and security bulletins.',
    'och': 'and',
    'Rättelser och tips:': 'Corrections and tips:',
    'Statistik: vi räknar anonymt besök och sidvisningar med Cloudflare Web Analytics. Inga cookies.': 'Statistics: we count visits and page views anonymously with Cloudflare Web Analytics. No cookies.',
    '%s är en molntjänst som uppdateras av leverantören. Det finns ingen version att installera för själva tjänsten.': '%s is a cloud service updated by the vendor. There is no version to install for the service itself.',
    '%s: molntjänst för mötesrum. Uppdateras av leverantören.': '%s: cloud service for meeting rooms. Updated by the vendor.',
    'Molntjänst, uppdateras av leverantören': 'Cloud service, updated by the vendor',
})


def _(s):
    """Mallens egna texter."""
    return EN[s] if LANG == 'en' else s


def tr(s):
    """Texter ur data. Saknas översättningen visas originalet."""
    if LANG == 'sv' or not isinstance(s, str) or not s:
        return s
    r = _I18N['data'].get(s, _I18N['ui'].get(s.strip()))
    if r is not None:
        return r
    m = _DRE.match(s)
    if m:
        return '%s%s %s' % (m.group(1) or '', MONEN[MONN.index(m.group(2).lower()[:3])], m.group(3))
    return s


def esc(s):
    return html.escape(str(s), quote=True)


def slug(s):
    s = s.lower()
    for a, b in (('å', 'a'), ('ä', 'a'), ('ö', 'o'), ('é', 'e')):
        s = s.replace(a, b)
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def pdate(s):
    s = (s or '').lower()
    m = re.search(r'(\d{1,2})\s+(jan|feb|mar|apr|maj|jun|jul|aug|sep|okt|nov|dec)\w*\s+(\d{4})', s)
    if m:
        return datetime.date(int(m.group(3)), MON[m.group(2)], int(m.group(1)))
    m = re.search(r'(jan|feb|mar|apr|maj|jun|jul|aug|sep|okt|nov|dec)\w*\s+(\d{4})', s)
    if m:
        return datetime.date(int(m.group(2)), MON[m.group(1)], 15)
    return None


def sd(iso):
    y, mo, d = iso.split('-')
    return '%d %s %s' % (int(d), (MONEN if LANG == 'en' else MONN)[int(mo) - 1], y)


def strip(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s or '')).strip()


def split_who(who):
    m = re.match(r'(.*?)<small>(.*)</small>', who, re.S)
    return (strip(m.group(1)), strip(m.group(2))) if m else (strip(who), '')


UPDD = datetime.date.fromisoformat(UPD)
NEWCUT = UPDD - datetime.timedelta(days=14)
N = {}
GROUP = {}
for g, lst in D['vendors']:
    for k, lab in lst:
        N[k] = lab
        GROUP[k] = g
EX = D.get('ise', {})
K = {'sak': ('Säkerhet', 'crit'), 'drift': ('Påverkar drift', 'warn'), 'nytt': ('Nytt', 'auto'), 'fix': ('Rättat', 'ok')}

CSS = """
:root{--bg:#F4F5F3;--surface:#fff;--ink:#12171D;--muted:#4A5560;--line:#DCDFDA;--accent:#0E7C6B;--accent-ink:#0A5E51;--accent-soft:#E2F1EE;--bar:#12171D;--bar-ink:#E8ECEF;--bar-accent:#5EEAD4;--crit:#B42318;--crit-soft:#FDECEA;--warn:#9A5B00;--warn-soft:#FFF3DC;--ok:#067647;--ok-soft:#E6F6EC;--font-body:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;--font-display:Newsreader,Georgia,"Times New Roman",serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0E1216;--surface:#161C22;--ink:#ECEFF1;--muted:#A5AFB8;--line:#2A333B;--accent:#5EEAD4;--accent-ink:#7FF0DE;--accent-soft:#12302C;--bar:#0A0D10;--crit:#FF8A80;--crit-soft:#3A1916;--warn:#F5B35C;--warn-soft:#352610;--ok:#5AD08A;--ok-soft:#10301E;color-scheme:dark}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 var(--font-body);padding:0 max(16px,env(safe-area-inset-right,0px)) 0 max(16px,env(safe-area-inset-left,0px))}
a{color:var(--accent-ink)}
a:focus-visible,summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.wrap{max-width:980px;margin:0 auto}
header.bar{background:var(--bar);margin:0 calc(-1*max(16px,env(safe-area-inset-left,0px)));padding:0 max(16px,env(safe-area-inset-left,0px))}
header.bar .wrap{display:flex;align-items:center;gap:20px;min-height:60px;flex-wrap:wrap;padding-block:8px}
.logo{font-weight:700;font-size:20px;letter-spacing:-.02em;color:#fff;text-decoration:none}
.logo i{color:var(--bar-accent);font-style:normal}
.logo .rd{font-weight:400}
.logo small{font-size:.7em;font-weight:400;opacity:.65}
header.bar nav{display:flex;gap:18px;flex-wrap:wrap;font-size:14px;font-weight:500}
header.bar nav a{color:var(--bar-ink);text-decoration:none}
@media (max-width:760px){header.bar nav{gap:6px}header.bar nav a{border:1px solid rgba(255,255,255,.22);border-radius:999px;padding:4px 10px}}
.jump{display:flex;flex-wrap:wrap;gap:8px}.jump a{border:1px solid var(--line);background:var(--surface);border-radius:999px;padding:6px 12px;text-decoration:none;font-size:14px;font-weight:600}
section{scroll-margin-top:12px}
main{display:flex;flex-direction:column;gap:26px;padding-block:24px 56px}
.crumbs{font-size:13px;color:var(--muted)}
h1,h2,h3{font-family:var(--font-display);font-weight:600;margin:0;text-wrap:balance}
h1{font-size:clamp(28px,5vw,40px);line-height:1.12}
h2{font-size:clamp(21px,3vw,26px);line-height:1.2}
h3{font-size:19px;line-height:1.25}
h3.grp{margin:26px 0 6px;padding:9px 12px;border-radius:8px;background:var(--bar);color:#fff;font:700 17px/1.3 var(--font-body);display:flex;justify-content:space-between;gap:10px;scroll-margin-top:12px}
h3.grp span,.types a span{font-weight:400;opacity:.65}
.types{margin:12px 0 0}
.lead{margin:0;color:var(--muted);max-width:68ch}
.lbl{font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--accent-ink)}
.chip{display:inline-block;padding:2px 10px;border-radius:999px;font-size:12px;font-weight:600;white-space:nowrap}
.auto{background:var(--accent-soft);color:var(--accent-ink)}.warn{background:var(--warn-soft);color:var(--warn)}.crit{background:var(--crit-soft);color:var(--crit)}.ok{background:var(--ok-soft);color:var(--ok)}
.card{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:18px 20px;min-width:0}
.card.new{border-color:var(--accent);box-shadow:0 0 0 1px var(--accent)}
.grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr))}
.small{font-size:13px;color:var(--muted);margin:2px 0 0}
dl.kv{display:grid;grid-template-columns:auto 1fr;gap:4px 14px;margin:12px 0 0}
dl.kv dt{font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
dl.kv dd{margin:0;min-width:0;overflow-wrap:anywhere}
dl.kv small{display:block;color:var(--muted);font-size:12px}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}
details{margin-top:10px;font-size:13px}
details summary{cursor:pointer;font-weight:600;color:var(--accent-ink)}
details ul{list-style:none;margin:8px 0 0;padding:0;display:flex;flex-direction:column;gap:8px}
details li{display:flex;gap:8px;align-items:flex-start}
details li .chip{flex:none;font-size:11px;padding:1px 8px}
ul.plain{list-style:none;margin:0;padding:0;display:flex;flex-direction:column}
ul.plain li{display:flex;flex-direction:column;gap:2px;padding:12px 0;border-top:1px solid var(--line)}
ul.plain li:first-child{border-top:0;padding-top:0}
ul.plain b{font-weight:600}
.row2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.2fr);gap:4px 16px}
@media (max-width:640px){.row2{grid-template-columns:minmax(0,1fr)}}
.fine{font-size:12px;color:var(--muted);max-width:80ch;margin:0}
.cfl{margin-top:8px;padding:8px 10px;border-radius:8px;background:var(--warn-soft);font-size:13px}
.cfl b{display:block;color:var(--warn)}
.unv{margin-top:4px;font-size:13px;color:var(--warn)}
.row2>div,.ds li>span{min-width:0;overflow-wrap:anywhere}
.ds i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:8px;background:var(--muted)}
.ds li.d-ok i{background:var(--ok)}
.ds li.d-warn i{background:#D99000}
.ds li.d-off i{background:transparent;border:2px solid var(--muted)}
.vlist{columns:2 220px;column-gap:24px;list-style:none;margin:0;padding:0}
.vlist li{break-inside:avoid;padding:3px 0}
.empty{color:var(--muted)}
.vq{white-space:normal}
.aff{margin-top:8px;padding:8px 10px;border-radius:8px;background:var(--crit-soft);font-size:13px}
.aff b{display:block;color:var(--crit)}
.ln{display:block;margin-top:4px}
dl.ev{margin:8px 0 0;display:grid;grid-template-columns:minmax(0,150px) minmax(0,1fr);gap:6px 14px;font-size:14px}
dl.ev dt{font-weight:700;font-size:13px}
dl.ev dd{margin:0;min-width:0;overflow-wrap:anywhere}
dl.ev .ai{background:var(--accent-soft);padding:6px 10px}
dl.ev dt.ai{border-radius:8px 0 0 8px;color:var(--accent-ink)}
dl.ev dd.ai{border-radius:0 8px 8px 0;margin-left:-14px}
dl.ev dt small{display:block;font-weight:500;font-size:11px}
@media (max-width:640px){dl.ev{grid-template-columns:minmax(0,1fr);gap:2px}dl.ev dd{margin-bottom:8px}dl.ev dt.ai{border-radius:8px 8px 0 0}dl.ev dd.ai{border-radius:0 0 8px 8px;margin-left:0}}
"""


STATS = '<!-- Cloudflare Web Analytics, se /stat.js --><script src="/stat.js" defer></script><!-- End Cloudflare Web Analytics -->'


# Språkvalet följer med: en svensk sida skickar vidare till den engelska om annat språk än svenska är valt,
# och språklänken sparar det nya valet (samma nyckel som startsidan använder).
LANGJS = ("<script>(function(){var d=document,l=d.documentElement.lang,s=null;try{s=localStorage.getItem('lang')}catch(e){}"
          "if(l==='sv'&&s&&s!=='sv'&&location.pathname.indexOf('/leverantor/en/')<0){"
          "location.replace(location.pathname.replace('/leverantor/','/leverantor/en/')+location.hash);return}"
          "d.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('header a[hreflang]');"
          "if(a)try{localStorage.setItem('lang',a.getAttribute('hreflang'))}catch(x){}})})()</script>")


def head(title, desc, path, robots=None, ld=None, depth=2, index=False, up='../', alt=None, css=None):
    rel = '../' * depth
    url = BASE + path
    sub = path.replace('leverantor/en/', '').replace('leverantor/', '')
    other = 'leverantor/' + ('' if LANG == 'en' else 'en/') + sub
    sv_path, en_path = alt or ('leverantor/' + sub, 'leverantor/en/' + sub)
    if alt:
        other = sv_path if LANG == 'en' else en_path
    h = ['<!doctype html><html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' % LANG,
         '<title>%s</title>' % esc(title), '<meta name="description" content="%s">' % esc(desc),
         '<link rel="canonical" href="%s">' % esc(url),
         '<link rel="alternate" hreflang="sv" href="%s%s"><link rel="alternate" hreflang="en" href="%s%s">' % (BASE, sv_path, BASE, en_path)]
    if robots:
        h.append('<meta name="robots" content="%s">' % robots)
    h += ['<meta property="og:type" content="website"><meta property="og:locale" content="%s"><meta property="og:site_name" content="AVradar">' % ('en_GB' if LANG == 'en' else 'sv_SE'),
          '<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:url" content="%s">' % (esc(title), esc(desc), esc(url)),
          '<link rel="alternate" type="application/atom+xml" title="%s" href="%sfeed.xml">' % (_('AVradar, nya releaser'), rel),
          '<link rel="stylesheet" href="/fonts.css"><link rel="stylesheet" href="%s">' % (css or '../' * (depth - 1) + 'sida.css')]
    if ld:
        h.append('<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c'))
    h.append(STATS)
    # sidor utanför leverantor/ har ingen automatisk språkvidarekoppling (den skulle ladda om i en slinga)
    h.append(LANGJS if not alt else "<script>document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('header a[hreflang]');if(a)try{localStorage.setItem('lang',a.getAttribute('hreflang'))}catch(x){}})</script>")
    h.append('</head><body>')
    menu = [(rel + '#vy', 'My Radar' if LANG == 'en' else 'Min Radar'), (rel + '#sakerhet', _('Säkerhet')), (rel + '#firmware', 'Firmware'),
            (rel + '#kommande', 'News' if LANG == 'en' else 'Nyheter'), (rel + '#event', 'Events' if LANG == 'en' else 'Event'),
            ('' if index else up, _('Leverantörer')), (rel + 'om/' + ('?lang=en' if LANG == 'en' else ''), 'About AVradar' if LANG == 'en' else 'Om AVradar')]
    h.append('<header class="bar"><div class="wrap"><a class="logo" href="%s" aria-label="%s"><span aria-hidden="true">AV</span><span class="rd" aria-hidden="true">radar</span><i aria-hidden="true">.</i><small aria-hidden="true">org</small></a>'
             '<nav aria-label="%s">%s<a href="%s%s" hreflang="%s">%s</a></nav></div></header><main class="wrap">'
             % (rel, _('AVradar, startsidan'), _('Huvudmeny'), ''.join('<a href="%s">%s</a>' % m for m in menu), rel, other, 'sv' if LANG == 'en' else 'en', 'Svenska' if LANG == 'en' else 'English'))
    return ''.join(h)


def foot():
    return ('<p class="fine">%s <span class="mail" data-u="info" data-d="avradar.org">info [at] avradar.org</span></p><p class="fine">%s</p><p class="fine">%s</p><script src="/mail.js" defer></script></main></body></html>' % (_('Rättelser och tips:'), _('Uppgifterna är hämtade från tillverkarnas publika sidor och sammanfattningarna är AI-skrivna och inte granskade. Läs alltid tillverkarens egen release note innan du uppdaterar. AVradar tar med professionell mötesrumsutrustning, inte konsumentprodukter. Data uppdaterad %s.') % sd(UPD), _('Statistik: vi räknar anonymt besök och sidvisningar med Cloudflare Web Analytics. Inga cookies.')))


def conflict_box(c):
    return '<div class="cfl"><b>%s</b>%s %s <a href="%s" rel="noopener">Bulletin</a>%s</div>' % (_('Att se upp med'), esc(tr(c['text'])), esc(tr(c.get('extra', ''))), esc(c['url']), fix_link(c.get('fixed')))


def jump_links(page):
    """Genvägar inom en lång leverantörssida: en länk per avsnitt, i sidans ordning."""
    ids = [('Datastatus', 'status', 'Datastatus', 'Data status'), ('Viktiga händelser i korthet', 'handelser', 'Händelser', 'Events'),
           ('Senaste versioner%s', 'versioner', 'Versioner', 'Versions'), ('Produkter och deras firmware', 'produkter', 'Produkter', 'Products'),
           ('Versionshistorik', 'historik', 'Historik', 'History'), ('Säkerhet', 'sakerhet', 'Säkerhet', 'Security'),
           ('Nyheter från tillverkaren', 'nyheter', 'Nyheter', 'News'), ('Utgående produkter', 'utgaende', 'Utgående', 'Discontinued')]
    found = []

    def mark(m):
        title = m.group(1)
        for sv, anchor, short_sv, short_en in ids:
            if title.startswith(EN.get(sv, sv).split('%')[0] if LANG == 'en' else sv.split('%')[0]) and anchor not in [f[0] for f in found]:
                found.append((anchor, short_en if LANG == 'en' else short_sv))
                return '<section id="%s"><h2>%s</h2>' % (anchor, title)
        return m.group(0)

    page = re.sub(r'<section(?: id="[^"]*")?><h2>(.*?)</h2>', mark, page)
    # datastatus sist på sidan: viktig, men inte det första besökaren söker
    status = re.search(r'<section id="status">.*?</section>', page, re.S)
    if status:
        page = page[:status.start()] + page[status.end():]
        foot_at = page.rindex('</main>')
        foot_at = page.rindex('</section>', 0, foot_at) + len('</section>')
        page = page[:foot_at] + status.group(0) + page[foot_at:]
    if len(found) < 3:
        return page
    # datastatus sist i raden: besökaren söker oftast innehållet
    found.sort(key=lambda x: x[0] == 'status')
    nav = '<nav class="jump" aria-label="%s">%s</nav>' % ('On this page' if LANG == 'en' else 'På sidan', ''.join('<a href="#%s">%s</a>' % f for f in found))
    end = page.index('</section>', page.index('<h1')) + len('</section>')
    return page[:end] + nav + page[end:]


def software(k, rows):
    """Tjänster och programvara har versioner, inte firmware."""
    return k in ('Pexip', 'Smartsign', 'Webex', 'Zoom', 'Microsoft') or bool(rows) and all(r.get('g') in ('os', 'mg') for r in rows)


def data_status(k, rows, eol, news, sec, kev):
    """Visar bara grönt när nattkörningen faktiskt har läst uppgiften."""
    def last(kind):
        return max((e['fetched_date'] for e in PROV.values() if e['manufacturer'] == k and e['source_type'] in kind and e.get('fetched_date') and e['verification_status'] != 'read_failed'), default=None)
    failed = [e for e in PROV.values() if e['manufacturer'] == k and e['source_type'] != 'cisa_kev' and e['verification_status'] == 'read_failed']
    fw = last(('firmware_list', 'tech_notes'))
    arch = last(('firmware_archive',))
    hand = any(not r['ver'].startswith('Ingen version') for r in rows)
    pp = [p for p in D.get('products', []) if p['m'] == k]
    soft = software(k, rows)
    if fw:
        manual = _(' Vissa rader är inlästa manuellt.') if any(not r.get('checked') and not r['ver'].startswith('Ingen version') for r in rows) else ''
        miss = _(' Ej läsbara senast: %d.') % len(failed) if failed else ''
        f = ('warn' if failed else 'ok', _('Kontrolleras varje natt'), _('Senast %s.%s%s') % (sd(fw), miss, manual))
    elif arch:
        f = ('warn', _('Delvis automatisk'), _('Releaselistan kontrolleras varje natt, senast %s. Tabellraderna uppdateras manuellt.') % sd(arch))
    elif k == 'Allsee':
        f = ('off', _('Automatisk firmwarekontroll: ej tillgänglig'), _('Ingen offentlig firmwarelista hittad.'))
    elif hand:
        f = ('warn', _('Inläst manuellt'), _('Kontrolleras inte automatiskt. Öppna källan för aktuell version.'))
    elif any(p.get('ver') for p in pp):
        f = ('warn', _('Inläst manuellt'), _('Versioner finns per produkt nedan. De kontrolleras inte automatiskt.'))
    elif any(p.get('date') for p in pp):
        f = ('warn', _('Delvis inläst'), _('Release notes med datum, utan versionsnummer.'))
    else:
        f = ('off', _('Inte läst'), _('Ingen version är inläst.'))
    kv = KV['fetched_at'] if KV else None
    if kv and (sec or kev):
        s = ('warn', _('Delvis kontrollerad'), _('CISA:s lista över utnyttjade sårbarheter kontrolleras varje natt, senast %s. Tillverkarens egna besked läses manuellt.') % sd(kv))
    else:
        s = ('off', _('Inte fullständigt kontrollerad'), _('Tillverkarens egna besked är inte inlästa. Att inget visas betyder inte att inget finns.'))
    man = lambda x: ('warn', _('Inläst manuellt'), _('Kontrolleras inte automatiskt.')) if x else ('off', _('Inte inläst'), '')
    cert = [e for e in eol if e.get('status') == 'cert']
    out = [(_('Programvara') if soft else 'Firmware', f), (_('Säkerhet'), s), (_('Livscykel'), man([e for e in eol if e.get('status') != 'cert'])), (_('Certifiering'), man(cert)), (_('Produktnyheter'), man(news))]
    return '<section><h2>%s</h2><div class="card"><ul class="plain ds">%s</ul></div></section>' % (_('Datastatus'), ''.join(
        '<li class="d-%s"><span><i aria-hidden="true"></i><b>%s</b> %s</span><span class="small">%s</span></li>' % (c, a, esc(t), esc(x)) for a, (c, t, x) in out))


def coverage(k):
    """Vad som är läst och inte läst för en leverantör. Visas bara när data.json har uppgiften."""
    c = D.get('coverage', {}).get(k)
    if not c:
        return ''
    return '<section><h2>%s</h2><div class="card"><ul class="plain">%s</ul></div></section>' % (_('Vad AVradar har läst'), ''.join(
        '<li><b>%s</b><span class="small">%s</span></li>' % (esc(tr(h)), '<br>'.join(esc(tr(x)) for x in c[key]))
        for h, key in (('Läst', 'read'), ('Inte läst', 'unread')) if c.get(key)))


# leverantörer som testar den nya mallen (händelser med fakta och bedömning åtskilda, sammanslagen historik)


def source_kind(s):
    """Märkning för källor som inte är tillverkarens egna. Fältet type i data går före adressen."""
    u = s.get('url', '')
    kind = s.get('type') or ('cisa-kev' if re.match(r'https://(www\.)?cisa\.gov/known-exploited', u) else
                             'cisa' if re.match(r'https://(www\.)?cisa\.gov/', u) else
                             'cve' if re.match(r'https://(www\.cve\.org|cveawg\.mitre\.org)/', u) else
                             'extern' if re.match(r'https://(nvd\.nist\.gov|app\.opencve\.io)/', u) else '')
    return {'cisa-kev': 'CISA KEV', 'cisa': 'CISA', 'cve': _('CVE-registret'), 'extern': _('extern källa')}.get(kind, '')


def source_link(s):
    tag = source_kind(s)
    return '<a href="%s" rel="noopener">%s</a>%s' % (esc(s['url']), esc(tr(s['label'])), ' (%s)' % esc(tag) if tag else '')


def event(title, d):
    """En händelse. Regel (CLAUDE.md): hellre tomt än fel. Saknas underlag skrivs det ut, inget gissas."""
    if not d.get('sources'):
        raise ValueError('Händelse utan källa: %s' % title)

    def row(label, who, text, missing, ai=False):
        c = ' class="ai"' if ai and text else ''
        small = '<small>%s</small>' % who if text else ''
        value = esc(tr(text)) if text else '<span class="empty">%s</span>' % missing
        return '<dt%s>%s%s</dt><dd%s>%s</dd>' % (c, label, small, c, value)
    src = ', '.join(source_link(s) for s in d['sources'])
    # uppgifter från andra än tillverkaren står på egna rader
    ext = ''.join('<dt>%s<small>%s</small></dt><dd>%s</dd>' % (esc(tr(e['label'])), esc(_('extern källa')), esc(tr(e['text']))) for e in d.get('external', []))
    judged = bool(d.get('meaning')) and d.get('actionBy') != 'källa'
    return '<li><b>%s</b>%s<dl class="ev">%s%s%s%s%s<dt>%s</dt><dd>%s</dd></dl></li>' % (
        esc(tr(title)), ('<span class="small">%s</span>' % esc(tr(d['date']))) if d.get('date') else '',
        row(_('Vad har hänt?'), _('enligt källan'), d.get('happened'), _('Okänt')),
        row(_('Berör'), _('enligt källan'), d.get('affects'), _('Okänt')),
        row(_('Vad betyder det?'), _('AVradars bedömning'), d.get('meaning'), _('Ingen bedömning'), True),
        row(_('Åtgärd'), _('AVradars förslag') if judged else _('enligt källan'), d.get('action'), _('Ingen verifierad åtgärd'), judged),
        ext, _('Källa'), src)


def history(rels, prev):
    """Slår ihop releaselistan och tidigare tabellrader. En version visas en gång, nyast först."""
    seen = {}
    for x in rels:
        seen.setdefault(re.sub(r'\s+', ' ', x['text']).strip().lower(), (x['sort'], x['date'], x['text'], x['url']))
    for r in prev:
        d = pdate(r['date'])
        m = re.search(r'href="([^"]+)"', r['src'])
        seen.setdefault(re.sub(r'\s+', ' ', r['ver']).strip().lower(), (d.isoformat() if d else '', r['date'], r['ver'], m.group(1) if m else ''))
    return sorted(seen.values(), key=lambda v: v[0], reverse=True)


def vnum(s):
    m = re.search(r'\d+\.\d+\.\d+\.\d+', s or '')
    return tuple(int(x) for x in m.group(0).split('.')) if m else None


def version_check(k, bulletins, prods):
    """Jämför bulletinernas fixade versioner med AVradars firmwaredata. Ändrar aldrig firmwaredata."""
    fw = {p['name']: p for p in prods}
    need = {}
    for x in bulletins:
        for f in x.get('fixes', []):
            need.setdefault((f['product'], vnum(f['fixed'])[:2]), []).append((vnum(f['fixed']), f, x))
    out = []
    for (name, series), items in need.items():
        top = max(items, key=lambda i: i[0])
        p = fw.get(name, {})
        listed = vnum(p.get('ver'))
        state = 'unknown' if not listed or listed[:2] != series else ('ok' if listed >= top[0] else 'conflict')
        out.append((state, name, top, p, items))
    return sorted(out, key=lambda o: ({'conflict': 0, 'unknown': 1, 'ok': 2}[o[0]], o[1]))


def conflict_text(fixed, listed):
    return _('Säkerhetsbulletinen anger %s som åtgärdad version. AVradars firmwarekälla visar för närvarande %s. Uppgifterna är inte tillräckligt samstämmiga för att vi ska ersätta firmwareversionen automatiskt.') % (fixed, listed)


def exact_source(p):
    """Länk till just den sida där versionen står. Finns ingen sådan visas produktlistans länk."""
    for x in D['releases']:
        if x['m'] == p['m'] and p['ver'] in x['text'] and not x['text'].startswith('Avisering:'):
            return '<a href="%s" rel="noopener">%s</a>' % (esc(x['url']), _('Yealinks firmwaresida'))
    url = D.get('firmwareLinks', {}).get(p['name'])
    if url:
        return '<a href="%s" rel="noopener">%s</a>' % (esc(url), _('Yealinks release note'))
    return tr(p.get('src', ''))


def fix_link(fixed):
    """Direktlänk till den rättade filen, bara när bulletinen själv har den."""
    u = next((a.get('download') for a in D.get('advisories', []) if a['fixed'] == fixed), None)
    return '<span class="ln"><a href="%s" rel="noopener">%s</a></span>' % (esc(u), esc(_('Ladda ner rättad firmware (direktlänk från Yealinks bulletin)'))) if u else ''


def affected_box(listed, fixed, extra=''):
    """Registrerad version som ligger före den version bulletinen anger som rättad. Firmwaredata ändras aldrig."""
    seen = any(fixed in x['text'] for x in D['releases'] if not x['text'].startswith('Avisering:'))
    note = '' if seen else '<span class="ln">%s</span>' % esc(_('AVradar har ännu inte verifierat %s i Yealinks publika firmwarekälla eller release notes.') % fixed)
    return ('<div class="aff"><b><span aria-hidden="true">🔴</span> %s</b><span class="ln">%s <strong>%s</strong></span><span class="ln">%s <strong>%s</strong></span>%s%s</div>') % (
        esc(_('Registrerad version berörs enligt Yealinks säkerhetsbulletin.')), esc(_('Registrerad firmware:')), esc(listed),
        esc(_('Åtgärdad version enligt bulletin:')), esc(fixed), note + fix_link(fixed), extra)


def warned(w):
    """Varning när den registrerade versionen ligger före rättningen (samma regel som för Yealink)."""
    r = next((r for r in D['rows'] if r['id'] == w['row']), None)
    num = lambda s: tuple(int(x) for x in re.findall(r'\d+', s))
    if not r or num(r['ver']) >= num(w['fixed']):
        return ''
    return ('<div class="aff"><b><span aria-hidden="true">🔴</span> %s</b><span class="ln">%s <strong>%s</strong></span><span class="ln">%s <strong>%s</strong></span><span class="ln">%s</span></div>') % (
        esc(_('Registrerad version ligger under versionsgränsen i CVE-informationen.')), esc(_('Registrerad firmware:')), esc(r['ver']),
        esc(_('Åtgärdad version enligt CVE-uppgiften:')), esc(w['fixed']), esc(_('AVradar har ännu inte verifierat %s hos Samsung.') % w['fixed']))


def check_card(state, name, top, p, items):
    fixed, f, _x = top
    listed = p.get('ver')
    verdict, cls = {'conflict': (_('Nej, källorna är inte samstämmiga'), 'crit'), 'unknown': (_('Okänt'), 'warn'), 'ok': (_('Ja'), 'ok')}[state]
    reg = '<b>%s</b>%s %s' % (esc(tr(listed)), (', ' + esc(tr(p['date']))) if p.get('date') else '', exact_source(p)) if listed else _('Okänt')
    links = ', '.join('<a href="%s" rel="noopener">%s</a> (%s)' % (esc(x['sources'][0]['url']), esc(tr(x['sources'][0]['label'])), esc(g['fixed'])) for _n, g, x in items)
    extra = ''
    if state == 'conflict':
        extra = affected_box(listed, f['fixed'], '<span class="ln">%s</span>' % esc(_('Uppgifterna är inte tillräckligt samstämmiga för att vi ska ersätta firmwareversionen automatiskt.')))
    elif state == 'unknown' and listed:
        extra = '<p class="small">%s</p>' % esc(_('Versionerna tillhör olika serier och går inte att jämföra. Okänt om den registrerade versionen är rättad.'))
    return ('<li><b>%s</b><span><span class="chip vq %s">%s %s</span></span><dl class="ev"><dt>%s</dt><dd>%s</dd><dt>%s</dt><dd>%s</dd><dt>%s</dt><dd>%s</dd><dt>%s</dt><dd>%s</dd></dl>%s</li>') % (
        esc(name), cls, _('Går versionerna ihop?'), verdict, _('Berört enligt bulletin'), esc(tr(f['affected'])), _('Fixad enligt bulletin'), esc(f['fixed']),
        _('Registrerad i AVradar'), reg, _('Källa'), links, extra)


def vendor_page(k):
    name = tr(N[k])
    rows_all = [r for r in D['rows'] if r['m'] == k]
    rows = [r for r in rows_all if not r['id'].endswith('-prev')]
    prev = [r for r in rows_all if r['id'].endswith('-prev')]
    cloud = bool(rows) and all(r.get('cloud') for r in rows)
    read = [r for r in rows if not r['ver'].startswith('Ingen version') and not r.get('cloud')]
    for r in rows:
        r['_d'] = pdate(r['date'])
        r['_new'] = bool(r['_d'] and r['_d'] >= NEWCUT and not r['ver'].startswith('Ingen version'))
    srt = sorted(rows, key=lambda r: (r['ver'].startswith('Ingen version'), -(r['_d'].toordinal() if r['_d'] else 0)))
    prods = [p for p in D.get('products', []) if p['m'] == k]
    rels = sorted([x for x in D['releases'] if x['m'] == k], key=lambda x: x['sort'], reverse=True)
    kev = [i for i in (KV['items'] if KV else []) if i.get('m') == k]
    news = [u for u in D.get('upcoming', []) if u['m'] == k]
    eol = [e for e in D.get('eol', []) if e['m'] == k]
    sec = [s for s in D.get('security', []) if s.get('m') == k]
    # nytt = nya spår eller nya publicerade versioner i releaselistan (aviseringar räknas inte som versioner)
    anynew = any(r['_new'] for r in rows) or any(x['sort'] >= NEWCUT.isoformat() and not x['text'].startswith('Avisering:') for x in rels)
    latest = next(r for r in srt if r in read) if read else None
    soft = software(k, rows)
    title = (_('%s versioner och release notes | AVradar' if soft else '%s firmware och release notes: senaste versioner | AVradar') % name) if read else (_('%s: produkter och versioner | AVradar' if soft else '%s: produkter och firmware | AVradar') % name)
    if latest:
        who0 = split_who(latest['who'])[0]
        desc = (_('%s: senaste Windows-version %s%s. Produkter, firmware, release notes, säkerhetsläge och nyheter samlade för tekniker.') if latest['id'] == 'yealink-windows' else
                _('%s: senast publicerade version %s%s. Produkter, firmware, release notes, säkerhetsläge och nyheter samlade för tekniker.')) % (name, tr(latest['ver']), (' (' + tr(latest['date']) + ')') if latest['_d'] else '')
    elif cloud:
        desc = _('%s: molntjänst för mötesrum. Uppdateras av leverantören.') % name
    else:
        desc = (_('%s: produkter och versioner. AVradar har ännu inte läst någon version.') if software(k, rows) else
                _('%s: produkter och firmware för mötesrum. AVradar har ännu inte läst någon version från tillverkaren.')) % name
    if k == 'Yealink':
        # modellerna folk söker på ska synas i titel och beskrivning
        models = [p['name'] for p, _s, _r in build_products.products(sys.modules[__name__])]
        if models:
            short = ', '.join(m.replace('MeetingBar ', '') for m in models if m.startswith('MeetingBar '))
            other = [m for m in models if not m.startswith('MeetingBar ')]
            title = 'Yealink firmware: MeetingBar %s, %s | AVradar' % (short, ', '.join(other))
            desc = (_('Firmwareversioner för Yealink MeetingBar %s, %s: källänkar, release notes och säkerhetsbulletiner.')
                    % (short, (' ' + _('och') + ' ').join(other)))
    base = 'leverantor/en/' if LANG == 'en' else 'leverantor/'
    path = base + slug(k) + '/'
    ld = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'AVradar', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': _('Leverantörer'), 'item': BASE + base},
        {'@type': 'ListItem', 'position': 3, 'name': name, 'item': BASE + path}]}
    o = [head(title, desc, path, None if read or cloud else 'noindex,follow', ld, depth=3 if LANG == 'en' else 2)]
    o.append('<p class="crumbs"><a href="%s">AVradar</a> / <a href="../">%s</a> / %s</p>' % ('../' * (3 if LANG == 'en' else 2), _('Leverantörer'), esc(name)))
    o.append('<section><h1>%s</h1>' % (_('%s: versioner och produkter' if soft else '%s firmware och produkter') % esc(name)))
    if read:
        lead = _('Senast publicerade version: <b>%s</b>%s. AVradar har läst %d av %d spår för %s. %s')
        # kort produktnamn: första meningen, utan förbehållen om vad som inte är läst
        scope = re.split(r'<br ?/?>|\. |\s+(?=Övriga |Other |Styrning:|Control:)', (re.findall(r'<small>(.*?)</small>', tr(latest['who']), re.S) or [''])[0])[0].strip(' .')
        if scope and latest['id'] != 'yealink-windows' and not latest.get('noscope'):
            lead = _('Senaste version för %s: <b>%%s</b>%%s. AVradar har läst %%d av %%d spår för %%s. %%s') % esc(scope).replace('%', '%%')
        if latest['id'] == 'yealink-windows':
            lead = _('Senaste Windows-version: <b>%s</b>%s. AVradar har läst %d av %d spår för %s. %s')
        elif latest['st'] != 'auto':
            lead = _('Senast hittade version: <b>%s</b>%s. AVradar har läst %d av %d spår för %s. %s')
        o.append('<p class="lead">%s</p>' % (lead % (
            esc(tr(latest['ver'])), (', ' + esc(tr(latest['date']))) if latest['_d'] else '', len(read), len([r for r in rows if not r.get('cloud')]), esc(name),
            _('Det finns nya uppgifter de senaste två veckorna.' if anynew else 'Inget nytt de senaste två veckorna.'))))
    elif cloud:
        o.append('<p class="lead">%s</p>' % (_('%s är en molntjänst som uppdateras av leverantören. Det finns ingen version att installera för själva tjänsten.') % esc(name)))
    elif any(p.get('ver') for p in prods):
        o.append('<p class="lead">%s</p>' % (_('Versionerna för %s står per produkt nedan. Det är de senast hittade, inte bekräftat de senaste.') % esc(name)))
    elif any(p.get('date') for p in prods):
        o.append('<p class="lead">%s</p>' % (_('AVradar har läst release notes från %s, men de anger inga versionsnummer. Datumen står per produkt nedan.') % esc(name)))
    elif any(r.get('nover') for r in rows):
        o.append('<p class="lead">%s</p>' % (_('Sidorna AVradar har läst om %s anger inga versionsnummer.') % esc(name)))
    else:
        o.append('<p class="lead">%s</p>' % (_('AVradar har inte läst någon version från %s ännu. Produkterna nedan är listade, men utan versionsuppgifter. Använd tillverkarens egen sida för nuvarande firmware.') % esc(name)))
    if k in EX:
        o.append('<p class="small">%s</p>' % (_('ISE 2027, Barcelona: stand %s.') % esc(tr(EX[k]))))
    o.append('</section>')
    o.append(data_status(k, rows_all, eol, news, sec, kev))
    o.append(coverage(k))
    notes = [n for n in D.get('notes', []) if n['m'] == k and n.get('detail')]
    if notes:
        o.append('<section><h2>%s</h2><div class="card"><ul class="plain">%s</ul></div></section>' % (_('Viktiga händelser i korthet'), ''.join(event(n['title'], n['detail']) for n in notes)))
    bulletins = [x for x in D.get('bulletins', []) if x['m'] == k]
    checks = version_check(k, bulletins, prods) if bulletins else []
    if checks:
        o.append('<section><h2>%s</h2><div class="card"><ul class="plain">%s</ul></div></section>' % (_('Går bulletiner och firmware ihop?'), ''.join(check_card(*c) for c in checks)))
    # spår
    o.append('<section><h2>%s</h2><div class="grid">' % (_('Senaste versioner%s') % (_(', nyast först') if len(srt) > 1 else '')))
    for r in srt:
        t, dsc = split_who(tr(r['who']))
        unread = r['ver'].startswith('Ingen version')
        o.append('<article class="card%s" id="%s"><h3>%s</h3>%s' % (' new' if r['_new'] else '', esc(r['id']), esc(t), ('<p class="small">%s</p>' % esc(dsc)) if dsc else ''))
        o.append('<dl class="kv"><dt>Version</dt><dd><b>%s</b>%s</dd><dt>%s</dt><dd>%s</dd><dt>%s</dt><dd>%s</dd></dl>' % (
            esc(tr(r['ver'])), ('<small>%s</small>' % esc(tr(r['verNote']))) if r.get('verNote') else '', _('Datum'), esc(tr(r['date'])), _('Källa'), tr(r['src'])))
        hit = [c for c in checks if c[0] == 'conflict' and c[3].get('ver') == r['ver']]
        if hit:
            o.append(affected_box(r['ver'], hit[0][2][1]['fixed']))
        elif r.get('conflict'):
            o.append(conflict_box(r['conflict']))
        for x in bulletins:
            if x.get('warn', {}).get('row') == r['id']:
                o.append(warned(x['warn']))
        chips = []
        if r['_new']:
            chips.append('<span class="chip ok">%s</span>' % _('Nytt senaste två veckorna'))
        official = r['st'] == 'auto' and not re.search(r'action1\.com|h30434\.www3\.hp\.com', r['src'])
        chips.append('<span class="chip %s">%s</span>' % ('auto' if official else 'warn', _('Officiell källa') if official else _('Ej verifierad av tillverkaren') if r['st'] == 'auto' else _('Behöver kontrolleras')))
        if r.get('checked'):
            chips.append('<span class="small">%s</span>' % (_('Kontrollerad %s') % esc(sd(r['checked']))))
        o.append('<div class="chips">%s</div>' % ''.join(chips))
        if r.get('sum'):
            o.append('<details><summary>%s</summary><ul>%s</ul></details>' % (_('Sammanfattning (AI-skriven, ej granskad)'), ''.join(
                '<li><span class="chip %s">%s</span><span>%s</span></li>' % (K[a][1], _(K[a][0]), esc(tr(b))) for a, b in r['sum'])))
        else:
            o.append('<p class="small">%s</p>' % _('Ingen sammanfattning: release notes inte lästa.'))
        o.append('</article>')
    o.append('</div></section>')
    # produkter
    if prods:
        byid = {r['id']: r for r in rows_all}
        base = lambda p: re.sub(r'\s*\(End of sale.*?\)', '', p.get('kind') or '')
        kinds = list(dict.fromkeys(base(p) for p in prods))
        # gruppera bara när typerna samlar flera produkter, annars blir rubrikerna fler än nyttan
        grouped = len(prods) > 8 and 1 < len(kinds) <= len(prods) / 2
        o.append('<section><h2>%s</h2><div class="card">' % _('Produkter och deras firmware'))
        if grouped:
            first = ['Videobar', 'Rumssystem']
            kinds.sort(key=lambda k: (first.index(k) if k in first else 9 if k == 'Tillbehör' else 5, -sum(base(p) == k for p in prods)))
            o.append('<p class="small">%s</p>' % _('Grupperade efter typ, nyast datum först i varje grupp. End of sale sist.'))
            o.append('<nav class="jump types" aria-label="%s">%s</nav>' % ('Product type' if LANG == 'en' else 'Produkttyp', ''.join(
                '<a href="#typ-%s">%s <span>%d</span></a>' % (slug(x), esc(tr(x)), sum(base(q) == x for q in prods)) for x in kinds)))
            items = sorted(prods, key=lambda p: (kinds.index(base(p)), 'End of sale' in p.get('kind', ''),
                                                 -(pdate(p['date']).toordinal() if pdate(p.get('date')) else 0), p['name']))
        else:
            o.append('<ul class="plain">')
            items = sorted(prods, key=lambda p: (p.get('stream') is None and not p.get('ver'), p['name']))
        group = None
        for p in items:
            if grouped and base(p) != group:
                if group is not None:
                    o.append('</ul>')
                group = base(p)
                o.append('<h3 class="grp" id="typ-%s">%s <span>%d</span></h3><ul class="plain">' % (slug(group), esc(tr(group)), sum(base(q) == group for q in prods)))
            st = byid.get(p.get('stream')) if p.get('stream') else None
            if p.get('ver'):
                ver = '<b>%s</b>%s%s%s' % (esc(tr(p['ver'])), (', ' + esc(tr(p['date']))) if p.get('date') else '',
                                           (' ' + tr(p['src'])) if p.get('src') else '',
                                           ('<div class="small">%s</div>' % esc(tr(p['note']))) if p.get('note') else '')
            elif st and st.get('cloud'):
                ver = '<a href="#%s">%s</a>' % (esc(st['id']), _('Molntjänst, uppdateras av leverantören'))
            elif st and not st['ver'].startswith('Ingen version'):
                os_name = re.match(r'(RoomOS \d+)', st['ver'])
                ver = '%s <a href="#%s">%s</a>%s<div class="unv">%s</div>' % (
                    _('Senast publicerad:'), esc(st['id']), esc(tr(st['ver'])), (', ' + esc(tr(st['date']))) if st['_d'] else '',
                    esc(_('Enhetsspecifikt stöd för %s är ännu inte verifierat.') % (os_name.group(1) if os_name else _('den versionen'))))
            else:
                ver = '<span class="empty">%s</span>' % _('Version inte läst för just den här produkten')
            if not p.get('ver') and p.get('note'):
                ver += '<div class="small">%s</div>' % esc(tr(p['note']))
            hit = [c for c in checks if c[0] == 'conflict' and c[1] == p['name']]
            if hit:
                ver += affected_box(p['ver'], hit[0][2][1]['fixed'])
            elif p.get('conflict'):
                ver += conflict_box(p['conflict'])
            kind = '' if grouped and p.get('kind') == group else '<div class="small">%s</div>' % esc(tr(p['kind']))
            if k == 'Yealink':
                kind += build_products.link(sys.modules[__name__], p['name'])
            o.append('<li><div class="row2"><div><b>%s</b>%s</div><div>%s</div></div></li>' % (esc(tr(p['name'])), kind, ver))
        o.append('</ul></div></section>')
    # historik
    if rels or prev:
        o.append('<section><h2>%s</h2><div class="card"><ul class="plain">' % _('Versionshistorik'))
        for _sort, date, text, url in history([x for x in rels if not x['text'].startswith('Avisering:')], prev):
            mark = ''.join('<span class="ln"><span class="chip crit vq">%s</span></span>' % esc(_('Berörs enligt Yealinks säkerhetsbulletin'))
                           for c in checks if c[0] == 'conflict' and c[3]['ver'] in text and c[1] in text)
            o.append('<li><span class="small">%s</span><a href="%s" rel="noopener">%s</a>%s</li>' % (esc(tr(date)), esc(url), esc(tr(text)), mark))
        o.append('</ul><p class="small">%s</p></div></section>' % _('Listan är inte komplett: äldre versioner och produkter vi inte har läst saknas.'))
        warn = [x for x in rels if x['text'].startswith('Avisering:')]
        if warn:
            o.append('<section><h2>%s</h2><div class="card"><ul class="plain">%s</ul></div></section>' % (_('Aviseringar från tillverkaren'), ''.join(
                '<li><span class="small">%s</span><a href="%s" rel="noopener">%s</a></li>' % (esc(tr(x['date'])), esc(x['url']), esc(tr(x['text']))) for x in warn)))
    # säkerhet
    if kev or sec or bulletins:
        o.append('<section id="sakerhet"><h2>%s</h2><div class="card"><ul class="plain">' % _('Säkerhet'))
        for x in bulletins:
            html = event(x['title'], x)
            if x.get('warn') and warned(x['warn']):
                html = html[:-len('</li>')] + warned(x['warn']) + '</li>'
            o.append(html)
        if bulletins and D.get('bulletinNote', {}).get(k):
            o.append('<li><span class="small">%s</span></li>' % esc(tr(D['bulletinNote'][k])))
        for s in ([] if k == 'Yealink' and bulletins else sec):
            if s.get('detail'):
                o.append(event(s['detail'].get('title', s['title']), s['detail']))
                continue
            o.append('<li><b>%s</b><span class="small">%s</span></li>' % (esc(tr(s['title'])), esc(strip(tr(s['html'])))))
        for i in sorted(kev, key=lambda i: i['added'], reverse=True)[:10]:
            o.append('<li><b>%s %s</b><span class="small">%s</span></li>' % (esc(i['cve']), esc(tr(i['product'])), _('%s, tillagd i CISA:s lista över utnyttjade sårbarheter %s') % (esc(i.get('vendor', name)), esc(sd(i['added'])))))
        o.append('</ul>%s</div></section>' % ('<p class="small" style="margin-top:10px">%s</p>' % (_('CISA KEV hämtad %s.') % esc(sd(KV['fetched_at']))) if KV and kev else ''))
    if news:
        o.append('<section><h2>%s</h2><div class="card"><ul class="plain">' % _('Nyheter från tillverkaren'))
        for u in sorted(news, key=lambda u: u['date'], reverse=True):
            o.append('<li><b>%s</b><span class="small">%s %s</span></li>' % (esc(tr(u['product'])), esc(tr(u['note'])), tr(u['src'])))
        o.append('</ul></div></section>')
    if eol:
        o.append('<section><h2>%s</h2><p class="small">%s</p><div class="card"><ul class="plain">' % (_('Utgående produkter'), _('End of Sale (EOS): produkten säljs inte längre. Det betyder inte automatiskt att supporten har upphört. End of Life (EOL): produktens livscykel är avslutad. Tillverkarens support och underhåll kan ha upphört. End of Support: supporten upphör eller har upphört.')))
        for e in eol:
            o.append('<li><b>%s</b><span class="small">%s %s</span></li>' % (esc('; '.join(tr(x) for x in e['items'])), esc(tr(e['note'])), tr(e.get('src', ''))))
        o.append('</ul></div></section>')
    o.append(build_dates.vendor_section(sys.modules[__name__], k))
    o.append(foot())
    html = ''.join(o)
    if k == 'Yealink':  # pilot: firmware först, detaljer hopfällda
        html = pilot_yealink.build(sys.modules[__name__], html, checks, rows, prods)
    return html, bool(read), (latest['_d'] if latest else None), anynew, (tr(latest['ver']) if latest else '')


PRODUCT_PATHS = []


def build_lang(lang):
    global LANG
    LANG = lang
    base = 'leverantor/en/' if lang == 'en' else 'leverantor/'
    depth = 2 if lang == 'en' else 1
    out = os.path.join(root, *base.strip('/').split('/'))
    os.makedirs(out, exist_ok=True)
    if lang == 'sv':
        open(os.path.join(out, 'sida.css'), 'w', encoding='utf-8').write(CSS.strip() + '\n')
    info = {}
    for g, lst in D['vendors']:
        for k, _lab in lst:
            page, idx, dt, nw, ver = vendor_page(k)
            page = page if k == 'Yealink' else jump_links(page)
            d = os.path.join(out, slug(k))
            os.makedirs(d, exist_ok=True)
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(page)
            info[k] = (idx, dt, nw, ver)
    PRODUCT_PATHS.extend(build_products.build(sys.modules[__name__]))
    PRODUCT_PATHS.extend(build_dates.build(sys.modules[__name__]))
    # leverantörsindex
    o = [head(_('Leverantörer av mötesrumsutrustning: firmware och release notes | AVradar'),
              _('Alla leverantörer i AVradar: videobars, kameror, ljud, styrsystem, plattformar, rumsbokning och hanteringsverktyg, med senaste kända firmware.'), base, None,
              {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': _('Leverantörer'), 'url': BASE + base}, depth=depth, index=True)]
    o.append('<p class="crumbs"><a href="%s">AVradar</a> / %s</p><section><h1>%s</h1><p class="lead">%s</p></section>' % (
        '../' * depth, _('Leverantörer'), _('Leverantörer och deras firmware'), _('Välj en tillverkare för att se produkter, senaste versioner, release notes och säkerhetsläge. Sidor där vi ännu inte har läst någon version är markerade.')))
    newest = sorted([(v[1], k) for k, v in info.items() if v[1]], reverse=True)[:8]
    if newest:
        o.append('<section><h2>%s</h2><div class="card"><ul class="plain">' % _('Senast uppdaterade'))
        for dt, k in newest:
            o.append('<li><b><a href="%s/">%s</a>%s</b><span class="small">%s, %s</span></li>' % (slug(k), esc(tr(N[k])), ' <span class="chip ok">%s</span>' % _('Nytt') if info[k][2] else '', esc(info[k][3]), esc(sd(dt.isoformat()))))
        o.append('</ul></div></section>')
    for g, lst in D['vendors']:
        o.append('<section><h2>%s</h2><div class="card"><ul class="vlist">' % esc(tr(g)))
        for k, lab in lst:
            o.append('<li><a href="%s/">%s</a>%s</li>' % (slug(k), esc(tr(lab)), '' if info[k][0] else ' <span class="small">%s</span>' % _('inte läst')))
        o.append('</ul></div></section>')
    o.append(foot())
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(''.join(o))
    return info


def build():
    global LANG
    del PRODUCT_PATHS[:]
    info = build_lang('sv')
    build_lang('en')
    LANG = 'sv'
    # sitemap och robots
    urls = [(BASE, UPD), (BASE + 'om/', UPD), (BASE + 'utbildning/', UPD)] + [(BASE + b + x, UPD) for b in ('leverantor/', 'leverantor/en/') for x in [''] + [slug(k) + '/' for k, v in info.items() if v[0]]]
    urls += [(BASE + p, UPD) for p in PRODUCT_PATHS]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
        '<url><loc>%s</loc><lastmod>%s</lastmod></url>\n' % (esc(u), m) for u, m in urls) + '</urlset>\n'
    open(os.path.join(root, 'sitemap.xml'), 'w', encoding='utf-8').write(sm)
    open(os.path.join(root, 'robots.txt'), 'w', encoding='utf-8').write('User-agent: *\nAllow: /\nSitemap: %ssitemap.xml\n' % BASE)
    # startsidan: titel (engelska, läses av länkförhandsvisningar) och länklista
    ip = os.path.join(root, 'index.html')
    if os.path.exists(ip):
        s = open(ip, encoding='utf-8').read()
        s = re.sub(r'<title>[^<]*</title>', '<title>AVradar: firmware, security and news for meeting rooms</title>', s, count=1)
        links = '<!--VLINKS--><h2 id="vl-h">Leverantörer</h2><p class="sub">Hitta firmware, säkerhet och nyheter per tillverkare. Välj kategori.</p>' + ''.join(
            '<details class="vg"><summary>%s <span class="muted">(%d)</span></summary><ul class="vlist">' % (esc(g), len(lst) + (g == 'Hanteringsverktyg')) + ''.join(
                '<li><a href="%sleverantor/%s/">%s</a></li>' % (BASE, slug(k), esc(lab)) for k, lab in lst) + ('<li><a href="%sleverantor/sennheiser/">Sennheiser Control Cockpit</a></li>' % BASE if g == 'Hanteringsverktyg' else '') + '</ul></details>'
            for g, lst in D['vendors']) + '<!--/VLINKS-->'
        if '<!--VLINKS-->' in s:
            s = re.sub(r'<!--VLINKS-->.*?<!--/VLINKS-->', lambda m: links, s, flags=re.S)
        open(ip, 'w', encoding='utf-8').write(s)
        import build_start
        build_start.build(root)
    print('Byggde %d leverantörssidor, %d indexerbara.' % (len(info), sum(1 for v in info.values() if v[0])))
    # testsidan Min utrustning: ett fel här får inte stoppa den vanliga uppdateringen (sidan visar då sitt äldre datum)
    try:
        import build_utrustning
        build_utrustning.build(root)
    except Exception as e:
        print('VARNING: Min utrustning byggdes inte:', repr(e))


if __name__ == '__main__':
    build()
