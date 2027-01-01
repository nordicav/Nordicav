"""Pilot: Yealinks leverantörssida i ordningen firmware, åtgärd, produkter, detaljer.

Ändrar bara presentation och ordning. Alla uppgifter kommer från samma data som förut.
"""
import re

T = {
    'lead': ('Senaste firmware för Yealinks videobars, rumssystem och rumsdatorer, med källa.',
             'Latest firmware for Yealink video bars, room systems and room computers, with sources.'),
    'fw': ('Senaste firmware', 'Latest firmware'),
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


def build(B, page, checks, rows, prods):
    i = 1 if B.LANG == 'en' else 0
    t = lambda k: T[k][i]
    esc, tr = B.esc, B.tr
    links = {p['name']: (s, r) for p, s, r in B.build_products.products(B)}

    def href(url):
        return '<a href="%s" rel="noopener">%s</a>' % (esc(url), esc(t('source')))

    def product_link(name):
        h = B.build_products.link(B, name)
        m = re.search(r'href="([^"]+)"', h)
        return '<a href="%s">%s →</a>' % (m.group(1), esc(t('about') % name.replace('MeetingBar ', ''))) if m else ''

    def line(name, ver, date, note, source, more):
        return '<li><b>%s</b><span class="pv">%s</span><span class="small">%s%s%s</span>%s</li>' % (
            esc(name), esc(ver), ' · '.join(x for x in (esc(date), source) if x),
            (' · ' + more) if more else '', '', ('<span class="small">%s</span>' % esc(note)) if note else '')

    # 1. senaste firmware
    fw, seen = [], []
    for r in sorted(rows, key=lambda r: -(B.pdate(r['date']).toordinal() if B.pdate(r['date']) else 0)):
        if r['ver'].startswith('Ingen version'):
            continue
        title, dsc = B.split_who(tr(r['who']))
        name = re.sub(r'<[^>]+>', '', dsc).replace(' (Android)', '') or title
        if r['id'] == 'yealink-windows':
            name = 'Windows: Teams Rooms / Zoom Rooms'
        m = re.search(r'href="([^"]+)"', r['src'])
        pname = next((n for n in links if n == name), None)
        if pname:
            seen.append(pname)
        fw.append(line(name, tr(r['ver']), tr(r['date']), tr(r.get('verNote', '')), href(m.group(1)) if m else '', product_link(pname) if pname else ''))
    for p in prods:
        if p['name'] in links and p['name'] not in seen and p.get('ver'):
            m = re.search(r'href="([^"]+)"', p.get('src', ''))
            fw.append(line(p['name'], tr(p['ver']), tr(p.get('date', '')), tr(p.get('note', '')), href(m.group(1)) if m else '', product_link(p['name'])))

    # 2. behöver du agera: en post per produkt, även med flera versionsserier
    alerts, by = [], {}
    for state, name, top, p, items in checks:
        by.setdefault(name, []).append((state, top, p, items))
    order = sorted(by, key=lambda n: (not any(s[0] == 'conflict' for s in by[n]), n))
    for name in order:
        parts = []
        red = any(s[0] == 'conflict' for s in by[name])
        for state, top, p, items in sorted(by[name], key=lambda s: s[1][0]):
            _v, f, x = top
            extra = ''
            if state == 'conflict':
                extra = B.affected_box(p['ver'], f['fixed'])
            elif state == 'unknown' and p.get('ver'):
                extra = '<span class="small">%s</span>' % esc(t('unknown') % tr(p['ver']))
            parts.append('<span>%s: %s. %s <b>%s</b>. <a href="%s" rel="noopener">Bulletin</a></span>%s' % (
                esc(t('affected')), esc(tr(f['affected'])), esc(t('fixed')), esc(f['fixed']), esc(x['sources'][0]['url']), extra))
        alerts.append('<li%s><b>%s</b>%s</li>' % (' class="hot"' if red else '', esc(name), ''.join(parts)))

    sections = re.findall(r'<section(?: [^>]*)?>.*?</section>', page, re.S)
    head_part = page[:page.index('<section')]
    tail = page[page.rindex('</section>') + len('</section>'):]
    first, rest = sections[0], sections[1:]
    first = re.sub(r'<p class="lead">.*?</p>', '<p class="lead">%s</p>' % esc(t('lead')), first, flags=re.S)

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
        return '<details class="fold"%s><summary>%s</summary>%s</details>' % (' id="%s"' % anchor if anchor else '', label, body)

    check = take('Går bulletiner', B.EN.get('Går bulletiner och firmware ihop?', '§'))
    ver = take('Senaste versioner', B.EN.get('Senaste versioner%s', '§').split('%')[0])
    prod = take('Produkter och', B.EN.get('Produkter och deras firmware', '§'))
    hist = take('Versionshistorik', B.EN.get('Versionshistorik', '§'))
    sec = take('Säkerhet', B.EN.get('Säkerhet', '§'))
    # samma säkerhetsord som i jämförelsen, utan interna formuleringar
    swap = [(B._('Registrerad i AVradar'), ('Senast hittade version', 'Latest version found')[i]),
            (B._('Registrerad version berörs enligt Yealinks säkerhetsbulletin.'), ('Den senast hittade versionen berörs enligt Yealinks säkerhetsbulletin.', 'The latest version found is affected according to Yealink’s security bulletin.')[i]),
            (B._('Registrerad firmware:'), ('Senast hittade firmware:', 'Latest firmware found:')[i])]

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
    nav = '<nav class="jump">%s</nav>' % ''.join('<a href="#%s">%s</a>' % (a, esc(t(k))) for a, k in (('firmware', 'fw'), ('agera', 'act'), ('produktsidor', 'prod'), ('mer', 'more')))
    o = [head_part, css, first, nav,
         '<section id="firmware"><h2>%s</h2><div class="card"><ul class="plain fwl">%s</ul><p class="small">%s</p></div></section>' % (esc(t('fw')), ''.join(fw), esc(t('fwnote'))),
         '<section id="agera"><h2>%s</h2><div class="card"><p>%s</p><ul class="plain act">%s</ul><p class="small">%s <a href="#sakerhet">%s →</a></p></div></section>' % (
             esc(t('act')), esc(t('actlead')), plain(''.join(alerts)), esc(t('only')), esc(t('allsec'))),
         '<section id="produktsidor"><h2>%s</h2><div class="plinks">%s</div></section>' % (esc(t('prod')), ''.join(
             '<a href="%s">%s</a>' % (re.search(r'href="([^"]+)"', B.build_products.link(B, n)).group(1), esc(n)) for n in links)),
         '<section id="mer"><h2>%s</h2></section>' % esc(t('more')),
         fold(sec, esc(t('d_sec')), 'sakerhet'), fold(prod, esc(t('d_prod')), 'produkter'), fold(ver, esc(t('d_ver')), 'versioner'),
         plain(fold(check, esc(t('d_check')), 'jamforelse')), fold(hist, esc(t('d_hist')), 'historik')]
    o += [fold(s) for s in rest]
    # länkar till något i en hopfälld del öppnar den
    o.append('<script>(function(){function o(){var e=location.hash&&document.getElementById(location.hash.slice(1));if(!e)return;for(var p=e;p;p=p.parentElement)if(p.tagName==="DETAILS")p.open=true;e.scrollIntoView()}addEventListener("hashchange",o);o()})()</script>')
    o.append(tail)
    return ''.join(o)
