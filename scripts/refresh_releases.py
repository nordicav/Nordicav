#!/usr/bin/env python3
"""Läser Shures firmwarearkiv med en riktig webbläsare (Playwright) och lägger till nya mötesrumsrelease i data.json.
Lägger bara till poster. Tar aldrig bort eller ändrar befintliga. Misslyckas den, ändras ingenting."""
import json, os, re, sys, datetime
import status
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'https://www.shure.com/en-US/support/downloads/software-firmware-archive?size=n_100_n&sort-field=versionreleasedate&sort-direction=desc'
V = json.load(open(os.path.join(root, 'vertical.json'), encoding='utf-8'))
MEETING = re.compile(V['readers']['shure']['product_filter'], re.I)
MONTHS = {m: i + 1 for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'])}
SV = ['jan', 'feb', 'mar', 'apr', 'maj', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec']

def parse(text):
    """Text från sidan: rader 'FIRMWARE|SOFTWARE', namn, version, 'See Release Notes', datum."""
    L = [l.strip() for l in text.split('\n') if l.strip()]
    out = []
    for i, l in enumerate(L):
        if l in ('FIRMWARE', 'SOFTWARE') and i + 4 < len(L):
            m = re.match(r'([A-Za-z]+) (\d{1,2}), (\d{4})$', L[i + 4])
            if m and m.group(1) in MONTHS:
                out.append(dict(kind=l, name=L[i + 1], ver=L[i + 2], iso='%s-%02d-%02d' % (m.group(3), MONTHS[m.group(1)], int(m.group(2)))))
    return out

def fetch_text():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(); pg.goto(URL, wait_until='networkidle', timeout=90000)
        pg.wait_for_timeout(3000); t = pg.inner_text('main'); b.close(); return t

def main():
    text = open(sys.argv[sys.argv.index('--file') + 1], encoding='utf-8').read() if '--file' in sys.argv else fetch_text()
    items = [x for x in parse(text) if MEETING.search(x['name'])]
    for x in items:
        status.record('Shure', x['name'].split(' - ')[0].strip(), URL.split('?')[0], 'firmware_archive', x['ver'], x['iso'])
    if not items:
        status.fail('Shure', 'Firmwarearkivet', URL.split('?')[0], 'firmware_archive', 'inga rader lästes')
        print('Shure: inga rader lästes, ingenting ändras'); return 1
    path = os.path.join(root, 'data.json'); d = json.load(open(path, encoding='utf-8'))
    have = {(r['m'], r['sort'], r['text']) for r in d['releases']}
    new = 0
    for x in items:
        y, mo, da = x['iso'].split('-')
        t = '%s %s' % (x['name'].split(' - ')[0].strip(), x['ver'])
        if (('Shure', x['iso'], t)) in have: continue
        base = x['name'].split(' - ')[0].split()[0]
        if any(r['m'] == 'Shure' and r['sort'] == x['iso'] and x['ver'] in r['text'] and base in r['text'] for r in d['releases']): continue   # redan med, även i samlad post
        d['releases'].append(dict(m='Shure', text=t, sort=x['iso'], date='%d %s %s' % (int(da), SV[int(mo) - 1], y), st='auto', url=URL.split('?')[0]))
        new += 1
    if new:
        d['updated'] = datetime.date.today().isoformat()
        json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('Shure: %d nya poster (av %d lästa mötesrumsrader)' % (new, len(items))); return 0

if __name__ == '__main__':
    sys.exit(main())
