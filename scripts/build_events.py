#!/usr/bin/env python3
"""Bygger ids.json (fasta id för tillverkare och produkter) och events.json (en gemensam händelselista)
ur data.json och kev.json. Ändrar inga andra filer. Sidan använder dem inte ännu.

Regler:
- Ett id delas ut en gång och ändras aldrig. Byter en produkt namn: skriv det nya namnet i "name" i ids.json
  och lägg det gamla i "aliases". Poster tas aldrig bort.
- En händelse kopplas bara till en produkt när namnet stämmer exakt. Hellre ingen koppling än fel modell."""
import hashlib, json, os, re

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MON = {m: i + 1 for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'maj', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec'])}
LIFECYCLE = {'eos': 'eos', 'eol': 'eol', 'eosann': 'eos_announced', 'cert': 'certification_ends'}


def load(name, default=None):
    try:
        with open(os.path.join(root, name), encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save(name, obj):
    with open(os.path.join(root, name), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def slug(s):
    s = s.lower().replace('+', ' plus ')
    for a, b in (('å', 'a'), ('ä', 'a'), ('ö', 'o'), ('é', 'e')):
        s = s.replace(a, b)
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def norm(s):
    return ' '.join(str(s).lower().split())


def iso(s):
    """'2026-12-22' eller '22 dec 2026' till ISO. Okänt eller ofullständigt datum ger None."""
    s = str(s or '').strip().lower()
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})$', s)
    if m:
        return s if m.group(2) != '00' and m.group(3) != '00' else None
    m = re.match(r'(\d{1,2}) ([a-z]{3})[a-z]* (\d{4})$', s)
    if m and m.group(2) in MON:
        return '%s-%02d-%02d' % (m.group(3), MON[m.group(2)], int(m.group(1)))
    return None


def href(s):
    m = re.search(r'href="(https?://[^"]+)"', str(s or ''))
    if m:
        return m.group(1)
    return s if str(s).startswith('http') else None


def free_id(wanted, taken):
    i, n = wanted, 2
    while i in taken:
        i, n = '%s-%d' % (wanted, n), n + 1
    return i


def main():
    cfg, d, kev = load('vertical.json'), load('data.json'), load('kev.json', {'items': []})
    reg = load('ids.json') or {'vertical': cfg['id'], 'vendors': {}, 'products': {}}

    # Tillverkare: nyckeln i data.json -> fast id
    vid = {}
    for i, v in reg['vendors'].items():
        for key in [v['key']] + v.get('aliases', []):
            vid[key] = i
    for _, vs in d['vendors']:
        for key, label in vs:
            if key not in vid:
                vid[key] = free_id(slug(key), reg['vendors'])
                reg['vendors'][vid[key]] = {'key': key, 'name': label}

    # Produkter
    pid = {}
    for i, p in reg['products'].items():
        for name in [p['name']] + p.get('aliases', []):
            pid[(p['vendor'], norm(name))] = i
    for p in d['products']:
        k = (vid[p['m']], norm(p['name']))
        if k not in pid:
            pid[k] = free_id('%s-%s' % (k[0], slug(p['name'])), reg['products'])
            reg['products'][pid[k]] = {'vendor': k[0], 'name': p['name']}

    events, seen = [], set()

    def add(kind, m, title, date=None, url=None, product=None, **extra):
        v = vid.get(m, slug(m))
        p = pid.get((v, norm(product))) if product else None
        base = '|'.join([kind, v, title.replace('End of sale', 'slutsåld'), date or ''])
        e = {'id': hashlib.sha1(base.encode()).hexdigest()[:12], 'type': kind, 'vendor_id': v,
             'product_ids': [p] if p else [], 'date': date, 'title': title, 'url': url}
        e.update({k: x for k, x in extra.items() if x})
        if e['id'] not in seen:
            seen.add(e['id'])
            events.append(e)

    for r in d['releases']:
        add('firmware', r['m'], r['text'], iso(r['sort']), r.get('url'),
            check='source' if r.get('st') == 'auto' else 'needs_check')
    for s in d['security']:
        add('security', s['m'], s['title'], None, href(s.get('html')),
            check='source' if s.get('st') == 'auto' else 'needs_check')
    for a in d.get('advisories', []):
        add('security', a['m'], '%s: rättad version %s' % (a['product'], a['fixed']), iso(a.get('date')), a.get('url'),
            a['product'], fixed_version=a['fixed'])
    for x in kev.get('items', []):
        add('security', x['m'], '%s %s: aktivt utnyttjad' % (x['cve'], x['product']), iso(x.get('added')),
            kev.get('source'), cve=x['cve'])
    for g in d.get('eol', []):
        for item in g['items']:
            add('lifecycle', g['m'], '%s: %s' % (item, LIFECYCLE.get(g['status'], g['status'])), None,
                href(g.get('src')), item, status=LIFECYCLE.get(g['status'], g['status']))
    for u in d.get('upcoming', []):
        add('product', u['m'], u['product'], iso(u.get('date')), href(u.get('src')), u['product'], status=u.get('status'))

    assert all(e['type'] in cfg['event_types'] for e in events)
    events.sort(key=lambda e: (e['date'] or '', e['id']), reverse=True)
    save('ids.json', reg)
    save('events.json', {'vertical': cfg['id'], 'updated': d['updated'], 'events': events})
    linked = sum(1 for e in events if e['product_ids'])
    print('events.json: %d händelser (%d kopplade till en produkt), ids.json: %d tillverkare, %d produkter'
          % (len(events), linked, len(reg['vendors']), len(reg['products'])))


if __name__ == '__main__':
    main()
