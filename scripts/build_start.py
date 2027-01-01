"""Skriver startsidans firmware, säkerhet, nyheter och händelser direkt i index.html,
så att sidan går att läsa utan JavaScript. JavaScript tömmer rutorna och ritar om dem.

Säkerhet: hellre utelämnad rad än osäker eller gammal. Rutorna byggs alltid om från början
ur data.json. Går det inte blir de tomma; gammalt innehåll står aldrig kvar.
"""
import datetime
import html
import json
import os
import re

MON = ['jan', 'feb', 'mar', 'apr', 'maj', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec']
MARKS = ('fw', 'sec', 'ny', 'notes')


def esc(s):
    return html.escape(str(s), quote=True)


def sd(iso):
    y, m, d = iso.split('-')
    return '%d %s %s' % (int(d), MON[int(m) - 1], y)


def slug(s):
    s = s.lower().replace('å', 'a').replace('ä', 'a').replace('ö', 'o').replace('é', 'e')
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def safe(s):
    """Text ur data.json med enbart https-länkar, <small> och <br>. Annat ger None."""
    rest = re.sub(r'<a href="https://[^"<>]+"( rel="noopener")?>|</a>|</?small>|<br ?/?>', '', s or '')
    return None if re.search(r'<[a-zA-Z/!]', rest) else (s or '')


def chip(st, src):
    if st != 'auto':
        cls, text = 'warn', 'Behöver kontrolleras'
    elif re.search(r'action1\.com|h30434\.www3\.hp\.com', src or ''):
        cls, text = 'warn', 'Ej verifierad av tillverkaren'
    else:
        cls, text = 'auto', 'Officiell källa'
    return '<span class="chip %s">%s</span>' % (cls, text)


def updated(D):
    return '<span>Data uppdaterad</span> <span>%s</span>' % sd(D['updated'])


def firmware(D):
    order = []
    for r in D['rows']:
        if r['g'] not in order:
            order.append(r['g'])
    site = (D.get('site') or {}).get('url') or ''
    o = ['<tr><td colspan="4" class="muted">%s</td></tr>' % updated(D)]
    last = None
    for r in sorted(D['rows'], key=lambda x: order.index(x['g'])):
        who, src = safe(r.get('who')), safe(r.get('src'))
        note, dnote = safe(r.get('verNote')), safe(r.get('dateNote'))
        if None in (who, src, note, dnote) or not r.get('ver') or 'href="https://' not in src:
            continue
        if r['g'] != last:
            last = r['g']
            o.append('<tr class="grp" data-g="%s"><th colspan="4" scope="colgroup"><button type="button"><span>%s</span><i></i></button></th></tr>' % (esc(last), esc(D['groups'][last])))
        c = r.get('conflict')
        cfl = ''
        if c:
            cfl = '<small class="cfl"><b>Att se upp med</b> %s %s <a href="%s" rel="noopener">Bulletin</a></small>' % (esc(c['text']), esc(c.get('extra', '')), esc(c['url']))
        o.append('<tr data-m="%s" data-g="%s"><th scope="row">%s</th><td class="num" data-l="Version">%s%s%s</td><td class="num" data-l="Datum">%s%s</td><td data-l="Källa">%s<small>%s</small><small>%s</small><a class="vl" href="%sleverantor/%s/">%s</a></td></tr>' % (
            esc(r['m']), esc(r['g']), who, esc(r['ver']), '<small>%s</small>' % note if note else '', cfl,
            esc(r.get('date', '')), '<small>%s</small>' % dnote if dnote else '',
            chip(r.get('st'), src), src,
            'Kontrollerad ' + sd(r['checked']) if r.get('checked') else 'Kontrolleras inte automatiskt',
            esc(site), slug(r['m']), esc('Alla %s-produkter' % r['m'])))
    return ''.join(o)


def security_ok(s):
    """Bara verifierade poster med https-källänk. Vid minsta tvekan: utelämna."""
    src = (s.get('detail') or {}).get('sources') or []
    text = safe(s.get('html'))
    return bool(s.get('st') == 'auto' and s.get('chip') == 'Hämtad från källan' and s.get('m') and s.get('title')
                and text and 'href="https://' in text
                and all(str(x.get('url', '')).startswith('https://') for x in src))


def security(D):
    o = ['<li class="muted"><span class="d">%s. <span>Listan visar verifierade poster och är inte komplett.</span></span></li>' % updated(D)]
    for s in D['security']:
        if security_ok(s):
            o.append('<li data-m="%s"><span>%s</span><b>%s</b><span class="d">%s</span></li>' % (
                esc(s['m']), chip(s['st'], s['html']), esc(s['title']), s['html']))
    return ''.join(o)


def names(D):
    return {v[0]: v[1] for g in D['vendors'] for v in g[1]}


def news(D):
    N, o, seen = names(D), [], set()
    today = datetime.date.fromisoformat(D['updated'])
    n = 0
    for u in sorted(D.get('upcoming') or [], key=lambda x: x['date'], reverse=True):
        age = (today - datetime.date.fromisoformat(u['date'])).days
        if (u['status'] in ('launched', 'news') and age > 90) or u['m'] in seen:
            continue
        seen.add(u['m'])
        src = safe(u.get('src'))
        if src is None or 'href="https://' not in src:
            continue
        vn = N.get(u['m'], u['m'])
        name = u['product'] if u['product'].lower().startswith(vn.lower()) else vn + ' ' + u['product']
        old = ' <span class="chip warn k">Kontrollera</span>' if u['status'] in ('announced', 'ise') and age > 180 else ''
        o.append('<li data-v="%s" data-date="%s"><span><span class="chip auto">%s</span>%s</span><b>%s</b><span class="d">%s %s</span></li>' % (
            esc(u['m']), esc(u['date']), esc(D['upcomingStatus'][u['status']]), old, esc(name), esc(u['note']), src))
        n += 1
        if n == 16:
            break
    return ''.join(o) or '<li class="muted">Inga bekräftade nyheter just nu.</li>'


def notes(D):
    o = []
    for x in D.get('notes') or []:
        url = (x.get('source') or {}).get('url', '')
        if not url.startswith('https://'):
            continue
        o.append('<article class="card note" data-m="%s"><span class="chip auto" style="align-self:flex-start">%s</span><h3>%s</h3><span class="srcl">Tillverkarens information</span><p>%s <a href="%s">Källa (%s)</a></p></article>' % (
            esc(x['m']), esc(x['m']), esc(x['title']), esc(x['source_fact']), esc(url), esc(x['source']['label'])))
    return ''.join(o)


BLOCKS = {'fw': firmware, 'sec': security, 'ny': news, 'notes': notes}


def put(s, mark, body):
    a, b = '<!--SSR:%s-->' % mark, '<!--/SSR:%s-->' % mark
    if s.count(a) != 1 or s.count(b) != 1:
        raise ValueError('markören %s saknas eller finns flera gånger' % mark)
    return s[:s.index(a) + len(a)] + body + s[s.index(b):]


def render(page, D):
    for mark in MARKS:
        try:
            body = BLOCKS[mark](D)
        except Exception as e:  # hellre tomt än gammalt
            print('VARNING: förinläst %s utelämnas: %r' % (mark, e))
            body = ''
        page = put(page, mark, body)
    return page


def build(root):
    ip = os.path.join(root, 'index.html')
    D = json.load(open(os.path.join(root, 'data.json'), encoding='utf-8'))
    page = open(ip, encoding='utf-8').read()
    open(ip, 'w', encoding='utf-8').write(render(page, D))
    print('Startsidan förinläst: %d firmwarerader, %d av %d säkerhetsposter.' % (
        len(D['rows']), sum(map(security_ok, D['security'])), len(D['security'])))
