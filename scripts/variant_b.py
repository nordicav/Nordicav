"""Designpilot Variant B, endast Yealink. Ändrar utseende och ordning, inga uppgifter.

Får den färdiga sidan från vendor_layout och ritar om inledningen, Senaste firmware,
Behöver du agera och Produktsidor. Säkerhetsdetaljer och övriga hopfällda delar är oförändrade.
"""
import html
import json
import re

T = {
    'eyebrow': ('Leverantör', 'Manufacturer'),
    'lead': ('Firmware, säkerhetsbesked och produkter för Yealinks videobars, rumssystem och rumsdatorer, med länk till källan.',
             'Firmware, security notices and products for Yealink’s video bars, room systems and room computers, with links to the source.'),
    'updated': ('Data uppdaterad %s', 'Data updated %s'),
    'indep': ('Fristående sammanställning, inte Yealinks egen sida', 'Independent overview, not Yealink’s own site'),
    'alert': ('Senast hittade version berörs av en säkerhetsbulletin', 'Latest version found is affected by a security bulletin'),
    'fw': ('Senaste firmware', 'Latest firmware'),
    'fwnote': ('Senast hittade version per produkt. Kontrollera alltid källan före uppdatering.',
               'Latest version found per product. Always check the source before updating.'),
    'new': ('Ny', 'New'),
    'source': ('Källa', 'Source'),
    'details': ('Om versionen', 'About this version'),
    'about': ('Produktsida', 'Product page'),
    'act': ('Behöver du agera?', 'Do you need to act?'),
    'actlead': ('Jämför din egen version med uppgifterna ur Yealinks bulletiner.',
                'Compare your own version with the details from Yealink’s bulletins.'),
    'found': ('Senast hittade version', 'Latest version found'),
    'fixedb': ('Rättad version enligt bulletin', 'Fixed version according to the bulletin'),
    'g_check': ('Kontrollera själv', 'Check yourself'),
    'g_check_sub': ('Versionen vi har hittat avgör inte frågan.', 'The version we have found does not settle it.'),
    'g_ok': ('Senast hittade version har rättningen', 'Latest version found includes the fix'),
    'g_ok_sub': ('Det säger inget om din enhet. Har du en äldre version kan den vara berörd.', 'This says nothing about your device. An older version may be affected.'),
    'affected': ('Berörd', 'Affected'),
    'fixed': ('Rättad i', 'Fixed in'),
    'unknown': ('Okänt om %s är rättad (annan versionsserie).', 'Unknown whether %s is fixed (different version series).'),
    'only': ('Listan tar upp bulletiner som anger en rättad version.', 'The list covers bulletins that state a fixed version.'),
    'allsec': ('Alla säkerhetsuppgifter', 'All security information'),
    'prod': ('Produktsidor', 'Product pages'),
    'prodsub': ('Version, källa och säkerhet per produkt.', 'Version, source and security per product.'),
    'allprod': ('Alla produkter', 'All products'),
    'listseen': ('Firmwarelistan visade', 'The firmware list showed'),
    'checktag': ('Kontrollera: källorna visar olika versioner', 'Check: the sources show different versions'),
    'others': ('%d produkter till har bulletiner – jämför din version', '%d more products have bulletins – compare your version'),
    'morelead': ('Säkerhetsdetaljer, alla produkter, källjämförelse, historik med mera.', 'Security details, all products, source comparison, history and more.'),
    'frombull': ('Versionen kommer från säkerhetsbulletinen. Firmwarelistan visade en äldre.', 'The version comes from the security bulletin. The firmware list showed an older one.'),
    'first': ('att kontrollera först', 'to check first'),
    'r_red': ('Senast hittade version %s är berörd', 'Latest version found, %s, is affected'),
    'r_amber': ('Källorna visar olika versioner', 'The sources show different versions'),
    'r_fix': ('Rättad i %s enligt bulletin', 'Fixed in %s according to the bulletin'),
    'r_unver': ('Inte verifierad i firmwarekällan', 'Not verified in the firmware source'),
    'r_list': ('Firmwarelistan visade %s', 'The firmware list showed %s'),
    'show': ('Visa underlaget', 'Show the details'),
    'morefw': ('Fler produkter', 'More products'),
    'vsee': ('Se Behöver du agera?', 'See Do you need to act?'),
}

C = {
    'lead': ('Firmware, säkerhetsvarningar och supportdatum för Cisco, med länk till källan.',
             'Firmware, security warnings and support dates for Cisco, with links to the source.'),
    'indep': ('Fristående sammanställning, inte Ciscos egen sida', 'Independent overview, not Cisco’s own site'),
    'count': ('varningar att kontrollera', 'warnings to check'),
    'kevtag': ('Utnyttjas enligt CISA (KEV)', 'Exploited according to CISA (KEV)'),
    'show': ('Visa åtgärd och källor', 'Show action and sources'),
    'indep_any': ('Fristående sammanställning, inte leverantörens egen sida', 'Independent overview, not the vendor’s own site'),
    'count1': ('varning att kontrollera', 'warning to check'),
    'rel': ('%d av de %d finns i CISA:s lista över utnyttjade sårbarheter (röda).', '%d of the %d are in CISA’s list of exploited vulnerabilities (red).'),
    'rel1': ('Varningen finns i CISA:s lista över utnyttjade sårbarheter.', 'The warning is in CISA’s list of exploited vulnerabilities.'),
    'relall': ('Alla %d finns i CISA:s lista över utnyttjade sårbarheter.', 'All %d are in CISA’s list of exploited vulnerabilities.'),
    'cisa1': ('CISA:s lista har 1 post för %s.', 'CISA’s list has 1 entry for %s.'),
    'cisa': ('CISA:s lista har %d poster för %s.', 'CISA’s list has %d entries for %s.'),
    'cisa_all': ('Alla finns bland varningarna ovan.', 'All are among the warnings above.'),
    'cisa_none': ('Ingen av varningarna ovan handlar om dem. De gäller: %s.', 'None of the warnings above is about them. They concern: %s.'),
    'cisa_none1': ('Varningarna ovan handlar inte om den. Den gäller: %s.', 'The warnings above are not about it. It concerns: %s.'),
    'cisa_some': ('%d av dem finns bland varningarna ovan, övriga gäller: %s.', 'Number of them among the warnings above: %d. The others concern: %s.'),
    'under': ('%s står i listan under %s, inte under %s.', '%s is listed under %s, not under %s.'),
    'noassess': ('Ingen bedömning', 'No assessment'),
}

ICONS = {
    'bar': '<rect x="2" y="12" width="44" height="12" rx="6"/><circle cx="24" cy="18" r="3.5"/><circle cx="24" cy="18" r="1"/><path d="M8 18h8M32 18h8"/>',
    'camera': '<rect x="12" y="7" width="24" height="18" rx="6"/><circle cx="24" cy="16" r="5"/><path d="M18 31h12M24 25v6"/>',
    'panel': '<path d="M10 8h28l-3 20H13z"/><path d="M16 32h16"/>',
    'board': '<rect x="7" y="5" width="34" height="22" rx="2"/><path d="M15 33l3-6M33 33l-3-6"/>',
    'computer': '<rect x="9" y="12" width="30" height="13" rx="4"/><path d="M15 18.5h.01M21 18.5h12"/>',
    'device': '<rect x="14" y="8" width="20" height="20" rx="5"/><path d="M24 15v6"/>',
}
def icon(name, kind=''):
    n = name.lower()
    key = ('board' if 'board' in n else 'bar' if 'bar' in n else 'camera' if n.startswith(('uvc', 'smartvision')) or 'kamera' in kind.lower()
           else 'panel' if n.startswith(('ctp', 'mtouch', 'roompanel')) else 'computer' if n.startswith(('avhub', 'mcore', 'windows')) else 'device')
    return '<svg class="vi" aria-hidden="true" width="40" height="30" viewBox="0 0 48 36" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>' % ICONS[key]


CSS = '''<style>
main{gap:22px}
main h2,main h3,main h4,main summary,main .vsub,.vflow span,.vfw .nm,.vcard span,.vcount{overflow-wrap:anywhere;hyphens:auto;min-width:0}
.vhero{border-left:4px solid var(--accent);padding-left:18px}
.vhero .crumbs{margin-top:0}.vhero h1{font-size:clamp(30px,5.4vw,48px);margin:0 0 8px}
.vhero .lead{font-size:16px;color:var(--ink);max-width:58ch}
.vmeta{display:flex;flex-wrap:wrap;gap:2px 18px;margin:8px 0 0;padding:0;list-style:none;font-size:13px;color:var(--muted)}
.vhero .small{margin-top:4px}
section#agera h2,section#firmware h2,section#mer h2{font:700 21px/1.3 var(--font-body);border-left:4px solid var(--accent);padding-left:10px}
.vsub{font-size:13px;color:var(--muted);margin:4px 0 0}
.vcount{margin:14px 0 0;font-size:15px;font-weight:600}.vcount b{display:inline-block;min-width:28px;padding:1px 8px;margin-right:6px;border-radius:999px;background:var(--crit);color:var(--surface);text-align:center}.vcount.w b{background:var(--warn)}
.vcards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:12px;margin-top:10px;align-items:start}
.vcards details.vcard{margin:0;border:0;border-left:6px solid var(--crit);border-radius:12px;background:var(--crit-soft);font-size:14px;min-width:0}
.vcards details.vcard.w{border-color:var(--warn);background:var(--warn-soft)}
.vcards details.vcard>summary{display:block;list-style:none;cursor:pointer;padding:14px 16px;color:var(--ink)}
.vcard>summary::-webkit-details-marker{display:none}
.vcard summary span{display:block}
.vcard .top{display:flex!important;align-items:center;gap:10px;font-size:18px;line-height:1.3}
.vcard .tag{font-weight:600;color:var(--crit);margin-top:6px}.vcard.w .tag{color:var(--warn)}
.vcard .key{font-size:13px;margin-top:2px}
.vcard .go{font-size:13px;font-weight:600;color:var(--accent-ink);margin-top:8px}.vcard .go::after{content:' ▾'}.vcard[open] .go::after{content:' ▴'}
.vcard .vi{color:var(--crit)}.vcard.w .vi{color:var(--warn)}
.vcard .body{padding:0 16px 14px}.vcard .body p{margin:8px 0 0;font-size:13px}
.vflow{display:grid;grid-template-columns:minmax(0,1fr);gap:6px}
.vflow div{background:var(--surface);border-radius:8px;padding:8px 10px}
.vflow span{display:block;font-size:12px;line-height:1.35;color:var(--muted)}
.vflow strong{font-size:17px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.vflow i{display:none}
.vmore{margin-top:12px;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:4px 16px}
.vmore>summary{padding:8px 0;font-size:14px;white-space:normal}.vmore>summary small{display:block;font-weight:400;color:var(--muted)}
.vmore h4{font-size:13px;margin:12px 0 0;display:flex;gap:8px;align-items:center}
.vmore h4::before{content:'';width:9px;height:9px;border-radius:50%;background:var(--warn);flex:none}.vmore h4.good::before{background:var(--ok)}
.vrows{list-style:none;margin:6px 0 0;padding:0;display:block}
.vmore .vrows>li{display:block;padding:9px 0;border-top:1px solid var(--line)}
.vrows b{font-weight:600}.vrows .why{display:block;color:var(--warn)}
.vfoot{font-size:12px;color:var(--muted);margin:10px 0 0}
.vhead{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}.vhead>*{min-width:0}.vhead a{font-size:13px;font-weight:600;text-decoration:none}
.vlistc{list-style:none;margin:12px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:12px}
.vfw{display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 12px;align-content:start;align-items:center;background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:16px}
.vfw .vi{color:var(--accent)}
.vfw .nm{font-weight:600;line-height:1.35}.vfw .nm a{color:var(--ink);text-decoration:none}.vfw .nm a:hover{color:var(--accent-ink);text-decoration:underline}
.vfw .ver{grid-column:1/-1;font:600 26px/1.2 var(--font-display);font-variant-numeric:tabular-nums;overflow-wrap:anywhere;margin-top:4px}
.vfw .meta,.vfw .vnote,.vfw details{grid-column:1/-1;font-size:13px;margin:0}.vfw .meta,.vfw .vnote{color:var(--muted)}.vfw .vnote.w{color:var(--warn)}
.vfw details p{margin:4px 0 0;color:var(--muted)}
h3.vmorefw{font:700 14px/1.3 var(--font-body);color:var(--muted);margin:18px 0 0}
.vlistc.rows{margin-top:8px;gap:0 24px}
.vlistc.rows .vfw{background:none;border:0;border-top:1px solid var(--line);border-radius:0;padding:10px 0;grid-template-columns:32px minmax(0,1fr) auto;gap:1px 8px}
.vlistc.rows .vi{width:30px;height:23px;color:var(--muted)}
.vlistc.rows .ver{grid-column:3;grid-row:1;font:700 15px/1.3 var(--font-body);margin:0;text-align:right}
.vlistc.rows .meta,.vlistc.rows .vnote,.vlistc.rows details{grid-column:2/-1}
.vcard>summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.vfolds{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:0 20px;min-width:0}
.vfolds details.fold{border:0;border-radius:0;background:none;padding:0;border-top:1px solid var(--line)}
.vfolds details.fold:first-child{border-top:0}
.vfolds details.fold>summary{font:600 15px/1.4 var(--font-body);white-space:normal}
section#mer{margin-bottom:-10px}
@media (max-width:620px){.vhero{padding-left:12px}.vhero .lead{font-size:15px}.vhero .crumbs{margin-bottom:6px}.vcards{gap:8px}.vcards details.vcard>summary{padding:9px 12px}
main{gap:14px}.vhero h1{font-size:27px;margin-bottom:6px}.vhero .lead{font-size:14px}.vmeta,.vhero .small{font-size:12px}.vmeta{margin-top:4px}.vhero .crumbs{margin-bottom:4px}
section#agera>.vsub{display:none}.vcount{margin-top:8px}.vcard .top{font-size:16px}.vcard .top .vi{width:28px;height:21px}.vcard .tag{margin-top:2px}.vcard .key{line-height:1.4}.vcard .go{margin-top:2px}}
header.bar .vburger{display:none}
@media (max-width:760px){
header.bar.vmnav .wrap{gap:0 12px;justify-content:space-between;min-height:56px;padding-block:6px}
header.bar.vmnav .vburger{display:flex;align-items:center;gap:8px;min-height:44px;padding:0 14px;background:none;color:var(--bar-ink);border:1px solid rgba(255,255,255,.28);border-radius:10px;font:600 15px var(--font-body);cursor:pointer}
header.bar.vmnav .vburger:focus-visible{outline:2px solid var(--bar-accent);outline-offset:2px}
header.bar.vmnav nav{display:none;width:100%;flex-direction:column;gap:0;margin-top:6px}
header.bar.vmnav nav.open{display:flex}
header.bar.vmnav nav a{display:flex;align-items:center;min-height:48px;font-size:16px;border:0;border-top:1px solid rgba(255,255,255,.16);border-radius:0;padding:0 2px}
}
.vc .vcard{border-left:6px solid var(--crit);border-radius:12px;background:var(--crit-soft);padding:14px 16px;font-size:14px;min-width:0}
.vc .vcard.w{border-color:var(--warn);background:var(--warn-soft)}
.vc h3{font:700 16px/1.35 var(--font-body);margin:0;overflow-wrap:anywhere;hyphens:auto}
.vc .tag{display:block;margin-top:6px}.vc .key{margin-top:6px;font-size:13px;overflow-wrap:anywhere}.vc .key i,.vc .body i{font-style:normal;font-weight:600}
.vc details{margin:4px 0 0}.vc details>summary{min-height:32px;display:flex;align-items:center;font-weight:600;color:var(--accent-ink);cursor:pointer}
.vc .body>span{display:block;margin-top:8px;font-size:13px;overflow-wrap:anywhere}
.vfwc{list-style:none;margin:12px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:12px}
.vfwc>li{display:flex;flex-direction:column;gap:4px;min-width:0;background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.vfwc>li>b{font-size:14px;line-height:1.35;overflow-wrap:anywhere;hyphens:auto}.vfwc .pv{font:600 22px/1.25 var(--font-display);font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.vfwc .small{font-size:13px;color:var(--muted);margin:0;overflow-wrap:anywhere}
section#slutdatum h2,section#firmware+section h2{font:700 21px/1.3 var(--font-body);border-left:4px solid var(--accent);padding-left:10px}
.vrel{margin:6px 0 0;font-size:13px}
.vc .key .unsure{display:block;margin-top:6px;font-weight:600;color:var(--warn)}
.vnone{margin-top:10px;background:var(--surface);border:1px dashed var(--muted);border-radius:12px;padding:14px 16px}.vnone p{margin:4px 0 0;font-size:14px;color:var(--muted)}
section#produkter>h2{font:700 21px/1.3 var(--font-body);border-left:4px solid var(--accent);padding-left:10px}
.vnone,.vnone p,section#produkter,section#produkter *{overflow-wrap:anywhere;min-width:0}
section#produkter>h2{margin-bottom:10px}
</style>'''


def build(B, page, checks, rows, prods):
    i = 1 if B.LANG == 'en' else 0
    t = lambda k: T[k][i]
    esc, tr, D = B.esc, B.tr, B.D
    plinks = {}
    for p, _s, _r in B.build_products.products(B):
        plinks[p['name']] = (re.search(r'href="([^"]+)"', B.build_products.link(B, p['name'])).group(1), p)
    byname = {p['name']: p for p in prods}

    def a(url, label):
        return '<a href="%s" rel="noopener">%s</a>' % (esc(url.replace('&amp;', '&')), esc(label))

    def sources(html):
        f = re.findall(r'<a [^>]*href="([^"]+)"', html or '')
        return ' · '.join(a(u, t('source') if len(f) == 1 else '%s %d' % (t('source'), n + 1)) for n, u in enumerate(f))

    # ---- senaste firmware: samma poster och samma ordning som förut
    items = []
    order = lambda d: -(B.pdate(d).toordinal() if B.pdate(d) else 0)
    for r in sorted([r for r in rows if not r.get('cloud')], key=lambda r: order(r['date'])):
        if r['ver'].startswith('Ingen version'):
            continue
        title, dsc = B.split_who(tr(r['who']))
        name = re.sub(r'<[^>]+>', '', dsc).replace(' (Android)', '') or title
        if r['id'] == 'yealink-windows':
            name = 'Windows: Teams Rooms / Zoom Rooms'
        items.append((name, r['ver'], r['date'], r.get('verNote', ''), r['src'], r.get('_new')))
    shown = {x[0] for x in items}
    for p in prods:
        if p['name'] in plinks and p['name'] not in shown and p.get('ver'):
            d = B.pdate(p.get('date'))
            items.append((p['name'], p['ver'], p.get('date', ''), p.get('note', ''), p.get('src', ''), bool(d and d >= B.NEWCUT)))
    notes_raw = {p['name']: p.get('note', '') for p in prods}
    seen_re = re.compile(r'Firmwarelistan visade ännu (\d+(?:\.\d+)+) den (\d+ \w+(?: \d{4})?)')
    conflicts = {n: seen_re.search(v) for n, v in notes_raw.items() if seen_re.search(v or '')}
    # produkter med egen sida först, sedan övriga; nyast först, utan datum sist
    items.sort(key=lambda x: (x[0] not in plinks, order(x[2]) if B.pdate(x[2]) else 1))
    fw = []
    for name, ver, date, note, src, new in items:
        extra = ''
        if name in conflicts:
            extra = '<span class="vnote w">⚠ %s <a href="#agera">%s</a></span>' % (esc(t('frombull')), esc(t('vsee')))
        elif note and name.startswith('MeetingBoard'):
            extra = '<span class="vnote">%s</span>' % esc(tr(note))
        elif note:
            extra = '<details><summary>%s</summary><p>%s</p></details>' % (esc(t('details')), esc(tr(note)))
        label = '<a href="%s">%s →</a>' % (plinks[name][0], esc(name)) if name in plinks else esc(name)
        fw.append((name in plinks, '<li class="vfw">%s<span class="nm">%s%s</span><span class="ver">%s</span><span class="meta">%s · %s</span>%s</li>' % (
            icon(name), label, ' <span class="chip ok">%s</span>' % esc(t('new')) if new else '', esc(tr(ver)), esc(tr(date)), sources(tr(src)), extra)))

    # ---- behöver du agera
    by = {}
    for state, name, top, p, its in checks:
        by.setdefault(name, []).append((state, top, p))
    flow = lambda l1, v1, v2: '<div class="vflow"><div><span>%s</span><strong>%s</strong></div><i aria-hidden="true">→</i><div><span>%s</span><strong>%s</strong></div></div>' % (
        esc(l1), esc(v1), esc(t('fixedb')), esc(v2))
    crit, amber, check, good = [], [], [], []
    for name in sorted(by):
        group = sorted(by[name], key=lambda x: x[1][0])
        red = next((x for x in group if x[0] == 'conflict'), None)
        if red:
            _s, (_v, f, x), p = red
            seen = any(f['fixed'] in y['text'] for y in D['releases'] if not y['text'].startswith('Avisering:'))
            unver = '' if seen else ' · ' + esc(t('r_unver'))
            crit.append('<details class="vcard"><summary><span class="top">%s<b>%s</b></span><span class="tag">%s</span><span class="key">%s%s</span><span class="go">%s</span></summary><div class="body">%s<p>%s: %s</p>%s%s<p>%s · %s</p></div></details>' % (
                icon(name), esc(name), esc(t('r_red') % p['ver']), esc(t('r_fix') % f['fixed']), unver, esc(t('show')),
                flow(t('found'), p['ver'], f['fixed']), esc(t('affected')), esc(tr(f['affected'])),
                '' if seen else '<p>%s</p>' % esc(B._('AVradar har ännu inte verifierat %s i Yealinks publika firmwarekälla eller release notes.') % f['fixed']),
                '<p>%s</p>' % B.fix_link(f['fixed']) if B.fix_link(f['fixed']) else '',
                a(x['sources'][0]['url'], 'Bulletin'), sources(tr(p.get('src', '')))))
            continue
        lines = []
        for state, (_v, f, x), p in group:
            why = t('unknown') % p['ver'] if state == 'unknown' and p.get('ver') else ''
            lines.append((state, f, x, '<div>%s: %s. %s <b>%s</b>. %s%s</div>' % (
                esc(t('affected')), esc(tr(f['affected'])), esc(t('fixed')), esc(f['fixed']), a(x['sources'][0]['url'], 'Bulletin'),
                '<span class="why">%s</span>' % esc(why) if why else '')))
        if name in conflicts:
            m = conflicts[name]
            _s, f, x, _l = lines[-1]
            amber.append('<details class="vcard w"><summary><span class="top">%s<b>%s</b></span><span class="tag">%s</span><span class="key">%s · %s</span><span class="go">%s</span></summary><div class="body">%s<p>%s: %s</p><p>%s</p><p>%s</p></div></details>' % (
                icon(name), esc(name), esc(t('r_amber')), esc(t('r_fix') % f['fixed']), esc(t('r_list') % m.group(1)), esc(t('show')),
                flow('%s %s' % (t('listseen'), tr(m.group(2))), m.group(1), f['fixed']),
                esc(t('affected')), esc(tr(f['affected'])), esc(tr(notes_raw[name])), a(x['sources'][0]['url'], 'Bulletin')))
            continue
        row = '<li><b>%s</b>%s</li>' % (esc(name), ''.join(l[3] for l in lines))
        (good if all(l[0] == 'ok' for l in lines) else check).append((name, row))

    grp = lambda cls, h, sub, lst: '<h4 class="%s">%s</h4><p class="vfoot">%s</p><ul class="vrows">%s</ul>' % (cls, esc(t(h)), esc(t(sub)), ''.join(r for _n, r in lst)) if lst else ''
    others = [n for n, _r in check + good]
    more_list = '<details class="vmore"><summary>%s<small>%s</small></summary>%s%s</details>' % (
        esc(t('others') % len(others)), esc(', '.join(n.replace('MeetingBar ', '') for n in others)),
        grp('', 'g_check', 'g_check_sub', check), grp('good', 'g_ok', 'g_ok_sub', good)) if others else ''
    old_act = re.search(r'<section id="agera">.*?</section>', page, re.S).group(0)
    kev = ''.join(re.findall(r'<li><span>(CISA.*?)</span></li>', old_act))
    n = len(crit) + len(amber)
    head = '<p class="vcount"><b>%d</b> %s</p><div class="vcards">%s%s</div>' % (n, esc(t('first')), ''.join(crit), ''.join(amber)) if n else ''
    act = ('<section id="agera"><h2>%s</h2><p class="vsub">%s</p>%s%s<p class="vfoot">%s%s <a href="#sakerhet">%s →</a></p></section>' % (
        esc(t('act')), esc(t('actlead')), head, more_list, (kev + '<br>') if kev else '', esc(t('only')), esc(t('allsec'))))

    # ---- inledning
    first = re.search(r'<section>.*?</section>', page, re.S).group(0)
    h1 = re.search(r'<h1>.*?</h1>', first, re.S).group(0)
    rest_of_first = re.sub(r'^<section>|</section>$|<h1>.*?</h1>|<p class="lead">.*?</p>', '', first, flags=re.S)
    crumbs = re.search(r'<p class="crumbs">.*?</p>', rest_of_first, re.S)
    crumbs = crumbs.group(0) if crumbs else ''
    rest_of_first = rest_of_first.replace(crumbs, '')
    hero = '<section class="vhero">%s%s<p class="lead">%s</p><ul class="vmeta"><li>%s</li><li>%s</li></ul>%s</section>' % (
        crumbs, h1, esc(t('lead')), esc(t('updated') % B.sd(B.UPD)), esc(t('indep')), rest_of_first)

    fwsec = ('<section id="firmware"><div class="vhead"><h2>%s</h2><a href="#produkter">%s →</a></div><p class="vsub">%s</p><ul class="vlistc">%s</ul></section>' % (
        esc(t('fw')), esc(t('allprod')), esc(t('fwnote')), ''.join(h for top_, h in fw if top_)))
    rest = ''.join(h for top_, h in fw if not top_)
    if rest:
        fwsec = fwsec.replace('</section>', '<h3 class="vmorefw">%s</h3><ul class="vlistc rows">%s</ul></section>' % (esc(t('morefw')), rest))
    page = page.replace(first, hero, 1)
    page = re.sub(r'<nav class="jump">.*?</nav>', '', page, count=1, flags=re.S)
    old_fw = re.search(r'<section id="firmware">.*?</section>', page, re.S).group(0)
    page = page.replace(old_act, '')
    page = page.replace(old_fw, act + fwsec)
    page = re.sub(r'<section id="produktsidor">.*?</section>', '', page, count=1, flags=re.S)
    page = re.sub(r'(<section id="mer"><h2>.*?</h2>)', lambda m: m.group(1) + '<p class="vsub">%s</p>' % esc(t('morelead')), page, count=1)
    return finish(B, page)


def build_generic(B, page, k):
    """Samma upplägg för Cisco och tunna sidor. Texterna flyttas, inga nya bedömningar görs."""
    i = 1 if B.LANG == 'en' else 0
    t = lambda key: C[key][i]
    esc = B.esc
    cisco = k == 'Cisco'
    found = re.search(r'<section id="agera">.*?</section>', page, re.S)
    old_act = found.group(0) if found else ''

    if found:
        red, amber, detail_link, own = [], [], '', set()
        listed_all = {x['cve'] for x in (B.KV['items'] if B.KV else [])}
        records = B.D.get('security', []) + B.D.get('bulletins', [])
        lst = re.search(r'<ul class="plain act">(.*)</ul>', old_act, re.S).group(1)
        for cls, body in re.findall(r'<li( class="hot")?>(.*?)</li>', lst, re.S):
            m = re.match(r'<b>(.*?)</b>(.*)$', body, re.S)
            if not m:
                link = re.search(r'<a href="#sakerhet">.*?</a>', body, re.S)
                detail_link = link.group(0) if link else ''
                continue
            title, rest = m.groups()
            # varningens egna CVE: de i rubriken, annars den enda som posten nämner. Andra omnämnanden räknas inte.
            mine = set(re.findall(r'CVE-\d{4}-\d+', title))
            mine |= {y + n for y, n in re.findall(r'(CVE-\d{4}-)\d+ (?:och|and) (\d{4,})', title)}
            if not mine:
                text = rest + ' '.join(json.dumps(x, ensure_ascii=False) for x in records if x.get('m') == k and B.tr(x.get('title', '')) == html.unescape(title))
                named = set(re.findall(r'CVE-\d{4}-\d+', text))
                mine = named if len(named) == 1 else named & listed_all if '(CISA KEV)' in rest else set()
            own |= mine
            aff_re = r'<span><i>(?:Berör|Affects):</i>.*?</span>'
            hit = re.search(aff_re, rest, re.S)
            aff = hit.group(0) if hit else ''
            if not aff:  # versionsjämförelser och konflikter: berörd version ska synas direkt
                ver = re.findall(r'<span>((?:Berörd version|Affected version): .*?)</span>', rest, re.S)
                aff = ''.join('<span>%s</span>' % re.sub(r'<a [^>]*>Bulletin</a>', '', v) for v in ver)
            # det osäkra ska synas utan klick: samma mening som står under åtgärden
            unsure = re.search(r'(?:^|(?<=[.] ))[^.<>]*(?:kan inte avgöras|cannot be determined)[.]', re.sub(r'<[^>]+>', '. ', rest))
            if unsure:
                aff += '<span class="unsure">%s</span>' % unsure.group(0).strip()
            kev = '(CISA KEV)' in rest
            if not kev and mine & listed_all:
                kev = True
                rest += '<span class="small"><a href="https://www.cisa.gov/known-exploited-vulnerabilities-catalog" rel="noopener">%s</a> (CISA KEV)</span>' % esc(('CISA: kända angrepp', 'CISA: known exploited')[i])
            hot = kev or bool(cls)
            (red if hot else amber).append('<div class="vcard%s"><h3>%s</h3>%s%s<details><summary>%s</summary><div class="body">%s</div></details></div>' % (
                '' if hot else ' w', title, '<span class="tag">%s</span>' % esc(t('kevtag')) if kev else '',
                '<div class="key">%s</div>' % aff if aff else '', esc(t('show')),
                re.sub(aff_re, '', rest, count=1, flags=re.S)))
        n = len(red) + len(amber)
        nkev = sum('class="tag"' in c for c in red)
        rel = ''
        if nkev:
            key = 'rel1' if n == 1 else 'relall' if nkev == n else 'rel'
            rel = '<p class="vrel">%s</p>' % esc(t(key) if key == 'rel1' else t(key) % n if key == 'relall' else t(key) % (nkev, n))
        cisa = ''
        items = [x for x in (B.KV['items'] if B.KV else []) if x.get('m') == k]
        if items:
            here = [x for x in items if x['cve'] in own]
            other = ', '.join(sorted({x['product'] for x in items if x['cve'] not in own}))
            name = B.tr(B.N[k])
            text = t('cisa1' if len(items) == 1 else 'cisa') % ((name,) if len(items) == 1 else (len(items), name))
            if not other:
                text += ' ' + t('cisa_all')
            elif not here:
                text += ' ' + (t('cisa_none1') % ('%s, %s' % (other, items[0]['cve'])) if len(items) == 1 else t('cisa_none') % other)
            else:
                text += ' ' + t('cisa_some') % (len(here), other)
            # en röd varning kan stå i CISA:s lista under en komponent i stället för under tillverkaren
            text += ''.join(' ' + t('under') % (x['cve'], '%s %s' % (x['vendor'], x['product']), name)
                            for x in B.KV['items'] if x.get('m') != k and x['cve'] in own and nkev)
            cisa = '<p class="vfoot">%s %s</p>' % (esc(text), detail_link)
        partial = re.search(r'<p class="small">((?:(?!<p).)*)</p></div></section>$', old_act, re.S)
        intro = re.search(r'<div class="card"><p>(.*?)</p>', old_act, re.S)
        cards = '<p class="vcount%s"><b>%d</b> %s</p>%s<div class="vcards vc">%s</div>' % ('' if red else ' w', n, esc(t('count1' if n == 1 else 'count')), rel, ''.join(red + amber)) if n else ''
        act = '<section id="agera"><h2>%s</h2><p class="vsub">%s</p>%s%s<p class="vfoot">%s</p></section>' % (
            esc(T['act'][i]), intro.group(1) if intro else '', cards, cisa, partial.group(1) if partial else '')
    else:
        sec = re.search(r'<b>(?:Säkerhet|Security)</b>.*?<span class="small">(.*?)</span>', page, re.S).group(1)
        act = '<section id="agera"><h2>%s</h2><div class="vnone"><b>%s</b><p>%s</p></div></section>' % (esc(T['act'][i]), esc(t('noassess')), sec)

    fw = re.search(r'<section id="firmware">.*?</section>', page, re.S)
    old_fw = fw.group(0) if fw else ''
    fwsec = ''
    if old_fw:
        m = re.search(r'<h2>(.*?)</h2><div class="card"><ul class="plain fwl">(.*)</ul><p class="small">(.*?)</p>', old_fw, re.S)
        fwsec = '<section id="firmware"><h2>%s</h2><p class="vsub">%s</p><ul class="vfwc">%s</ul></section>' % m.group(1, 3, 2)

    if not found:  # samma besked står i rutan Ingen bedömning
        fwsec = re.sub(r' ?(?:Säkerhetsbesked är inte fullständigt inlästa\. Att ingen varning visas betyder inte att ingen finns\.|Security notices have not all been read\. No warning here does not mean that none exists\.)', '', fwsec)
    first = re.search(r'<section>.*?</section>', page, re.S).group(0)
    h1 = re.search(r'<h1>.*?</h1>', first, re.S).group(0)
    rest_first = re.sub(r'^<section>|</section>$|<h1>.*?</h1>|<p class="lead">.*?</p>', '', first, flags=re.S)
    crumbs = re.search(r'<p class="crumbs">.*?</p>', rest_first, re.S)
    crumbs = crumbs.group(0) if crumbs else ''
    lead = esc(t('lead')) if cisco else re.search(r'<p class="lead">(.*?)</p>', first, re.S).group(1)
    hero = '<section class="vhero">%s%s<p class="lead">%s</p><ul class="vmeta"><li>%s</li><li>%s</li></ul>%s</section>' % (
        crumbs, h1, lead, esc(T['updated'][i] % B.sd(B.UPD)), esc(t('indep' if cisco else 'indep_any')), rest_first.replace(crumbs, ''))
    page = re.sub(r'<nav class="jump">.*?</nav>', '', page, count=1, flags=re.S)
    if old_act:
        page = page.replace(old_act, '')
    if old_fw:
        page = page.replace(old_fw, '')
    page = page.replace(first, hero + act + fwsec, 1)
    return finish(B, page)


def finish(B, page):
    i = 1 if B.LANG == 'en' else 0
    # de hopfällda delarna samlas i ett lugnt block
    start = page.index('<details class="fold"')
    end = page.index('<script>(function(){function o()')
    page = page[:start] + '<div class="vfolds">' + page[start:end] + '</div>' + page[end:]
    label = ('Meny', 'Menu')[i]
    page, n1 = re.subn(r'(<header class="bar">.*?)(<nav )', lambda m: m.group(1) + '<button type="button" class="vburger" aria-expanded="false" aria-controls="vnav"><span aria-hidden="true">☰</span>%s</button><nav id="vnav" ' % label, page, count=1, flags=re.S)
    assert n1 == 1
    # utan JavaScript ligger menyn kvar som i dag
    page = page.replace('</header>', '</header><script>(function(){var h=document.querySelector("header.bar"),b=h.querySelector(".vburger"),n=h.querySelector("nav");h.classList.add("vmnav");function set(o){n.classList.toggle("open",o);b.setAttribute("aria-expanded",o)}b.addEventListener("click",function(){set(!n.classList.contains("open"))});n.addEventListener("click",function(e){if(e.target.closest("a"))set(false)});document.addEventListener("keydown",function(e){if(e.key==="Escape"&&n.classList.contains("open")){set(false);b.focus()}})})()</script>', 1)
    return page.replace('<section class="vhero">', CSS + '<section class="vhero">', 1)
