#!/usr/bin/env python3
"""Läser Newline Europes Tech Notes och uppdaterar Newline-produkterna i data.json, en version per modellserie.
Kan sidan inte läsas, eller hittas för få serier, ändras ingenting."""
import json, os, re, datetime
import status
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'https://newline-interactive.com/eu/tech-notes/'
SRC = '<a href="%s">Newline Europe, Tech Notes</a>' % URL
# Mönster för rubriken på sidan, visningsnamn
PRODUCTS = [
    (r'26QELT', 'Elara Elite (26QELT)'), (r'26Q & ', 'Elara Elite (26Q)'), (r'23QCA\+', 'Elara Pro (23QCA+)'),
    (r'23QCA', 'CA (23QCA)'), (r'23QAS', 'AS (23QAS)'), (r'Lyra Pro.*23QA', 'Lyra Pro (23QA)'),
    (r'21Q 4 ?GB', 'Lyra (21Q 4 GB)'), (r'21Q 8 ?GB', 'Lyra (21Q 8 GB)'), (r'22Q\)', 'Elara (22Q)'),
    (r'Vega Pro', 'Vega Pro (Z24)'), (r'Vega.*22Z', 'Vega (22Z)'), (r'DV ?ONE ?\+', 'DV One+ (DV24Plus)'),
    (r'STV\+ Series', 'STV+ (STV24Plus)'), (r'DSX Series', 'DSX (DSX26)'), (r'XRT Series', 'XRT (XRT26)'),
    (r'C Series \(C23\)', 'C-serien (C23)'), (r'S Series \(S23\)', 'S-serien (S23)'), (r'S Series \(S26\)', 'S-serien (S26)'),
    (r'RS\+ Series', 'RS+ (19RS)'), (r'Naos\+', 'Naos+ (21IP)'), (r'Naos Series', 'Naos (20UP)'),
    (r'Atlas Series', 'Atlas (20ER)'), (r'Mira Series', 'Mira (20HO)'), (r'Flex Series', 'Flex (AIO2721)'),
    (r'OPS EDLA \(3588\)', 'OPS EDLA (3588)'), (r'OPS EDLA \(WB7611A\)', 'OPS EDLA (WB7611A)'),
]
# Äldre poster (global supportsida utan datum) som samma serier på Europasidan ersätter
REPLACED = {'Q Pro (QA)-serien', 'Q-serien', 'Z Pro-serien', 'Z-serien', 'DSX-serien', 'DV+-serien', 'RS+-serien', 'Flex-serien'}
SV = ['jan', 'feb', 'mar', 'apr', 'maj', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec']
JS = r"""async () => {
  await new Promise(r => setTimeout(r, 6000));
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {acceptNode: n => n.parentElement.closest('script,style,noscript') ? 2 : 1});
  const L = []; while (w.nextNode()) { const s = w.currentNode.textContent.replace(/\s+/g, ' ').trim(); if (s) L.push(s); }
  const J = L.join('\n').replace(/(Version|date)\s*:?\s*\n:?\s*/gi, '$1: ').split('\n');
  const out = []; let head = '';
  for (let i = 0; i < J.length; i++) { const l = J[i];
    if (/\bSeries\b/i.test(l) && l.length < 70) head = l;
    const m = l.match(/version\s*:.*?\b[vV]?(\d+(?:\.\d+)+|M\d+)\s*$/i) || l.match(/version\s*:\s*[vV]?(\d+(?:\.\d+)+|M\d+)/i);
    if (m) { const d = J.slice(i + 1, i + 4).find(x => /date/i.test(x)) || ''; out.push([head, m[1], d.replace(/.*date\s*:?\s*/i, '').slice(0, 40)]); }
  }
  return out;
}"""

def parse_date(s):
    """Datum som ÅÅÅÅ-MM-DD, eller None om sidan inte anger dag, månad och år."""
    s = s.strip()
    w = re.match(r'(\d{1,2})(?:st|nd|rd|th)? ([A-Z][a-z]+) (\d{4})', s)
    if w: s = '%s %s %s' % (w[2], w[1], w[3])
    m = re.match(r'(\d{1,2})[./](\d{1,2})[./](\d{4})', s)
    if m: y, mo, da = int(m[3]), int(m[2]), int(m[1])
    else:
        m = re.match(r'([A-Z][a-z]+)\.?,? (\d{1,2})(?:st|nd|rd|th)?,? (\d{4})', s)
        months = [x.lower() for x in ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']]
        if not m or m[1][:3].lower() not in months: return None
        y, mo, da = int(m[3]), months.index(m[1][:3].lower()) + 1, int(m[2])
    try: return datetime.date(y, mo, da).isoformat()
    except ValueError: return None

def pick(items):
    """Första träffen per serie (sidan har nyast överst)."""
    found = {}
    for head, ver, date in items:
        for rx, name in PRODUCTS:
            if re.search(rx, head, re.I):
                found.setdefault(name, (ver, parse_date(date)))
                break
    return found

def apply(d, found, today):
    new = 0
    old = {p['name']: p for p in d['products'] if p['m'] == 'Newline'}
    add = []
    for rx, name in PRODUCTS:
        if name not in found: continue
        ver, iso = found[name]
        date = '%d %s %s' % (int(iso[8:]), SV[int(iso[5:7]) - 1], iso[:4]) if iso else None
        p = dict(name=name, kind='OPS-dator' if name.startswith('OPS') else 'Interaktiv skärm', stream=None, m='Newline', ver=ver,
                 note='Datum enligt Newline Europe.' if iso else 'Datum ej angivet av tillverkaren.', src=SRC)
        status.record('Newline', name, URL, 'tech_notes', ver, iso)
        if date: p['date'] = date
        add.append(p)
        if old.get(name, {}).get('ver') != ver: new += 1
        text = '%s %s' % (name, ver)
        if iso and iso >= '2026' and not any(r['m'] == 'Newline' and r['text'] == text for r in d['releases']):
            d['releases'].append(dict(m='Newline', text=text, sort=iso, date=date, st='auto', url=URL))
    names = {p['name'] for p in add}
    rest = [p for p in d['products'] if not (p['m'] == 'Newline' and (p['name'] in names or p['name'] in REPLACED))]
    at = next((i for i, p in enumerate(rest) if p['m'] == 'Newline'), len(rest))
    d['products'] = rest[:at] + add + rest[at:]
    return new

def main():
    from playwright.sync_api import sync_playwright
    path = os.path.join(root, 'data.json'); d = json.load(open(path, encoding='utf-8'))
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page()
            resp = pg.goto(URL, wait_until='domcontentloaded', timeout=90000)
            if resp and resp.status in (401, 403, 429): raise RuntimeError('HTTP %d' % resp.status)
            found = pick(pg.evaluate(JS)); b.close()
        if len(found) < 15: raise RuntimeError('bara %d serier hittade' % len(found))
    except Exception as e:
        status.fail('Newline', 'Alla serier', URL, 'tech_notes', e)
        print('Newline ej läst -', str(e)[:200]); return
    prov = status.load(status.PROV, {}); prov.pop('Newline|Alla serier|tech_notes', None); status.save(status.PROV, prov)
    new = apply(d, found, datetime.date.today().isoformat())
    json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('Newline: %d serier lästa, %d nya versioner' % (len(found), new))

if __name__ == '__main__':
    main()
