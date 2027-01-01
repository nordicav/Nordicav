"""Egna sidor för enskilda produkter (bara Yealink än så länge, valda efter sökningarna i Google).

Allt kommer ur data.json och provenance.json. Saknas en uppgift står det, den fylls aldrig i.
"""
import json
import os
import re

MAKER = 'Yealink'
# produktnamn i data.json, adress, ev. rad i startsidans tabell
PRODUCTS = [('MeetingBar A40', 'meetingbar-a40', 'yealink-a40'),
            ('MeetingBar A30', 'meetingbar-a30', 'yealink-a30'),
            ('AVHub', 'avhub', None),
            ('MeetingBar A50', 'meetingbar-a50', 'yealink-a50'),
            ('CTP25', 'ctp25', None)]

# Sidans datum och release notens eget "Release Date" skiljer sig. Båda visas. Gäller bara just den versionen.
# (läst på Yealinks sidor 1 jan 2027)
NOTEDATE = {('MeetingBar A50', '323.320.0.71'): ('2026-09-14', '2026-09-11'),
            ('MeetingBar A30', '133.320.0.140'): ('2026-02-09', '2026-02-10'),
            ('AVHub', '153.440.0.60'): ('2026-10-30', '2026-11-13')}

T = {  # svenska, engelska
    'title': ('Yealink %s firmware: senaste version | AVradar', 'Yealink %s firmware: latest version | AVradar'),
    'desc': ('Yealink %s firmware: version %s%s. Länk till källan, säkerhetsbulletiner från Yealink och vad som inte är känt.',
             'Yealink %s firmware: version %s%s. Source link, Yealink security bulletins and what is not known.'),
    'h1': ('Yealink %s firmware', 'Yealink %s firmware'),
    'lead_rn': ('Senaste version AVradar har registrerat för %s: <b>%s</b>, %s.', 'Latest version AVradar has recorded for %s: <b>%s</b>, %s.'),
    'lead_bul': ('Senaste version AVradar har registrerat för %s: <b>%s</b>, enligt Yealinks säkerhetsbulletin. AVradar har inget releasedatum registrerat.',
                 'Latest version AVradar has recorded for %s: <b>%s</b>, according to Yealink’s security bulletin. AVradar has no release date recorded.'),
    'latest': ('Senaste version', 'Latest version'),
    'two': ('Yealinks sida är daterad %s. Själva release noten anger releasedatum %s.', 'Yealink’s page is dated %s. The release note itself gives %s as the release date.'),
    'lead_two': ('Senaste version AVradar har registrerat för %s: <b>%s</b>. Yealinks sida är daterad %s.', 'Latest version AVradar has recorded for %s: <b>%s</b>. Yealink’s page is dated %s.'), 'ver': ('Version', 'Version'), 'date': ('Datum', 'Date'),
    'nodate': ('Inget datum registrerat', 'No date recorded'), 'src': ('Källa', 'Source'), 'kind': ('Produkttyp', 'Product type'),
    'note': ('Att veta', 'Note'), 'read': ('Yealinks firmwarelista', 'Yealink’s firmware list'),
    'read_ok': ('Lästes %s och visade %s.', 'Read on %s, showing %s.'),
    'read_fail': ('Gick inte att läsa vid det senaste försöket. Senast lästa värde: %s (%s).', 'Could not be read at the last attempt. Last value read: %s (%s).'),
    'read_none': ('Inget läsdatum registrerat för den här produkten.', 'No read date recorded for this product.'),
    'list': ('Öppna firmwarelistan', 'Open the firmware list'),
    'match': ('Versionen står också i Yealinks matchningslista %s för Windows-lösningen (%s).', 'The version is also in Yealink’s %s version matching list for the Windows solution (%s).'),
    'matchlink': ('Yealinks matchningslista', 'Yealink matching list'),
    'sum': ('Ur release noten', 'From the release note'), 'ai': ('AI-skriven sammanfattning, inte granskad.', 'AI-written summary, not reviewed.'),
    'notices': ('Aviseringar från Yealink', 'Notices from Yealink'),
    'sec': ('Säkerhetsbulletiner som nämner %s', 'Security bulletins that mention %s'),
    'secnote': ('Bulletiner AVradar har läst. Listan är inte komplett. Jämförelsen gäller versionen ovan och säger inget om vilken version era enheter kör.',
                'Bulletins AVradar has read. The list is not complete. The comparison concerns the version above and says nothing about the version your devices run.'),
    'nosec': ('AVradar har inte läst någon bulletin som nämner produkten. Det betyder inte att den saknar sårbarheter.',
              'AVradar has not read any bulletin that mentions the product. This does not mean it has no vulnerabilities.'),
    'affected': ('Berört enligt bulletin', 'Affected per bulletin'), 'fixed': ('Rättat enligt bulletin', 'Fixed per bulletin'), 'cmp': ('Versionen ovan', 'The version above'),
    'has': ('%s ligger på eller över den rättade versionen.', '%s is at or above the fixed version.'),
    'lacks': ('%s ligger under den rättade versionen.', '%s is below the fixed version.'),
    'unknown': ('Kan inte avgöras: %s tillhör en annan versionsserie än %s.', 'Cannot be determined: %s belongs to a different version series than %s.'),
    'more': ('Mer på AVradar', 'More on AVradar'), 'all': ('Alla Yealink-produkter och deras firmware', 'All Yealink products and their firmware'),
    'vsec': ('Säkerhet för Yealink', 'Yealink security'), 'start': ('Senaste firmware för alla leverantörer', 'Latest firmware for all vendors'),
    'indep': ('AVradar är en oberoende sida och inte en del av Yealink. Kontrollera alltid Yealinks egen sida innan du uppdaterar.',
              'AVradar is an independent site and not part of Yealink. Always check Yealink’s own page before you update.'),
    'plink': ('Firmware och säkerhet för %s', 'Firmware and security for %s'),
}


def t(B, key):
    return T[key][1 if B.LANG == 'en' else 0]


def products(B):
    """Bara produkter som har en version och en https-källa."""
    have = {p['name']: p for p in B.D.get('products', []) if p['m'] == MAKER}
    return [(have[n], s, row) for n, s, row in PRODUCTS if n in have and have[n].get('ver') and 'href="https://' in have[n].get('src', '')]


def link(B, name):
    """Länk från leverantörssidan till produktsidan."""
    for p, s, _row in products(B):
        if p['name'] == name:
            return '<a class="ln" href="%s/">%s</a>' % (s, B.esc(t(B, 'plink') % name))
    return ''


def a(B, url, label):
    return '<a href="%s" rel="noopener">%s</a>' % (B.esc(url), B.esc(label))


def page(B, p, sl, rowid, prov):
    esc, tr, name = B.esc, B.tr, p['name']
    row = next((r for r in B.D['rows'] if r['id'] == rowid), None)
    from_bulletin = 'säkerhetsbulletin' in p.get('note', '')
    date = B.pdate(p.get('date'))
    base = 'leverantor/en/' if B.LANG == 'en' else 'leverantor/'
    path = '%syealink/%s/' % (base, sl)
    up = '../' * (4 if B.LANG == 'en' else 3)
    desc = t(B, 'desc') % (name, p['ver'], ' (%s)' % tr(p['date']) if date and (name, p['ver']) not in NOTEDATE else '')
    ld = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': B.BASE + u} for i, (n, u) in enumerate(
            [('AVradar', ''), (B._('Leverantörer'), base), (MAKER, base + 'yealink/'), (name, path)])]}
    o = [B.head(t(B, 'title') % name, desc, path, None, ld, depth=4 if B.LANG == 'en' else 3, up='../../')]
    o.append('<p class="crumbs"><a href="%s">AVradar</a> / <a href="../../">%s</a> / <a href="../">Yealink</a> / %s</p>' % (up, B._('Leverantörer'), esc(name)))
    lead = t(B, 'lead_rn') % (esc(name), esc(p['ver']), esc(tr(p['date']))) if date else t(B, 'lead_bul' if from_bulletin else 'lead_rn') % (
        (esc(name), esc(p['ver'])) if from_bulletin else (esc(name), esc(p['ver']), esc(t(B, 'nodate'))))
    two = NOTEDATE.get((name, p['ver']))
    if two and date and date.isoformat() == two[0]:
        lead = t(B, 'lead_two') % (esc(name), esc(p['ver']), esc(B.sd(two[0])))
    else:
        two = None
    o.append('<section><h1>%s</h1><p class="lead">%s</p></section>' % (esc(t(B, 'h1') % name), lead))

    # senaste version
    kv = [(t(B, 'ver'), '<b>%s</b>' % esc(p['ver'])), (t(B, 'date'), esc(t(B, 'two') % (B.sd(two[0]), B.sd(two[1]))) if two else (esc(tr(p['date'])) if date else esc(t(B, 'nodate')))),
          (t(B, 'src'), tr(p['src']))]
    if p.get('note'):
        kv.append((t(B, 'note'), esc(tr(p['note']))))
    pv = prov.get('%s|%s|firmware_list' % (MAKER, name))
    if pv and pv.get('fetched_date') and pv.get('version'):
        ok = pv.get('verification_status') == 'verified'
        txt = t(B, 'read_ok') % (B.sd(pv['fetched_date']), pv['version']) if ok else t(B, 'read_fail') % (pv['version'], B.sd(pv['fetched_date']))
        kv.append((t(B, 'read'), '%s %s' % (esc(txt), a(B, pv['source_url'], t(B, 'list')))))
    else:
        kv.append((t(B, 'read'), esc(t(B, 'read_none'))))
    kv.append((t(B, 'kind'), esc(tr(p['kind']))))
    o.append('<section><h2>%s</h2><div class="card"><dl class="ev">%s</dl>' % (esc(t(B, 'latest')), ''.join('<dt>%s</dt><dd>%s</dd>' % (esc(k), v) for k, v in kv)))
    win = next((r for r in B.D['rows'] if r['id'] == 'yealink-windows'), None)
    if win and '%s %s' % (name, p['ver']) in win.get('verNote', ''):
        url = re.search(r'href="(https://[^"]+)"', win['src'])
        if url:
            o.append('<p class="small">%s %s</p>' % (esc(t(B, 'match') % (win['ver'], tr(win['date']))), a(B, url.group(1), t(B, 'matchlink'))))
    o.append('</div></section>')

    # release noten (bara där sammanfattningen gäller just release noten)
    if name == 'MeetingBar A30' and row and row.get('sum') and 'release note' in p.get('src', '').lower() and row['ver'] == p['ver']:
        o.append('<section><h2>%s</h2><div class="card"><ul class="plain">%s</ul><p class="small">%s %s</p></div></section>' % (
            esc(t(B, 'sum')), ''.join('<li>%s</li>' % esc(tr(x[1])) for x in row['sum']), esc(t(B, 'ai')), tr(p['src'])))

    short = name.replace('MeetingBar ', '')
    warn = [x for x in B.D['releases'] if x['m'] == MAKER and x['text'].startswith('Avisering:') and re.search(r'\b%s\b' % re.escape(short), x['text'])]
    if warn:
        o.append('<section><h2>%s</h2><div class="card"><ul class="plain">%s</ul></div></section>' % (esc(t(B, 'notices')), ''.join(
            '<li><span class="small">%s</span>%s</li>' % (esc(tr(x['date'])), a(B, x['url'], tr(x['text']))) for x in warn)))

    # säkerhet
    o.append('<section id="sakerhet"><h2>%s</h2><div class="card">' % esc(t(B, 'sec') % name))
    hits = [(b, [f for f in b.get('fixes', []) if f['product'] == name]) for b in B.D.get('bulletins', []) if b['m'] == MAKER]
    hits = [(b, f) for b, f in hits if f and b.get('sources')]
    if hits:
        o.append('<p class="small">%s</p><ul class="plain">' % esc(t(B, 'secnote')))
        for b, fixes in hits:
            rows = []
            for f in fixes:
                mine, fx = B.vnum(p['ver']), B.vnum(f['fixed'])
                if not mine or not fx or mine[:2] != fx[:2]:
                    state = '<span class="chip warn vq">%s</span>' % esc(t(B, 'unknown') % (p['ver'], f['fixed']))
                elif mine >= fx:
                    state = '<span class="chip ok vq">%s</span>' % esc(t(B, 'has') % p['ver'])
                else:
                    state = '<span class="chip crit vq">%s</span>' % esc(t(B, 'lacks') % p['ver'])
                rows.append('<dt>%s</dt><dd>%s</dd><dt>%s</dt><dd>%s</dd><dt>%s</dt><dd>%s</dd>' % (
                    esc(t(B, 'affected')), esc(tr(f['affected'])), esc(t(B, 'fixed')), esc(f['fixed']), esc(t(B, 'cmp')), state))
            o.append('<li><b>%s</b><span class="small">%s</span><dl class="ev">%s<dt>%s</dt><dd>%s</dd></dl></li>' % (
                esc(tr(b['title'])), esc(tr(b['date'])), ''.join(rows), esc(t(B, 'src')), a(B, b['sources'][0]['url'], tr(b['sources'][0]['label']))))
        o.append('</ul>')
    else:
        o.append('<p>%s</p>' % esc(t(B, 'nosec')))
    o.append('</div></section>')

    links = [('../', t(B, 'all')), ('../#sakerhet', t(B, 'vsec')), (up + '#firmware', t(B, 'start'))]
    links += [('../%s/' % s, t(B, 'plink') % q['name']) for q, s, _r in products(B) if s != sl]
    o.append('<section><h2>%s</h2><div class="card"><ul class="plain">%s</ul></div></section><p class="fine">%s</p>' % (
        esc(t(B, 'more')), ''.join('<li><a href="%s">%s</a></li>' % (esc(u), esc(x)) for u, x in links), esc(t(B, 'indep'))))
    o.append(B.foot())
    return path, ''.join(o)


def build(B):
    """Bygger sidorna för aktuellt språk och ger tillbaka adresserna."""
    try:
        prov = json.load(open(os.path.join(B.root, 'provenance.json'), encoding='utf-8'))
    except (OSError, ValueError):
        prov = {}
    out = []
    for p, sl, row in products(B):
        path, html = page(B, p, sl, row, prov)
        d = os.path.join(B.root, *path.strip('/').split('/'))
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(html)
        out.append(path)
    return out
