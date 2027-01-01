"""Leverantörssidorna i ordningen firmware, åtgärd, produkter, detaljer.

Ändrar bara presentation och ordning. Alla uppgifter kommer från samma data som förut.
"""
import re

T = {
    'lead': ('Senaste firmware för Yealinks videobars, rumssystem och rumsdatorer, med källa.',
             'Latest firmware for Yealink video bars, room systems and room computers, with sources.'),
    'leadfw': ('Senaste firmware för %s, med källa.', 'Latest firmware for %s, with sources.'),
    'leadsw': ('Senaste versioner för %s, med källa.', 'Latest versions for %s, with sources.'),
    'fw': ('Senaste firmware', 'Latest firmware'),
    'sw': ('Senaste versioner', 'Latest versions'),
    'fwfirst': ('Senaste firmware', 'Latest firmware'),
    'count': ('AVradar har läst %d av %d versionsspår.', 'AVradar has read %d of %d release tracks.'),
    'moreprod': ('Fler versioner finns under Alla produkter.', 'More versions are listed under All products.'),
    'found': ('Det är de senast hittade versionerna, inte bekräftat de senaste.', 'These are the latest versions found, not confirmed to be the latest.'),
    'nosec': ('Säkerhetsbesked är inte fullständigt inlästa. Att ingen varning visas betyder inte att ingen finns.', 'Security notices have not all been read. No warning here does not mean that none exists.'),
    'actlead2': ('Varningar som AVradar har läst för %s. Kontrollera om din enhet och version berörs.', 'Warnings AVradar has read for %s. Check whether your device and version are affected.'),
    'partial': ('Listan är inte komplett.', 'The list is not complete.'),
    'affects': ('Berör', 'Affects'),
    'action': ('Åtgärd enligt källan', 'Action according to the source'),
    'propose': ('AVradars förslag', 'AVradar’s suggestion'),
    'noaction': ('Ingen verifierad åtgärd', 'No verified action'),
    'kev': ('CISA:s lista över utnyttjade sårbarheter har %d poster för %s.', 'CISA’s list of exploited vulnerabilities has %d entries for %s.'),
    'details': ('Detaljer', 'Details'),
    'secnav': ('Säkerhet', 'Security'),
    'watch': ('Att se upp med', 'Watch out for'),
    'fwnote': ('Den senaste versionen AVradar har hittat. Kontrollera alltid källan före uppdatering.',
               'The latest version AVradar has found. Always check the source before updating.'),
    'act': ('Behöver du agera?', 'Do you need to act?'),
    'actlead': ('Jämför din version med Yealinks säkerhetsbulletiner. Är din enhet berörd bör den uppdateras.',
                'Compare your version with Yealink’s security bulletins. If your device is affected, update it.'),
    'affected': ('Berörd version', 'Affected version'),
    'fixed': ('Rättad i', 'Fixed in'),
    'unknown': ('Okänt om %s är rättad (annan versionsserie).', 'Unknown whether %s is fixed (different version series).'),
    'only': ('Listan tar upp bulletiner som anger en rättad version.', 'The list covers bulletins that state a fixed version.'),
    'allsec': ('Alla säkerhetsuppgifter', 'All security information'),
    'prod': ('Produktsidor', 'Product pages'),
    'more': ('Mer information', 'More information'),
    'source': ('Källa', 'Source'),
    'about': ('Mer om %s', 'More about %s'),
    'd_check': ('Källjämförelse: bulletiner och firmware', 'Source comparison: bulletins and firmware'),
    'd_ver': ('Versioner med sammanfattningar', 'Versions with summaries'),
    'd_prod': ('Alla produkter', 'All products'),
    'd_hist': ('Versionshistorik', 'Version history'),
    'd_sec': ('Säkerhetsdetaljer', 'Security details'),
}


NOT_AFFECTED = re.compile(r'påverkar inte|berör inte|berör inga|inte utnyttjbara')
MAXOWN = 10


def build(B, page, k, checks, rows, prods, latest_unverified=False):
    i = 1 if B.LANG == 'en' else 0
    t = lambda key: T[key][i]
    esc, tr, D = B.esc, B.tr, B.D
    yealink = k == 'Yealink'
    name_k = tr(B.N[k])
    soft = B.software(k, rows)
    links = {p['name']: (s, r) for p, s, r in B.build_products.products(B)} if yealink else {}

    def anchors(html):
        """Källänkarna ur ett källfält. En länk heter Källa, flera behåller sina namn."""
        found = re.findall(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', html or '', re.S)
        if not found:
            return esc(re.sub(r'<[^>]+>', '', html or '').strip())
        if len(found) == 1 or yealink:
            return '<a href="%s" rel="noopener">%s</a>' % (esc(found[0][0].replace('&amp;', '&')), esc(t('source')))
        return ', '.join('<a href="%s" rel="noopener">%s</a>' % (esc(u.replace('&amp;', '&')), re.sub(r'<[^>]+>', '', x)) for u, x in found)

    def product_link(name):
        m = re.search(r'href="([^"]+)"', B.build_products.link(B, name))
        return '<a href="%s">%s →</a>' % (m.group(1), esc(t('about') % name.replace('MeetingBar ', ''))) if m else ''

    def line(name, ver, date, note, source, more='', chip=''):
        return '<li><b>%s</b><span class="pv">%s</span><span class="small">%s%s</span>%s%s</li>' % (
            esc(name), esc(ver), ' · '.join(x for x in (esc(date), source) if x), (' · ' + more) if more else '',
            ('<span class="small">%s</span>' % esc(note)) if note else '', chip)

    # 1. senaste firmware
    order = lambda d: -(B.pdate(d).toordinal() if B.pdate(d) else 0)
    fw, seen, tracks = [], [], [r for r in rows if not r.get('cloud')]
    for r in sorted(tracks, key=lambda r: order(r['date'])):
        if r['ver'].startswith('Ingen version'):
            continue
        title, dsc = B.split_who(tr(r['who']))
        name = re.sub(r'<[^>]+>', '', dsc).replace(' (Android)', '') or title
        if r['id'] == 'yealink-windows':
            name = 'Windows: Teams Rooms / Zoom Rooms'
        pname = next((n for n in links if n == name), None)
        if pname:
            seen.append(pname)
        third = re.search(r'action1\.com|h30434\.www3\.hp\.com', r['src'])
        chip = '' if r['st'] == 'auto' and not third else '<span class="small"><span class="chip warn">%s</span></span>' % esc(
            B._('Ej verifierad av tillverkaren') if r['st'] == 'auto' else B._('Behöver kontrolleras'))
        fw.append(line(name, tr(r['ver']), tr(r['date']), tr(r.get('verNote', '')), anchors(tr(r['src'])), product_link(pname) if pname else '', chip))
    ntracks = len(fw)
    if yealink:
        own = [p for p in prods if p['name'] in links and p['name'] not in seen and p.get('ver')]
        extra = 0
    else:
        own = sorted([p for p in prods if p.get('ver') and not p.get('stream')], key=lambda p: (order(p.get('date')), p['name']))
        extra = max(0, len(own) - MAXOWN)
        own = own[:MAXOWN]
    for p in own:
        fw.append(line(p['name'], tr(p['ver']), tr(p.get('date', '')), tr(p.get('note', '')), anchors(tr(p.get('src', ''))),
                       product_link(p['name']) if p['name'] in links else ''))

    # 2. behöver du agera
    alerts = []
    sec_all = [x for x in D.get('security', []) if x.get('m') == k]
    bulletins = [x for x in D.get('bulletins', []) if x['m'] == k]
    kev = [x for x in (B.KV['items'] if B.KV else []) if x.get('m') == k]
    if checks:  # versionsjämförelsen mot bulletiner: en post per produkt, även med flera versionsserier
        by = {}
        for state, name, top, p, items in checks:
            by.setdefault(name, []).append((state, top, p, items))
        for name in sorted(by, key=lambda n: (not any(x[0] == 'conflict' for x in by[n]), n)):
            parts = []
            red = any(x[0] == 'conflict' for x in by[name])
            for state, top, p, items in sorted(by[name], key=lambda x: x[1][0]):
                _v, f, x = top
                add = ''
                if state == 'conflict':
                    add = B.affected_box(p['ver'], f['fixed'])
                elif state == 'unknown' and p.get('ver'):
                    add = '<span class="small">%s</span>' % esc(t('unknown') % tr(p['ver']))
                parts.append('<span>%s: %s. %s <b>%s</b>. <a href="%s" rel="noopener">Bulletin</a></span>%s' % (
                    esc(t('affected')), esc(tr(f['affected'])), esc(t('fixed')), esc(f['fixed']), esc(x['sources'][0]['url']), add))
            alerts.append('<li%s><b>%s</b>%s</li>' % (' class="hot"' if red else '', esc(name), ''.join(parts)))
    else:
        def entry(title, affects, action, judged, sources, add='', chip=''):
            out = '<li><b>%s</b>' % esc(tr(title))
            if chip:
                out += '<span><span class="chip warn">%s</span></span>' % esc(tr(chip))
            if affects:
                out += '<span><i>%s:</i> %s</span>' % (esc(t('affects')), esc(tr(affects)))
            out += '<span><i>%s:</i> %s</span>' % (esc(t('propose' if judged and action else 'action')), esc(tr(action))) if action else '<span class="empty">%s</span>' % esc(t('noaction'))
            return out + '<span class="small">%s</span>%s</li>' % (sources, add)

        covered = set()
        for x in bulletins:
            covered.update(re.findall(r'CVE-\d{4}-\d+', x['title'] + ' ' + x.get('happened', '')))
            alerts.append(entry(x['title'], x.get('affects'), x.get('action'), bool(x.get('meaning')) and x.get('actionBy') != 'källa',
                                ', '.join(B.source_link(y) for y in x['sources']), B.warned(x['warn']) if x.get('warn') else ''))
        for x in sec_all:
            d = x.get('detail') or {}
            action = d.get('action') or x.get('action')
            if action and action.startswith('Ingen verifierad'):
                action = None
            if NOT_AFFECTED.search(x['title']) or (action or '').startswith('Ingen åtgärd'):
                continue
            cves = set(x.get('cves') or []) | set(re.findall(r'CVE-\d{4}-\d+', x['title']))
            if cves & covered or ('PHP2Shell' in x['title'] and any('PHP2Shell' in b['title'] for b in bulletins)):
                continue
            if d.get('sources'):
                src = ', '.join(B.source_link(y) for y in d['sources'])
            else:
                src = anchors(tr(x.get('html', '')))
            judged = bool(d.get('meaning') or x.get('meaning')) and d.get('actionBy') != 'källa'
            chip = x.get('chip') if x.get('chip') != 'Hämtad från källan' or x.get('st') != 'auto' else ''
            alerts.append(entry(x['title'], d.get('affects'), action, judged, src, '', chip))
    for r in rows:
        if r.get('conflict') and not any(c[0] == 'conflict' and c[3].get('ver') == r['ver'] for c in checks):
            alerts.append('<li><b>%s</b>%s</li>' % (esc(re.sub(r'<[^>]+>', '', B.split_who(tr(r['who']))[1]) or name_k), B.conflict_box(r['conflict'])))
    if kev:
        alerts.append('<li><span>%s <a href="#sakerhet">%s →</a></span></li>' % (esc(t('kev') % (len(kev), name_k)), esc(t('details'))))

    sections = re.findall(r'<section(?: [^>]*)?>.*?</section>', page, re.S)
    head_part = page[:page.index('<section')]
    tail = page[page.rindex('</section>') + len('</section>'):]
    first, rest = sections[0], sections[1:]
    if fw:
        lead = t('lead') if yealink else t('leadsw' if soft else 'leadfw') % name_k
        first = re.sub(r'<p class="lead">.*?</p>', lambda m: '<p class="lead">%s</p>' % esc(lead), first, flags=re.S)

    def take(*words):
        for s in rest:
            h = re.search(r'<h2>(.*?)</h2>', s)
            if h and any(h.group(1).startswith(w) for w in words):
                rest.remove(s)
                return s

    def fold(s, label=None, anchor=None):
        if not s:
            return ''
        h = re.search(r'<h2>(.*?)</h2>', s)
        label = label or (h.group(1) if h else t('more'))
        body = re.sub(r'^<section[^>]*>|</section>$', '', s)
        body = re.sub(r'<h2>.*?</h2>', '', body, count=1)
        if not re.search(r'<(li|article|p)\b', body):  # ingen tom ruta
            return ''
        return '<details class="fold"%s><summary>%s</summary>%s</details>' % (' id="%s"' % anchor if anchor else '', label, body)

    check = take('Går bulletiner', B.EN.get('Går bulletiner och firmware ihop?', '§'))
    ver = take('Senaste versioner', B.EN.get('Senaste versioner%s', '§').split('%')[0])
    prod = take('Produkter och', B.EN.get('Produkter och deras firmware', '§'))
    hist = take('Versionshistorik', B.EN.get('Versionshistorik', '§'))
    sec = take('Säkerhet', B.EN.get('Säkerhet', '§'))
    notes = take('Viktiga händelser', B.EN.get('Viktiga händelser i korthet', '§'))
    dates = next((x for x in rest if x.startswith('<section id="slutdatum">')), '')
    if dates:
        rest.remove(dates)
    # samma säkerhetsord som i jämförelsen, utan interna formuleringar
    swap = [(B._('Registrerad i AVradar'), ('Senast hittade version', 'Latest version found')[i]),
            (B._('Registrerad version berörs enligt Yealinks säkerhetsbulletin.'), ('Den senast hittade versionen berörs enligt Yealinks säkerhetsbulletin.', 'The latest version found is affected according to Yealink’s security bulletin.')[i]),
            (B._('Registrerad firmware:'), ('Senast hittade firmware:', 'Latest firmware found:')[i]),
            (B._('Registrerad version ligger under versionsgränsen i CVE-informationen.'), ('Den senast hittade versionen ligger under versionsgränsen i CVE-informationen.', 'The latest version found is below the version limit in the CVE information.')[i])]

    def plain(s):
        for a, b in swap:
            s = (s or '').replace(B.esc(a), B.esc(b))
        return s

    # versionskorten heter produkten, inte bara Yealink
    ver = re.sub(r'<h3>Yealink</h3><p class="small">(.*?)</p>', r'<h3>\1</h3>', ver or '', flags=re.S)
    css = ('<style>ul.plain.fwl li{display:grid;grid-template-columns:1fr auto;gap:2px 12px}ul.plain.fwl li>b{min-width:0;grid-column:1}ul.plain.fwl .pv{grid-column:2;font-weight:700;text-align:right;overflow-wrap:anywhere}'
           'ul.plain.fwl li>.small{grid-column:1/-1}.act li{display:flex;flex-direction:column;gap:4px}.act li.hot>b{color:var(--crit)}'
           'details.fold{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:0 16px;margin:0}'
           'details.fold>summary{padding:14px 0;font-family:var(--font-display);font-size:19px;color:var(--ink)}details.fold>.card{border:0;padding:0 0 14px;background:none}'
           'details.fold>.grid,details.fold>.card+*{padding-bottom:14px}details.fold[open]{padding-bottom:6px}.plinks{display:flex;flex-wrap:wrap;gap:8px}'
           '.plinks a{border:1px solid var(--line);background:var(--surface);border-radius:999px;padding:8px 14px;text-decoration:none;font-weight:600}</style>')
    nav, body = [], []
    if fw:
        note = [t('fwnote')]
        if yealink is False and ntracks:
            note.append(t('count') % (ntracks, len(tracks)))
        if own and not yealink:
            note.append(t('found'))
        if extra:
            note.append(t('moreprod'))
        if not alerts:
            note.append(t('nosec'))
        label = t('sw' if soft else 'fw')
        nav.append(('firmware', label))
        body.append('<section id="firmware"><h2>%s</h2><div class="card"><ul class="plain fwl">%s</ul><p class="small">%s</p></div></section>' % (
            esc(label), ''.join(fw), esc(' '.join(note))))
    if alerts:
        nav.append(('agera', t('act')))
        lead = t('actlead') if checks else t('actlead2') % name_k
        more = ' <a href="#sakerhet">%s →</a>' % esc(t('allsec')) if sec else ''
        body.append('<section id="agera"><h2>%s</h2><div class="card"><p>%s</p><ul class="plain act">%s</ul><p class="small">%s%s</p></div></section>' % (
            esc(t('act')), esc(lead), plain(''.join(alerts)), esc(t('only') if checks else t('partial')), more))
    body.append(notes or '')
    if links:
        nav.append(('produktsidor', t('prod')))
        body.append('<section id="produktsidor"><h2>%s</h2><div class="plinks">%s</div></section>' % (esc(t('prod')), ''.join(
            '<a href="%s">%s</a>' % (re.search(r'href="([^"]+)"', B.build_products.link(B, n)).group(1), esc(n)) for n in links)))
    body.append(dates)
    if not fw and prod:  # utan versionslista är produkterna sidans huvudinnehåll
        body.append(prod.replace('<section>', '<section id="produkter">', 1))
        prod = None
    folds = [fold(sec, esc(t('d_sec')), 'sakerhet'), fold(prod, esc(t('d_prod')), 'produkter'), fold(ver, esc(t('d_ver')), 'versioner'),
             plain(fold(check, esc(t('d_check')), 'jamforelse')), fold(hist, esc(t('d_hist')), 'historik')] + [fold(x) for x in rest]
    folds = [x for x in folds if x]
    if folds:
        nav.append(('mer', t('more')))
        body.append('<section id="mer"><h2>%s</h2></section>' % esc(t('more')))
    navh = '<nav class="jump">%s</nav>' % ''.join('<a href="#%s">%s</a>' % (a, esc(x)) for a, x in nav) if len(nav) > 1 else ''
    o = [head_part, css, first, navh] + body + folds
    # länkar till något i en hopfälld del öppnar den
    o.append('<script>(function(){function o(){var e=location.hash&&document.getElementById(location.hash.slice(1));if(!e)return;for(var p=e;p;p=p.parentElement)if(p.tagName==="DETAILS")p.open=true;e.scrollIntoView()}addEventListener("hashchange",o);o()})()</script>')
    o.append(tail)
    return ''.join(o)
