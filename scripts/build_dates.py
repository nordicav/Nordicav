"""Sidan Support End Dates (svenska och engelska), byggd ur lifecycle.json.

Varje datum visas med sin egen typ: ett certifieringsslut är inte ett supportslut.
Poster utan https-källa eller känd typ utelämnas.
"""
import calendar
import datetime
import json
import os

MONTHS = (['januari', 'februari', 'mars', 'april', 'maj', 'juni', 'juli', 'augusti', 'september', 'oktober', 'november', 'december'],
          ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'])

TYPES = {  # typ: (svenska, engelska, färg)
    'support-end': ('End of Support', 'End of Support', 'crit'),
    'security-end': ('Säkerhetsrättningar upphör', 'Security fixes end', 'crit'),
    'full-sw-end': ('Full programvarusupport upphör', 'Full software support ends', 'warn'),
    'cert-end': ('Certifiering upphör (inte support)', 'Certification ends (not support)', 'warn'),
    'cert-expiry': ('Rotcertifikat går ut', 'Root certificates expire', 'warn'),
    'feature-end': ('Funktion upphör', 'Feature ends', 'warn'),
    'service-end': ('Tjänst avvecklas', 'Service discontinued', 'warn'),
}

T = {
    'title': ('Support End Dates för professionell AV | AVradar', 'Support End Dates for professional AV | AVradar'),
    'desc': ('Datum när support, säkerhetsrättningar, certifiering eller funktioner upphör för AV- och mötesrumsutrustning, med källa hos tillverkaren.',
             'Dates when support, security fixes, certification or features end for AV and meeting room equipment, each with the manufacturer’s source.'),
    'lead': ('Viktiga datum för support, certifiering och produktlivscykel inom professionell AV.', 'Key dates for support, certification and product lifecycle in professional AV.'),
    'note': ('Listan är inte komplett. Den visar de datum AVradar har läst hos tillverkaren. Ett certifieringsslut betyder inte att supporten upphör, så läs vilken typ av datum det är.',
             'The list is not complete. It shows the dates AVradar has read at the manufacturer. The end of a certification does not mean that support ends, so check what kind of date it is.'),
    'passed': ('Passerade datum', 'Dates that have passed'),
    'means': ('Vad det betyder', 'What it means'),
    'source': ('Källa', 'Source'),
    'read': ('Källan läst %s', 'Source read %s'),
    'prev': ('Enligt källan var datumet tidigare %s.', 'According to the source, the date was previously %s.'),
    'link': ('Alla Support End Dates', 'All Support End Dates'),
}


def t(B, key):
    return T[key][1 if B.LANG == 'en' else 0]


def items(B):
    try:
        data = json.load(open(os.path.join(B.root, 'lifecycle.json'), encoding='utf-8'))['items']
    except (OSError, ValueError, KeyError):
        return []
    ok = [x for x in data if x.get('type') in TYPES and x.get('date') and x.get('product') and x.get('what')
          and str(x.get('source', {}).get('url', '')).startswith('https://')]
    return sorted(ok, key=lambda x: (last_day(x['date']), x['m'], x['product']))


def last_day(s):
    p = [int(v) for v in s.split('-')]
    return datetime.date(p[0], p[1], p[2] if len(p) > 2 else calendar.monthrange(p[0], p[1])[1])


def nice(B, s):
    """Anger källan bara månaden visas bara månaden."""
    p = s.split('-')
    m = MONTHS[1 if B.LANG == 'en' else 0][int(p[1]) - 1]
    return '%d %s %s' % (int(p[2]), m, p[0]) if len(p) > 2 else '%s %s' % (m if B.LANG == 'en' else m.capitalize(), p[0])


def entry(B, x):
    esc, tr = B.esc, B.tr
    kind = TYPES[x['type']]
    product = tr(x['product'])
    name = product if product.startswith(x['m']) else '%s %s' % (x['m'], product)
    o = ['<li><span class="small">%s</span><b>%s</b><span><span class="chip vq %s">%s</span></span><span>%s</span>' % (
        esc(nice(B, x['date'])), esc(name), kind[2], esc(kind[1 if B.LANG == 'en' else 0]), esc(tr(x['what'])))]
    if x.get('meaning'):
        o.append('<span class="small"><b>%s:</b> %s</span>' % (esc(t(B, 'means')), esc(tr(x['meaning']))))
    if x.get('previous_per_source'):
        o.append('<span class="small">%s</span>' % esc(t(B, 'prev') % nice(B, x['previous_per_source'])))
    read = (' · ' + t(B, 'read') % B.sd(x['read'])) if x.get('read') else ''
    o.append('<span class="small">%s: <a href="%s" rel="noopener">%s</a>%s</span></li>' % (
        esc(t(B, 'source')), esc(x['source']['url']), esc(tr(x['source']['label'])), esc(read)))
    return ''.join(o)


def vendor_section(B, k):
    mine = [x for x in items(B) if x['m'] == k]
    if not mine:
        return ''
    href = '../../../support-end-dates/en/' if B.LANG == 'en' else '../../support-end-dates/'
    return '<section id="slutdatum"><h2>Support End Dates</h2><div class="card"><ul class="plain">%s</ul><p class="small"><a href="%s">%s</a></p></div></section>' % (
        ''.join(entry(B, x) for x in mine), href, B.esc(t(B, 'link')))


def build(B):
    rows = items(B)
    if not rows:
        return []
    en = B.LANG == 'en'
    path = 'support-end-dates/en/' if en else 'support-end-dates/'
    depth = 2 if en else 1
    rel = '../' * depth
    today = datetime.date.fromisoformat(B.UPD)
    ld = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': 'Support End Dates', 'url': B.BASE + path}
    o = [B.head(t(B, 'title'), t(B, 'desc'), path, None, ld, depth=depth, up=rel + ('leverantor/en/' if en else 'leverantor/'),
                alt=('support-end-dates/', 'support-end-dates/en/'), css=rel + 'leverantor/sida.css')]
    o.append('<p class="crumbs"><a href="%s">AVradar</a> / Support End Dates</p><section><h1>Support End Dates</h1><p class="lead">%s</p><p class="small">%s</p></section>' % (
        rel, B.esc(t(B, 'lead')), B.esc(t(B, 'note'))))
    ahead = [x for x in rows if last_day(x['date']) >= today]
    for year in sorted({x['date'][:4] for x in ahead}):
        o.append('<section><h2>%s</h2><div class="card"><ul class="plain">%s</ul></div></section>' % (year, ''.join(entry(B, x) for x in ahead if x['date'][:4] == year)))
    past = [x for x in rows if last_day(x['date']) < today]
    if past:
        o.append('<section><h2>%s</h2><div class="card"><ul class="plain">%s</ul></div></section>' % (B.esc(t(B, 'passed')), ''.join(entry(B, x) for x in reversed(past))))
    o.append(B.foot())
    d = os.path.join(B.root, *path.strip('/').split('/'))
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(''.join(o))
    return [path]
