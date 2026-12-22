#!/usr/bin/env python3
"""Läser firmwarefliken på varje Yealink-produktsida (Android) och uppdaterar data.json per produkt.
Varje produkt har egen version. Ett nummer för en produkt får aldrig användas för en annan.
Kan en sida inte läsas lämnas den produkten orörd."""
import json, os, re, datetime
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://support.yealink.com/products/video-conferencing-product/'
# rad-id, produktnamn i data.json, visningsnamn, sida
PRODUCTS = [
    ('yealink-a50', 'MeetingBar A50', 'MeetingBar A50', 'a50/01985e4ea57d76d7899799496b921616'),
    ('yealink-a40', 'MeetingBar A40', 'MeetingBar A40', 'a40/01985e4dc9e276199365248ec1238db9'),
    ('yealink-a30', 'MeetingBar A30', 'MeetingBar A30', 'a30/01985e4c9d3576ed8e923e95813377d7'),
    ('yealink-a25', 'MeetingBar A25', 'MeetingBar A25', 'a25/019a32de9c8a7c0cb54706fcc49122c9'),
    ('yealink-a10', 'MeetingBar A10', 'MeetingBar A10', 'a10/01985e3e58687013a5ed54b491a27638'),
    ('yealink-mbpro', 'MeetingBoard Pro', 'MeetingBoard Pro', 'meetingboard-pro/01985e57ea677397922509f606759822'),
    ('yealink-m500', 'MeetingEye 500 (M500)', 'MeetingEye 500', 'm500/01985e4f62d6777086e03c87624c7a09'),
]
SV = ['jan', 'feb', 'mar', 'apr', 'maj', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec']
JS = """async (slug) => {
  await new Promise(r => setTimeout(r, 5000));
  const tab = [...document.querySelectorAll('main .tab-title')].find(e => e.textContent.trim() === 'Firmware & Tool');
  if (tab) tab.click();
  await new Promise(r => setTimeout(r, 5000));
  return [...document.querySelectorAll('a[href*="/docs/' + slug + '/"]')].map(a => [a.href, a.innerText.replace(/\\s+/g, ' ')]);
}"""

def num(v):
    return tuple(int(x) for x in v.split('.'))

def newest(links):
    """Högsta versionen bland länkarna 'Namn 1.2.3.4 - Firmware & Release Note ÅÅÅÅ-MM-DD'."""
    found = []
    for href, text in links:
        m = re.search(r'(\d+\.\d+\.\d+\.\d+) - Firmware & Release Note\s*(\d{4}-\d\d-\d\d)', text)
        if m: found.append((num(m.group(1)), m.group(1), m.group(2), href))
    return max(found)[1:] if found else None

def apply(d, rid, pname, label, ver, iso, url, today):
    row = next((r for r in d['rows'] if r['id'] == rid), None)
    if not row: return False
    row['checked'] = today
    if num(ver) <= num(row['ver']): return False
    y, mo, da = iso.split('-'); date = '%d %s %s' % (int(da), SV[int(mo) - 1], y)
    row.update(ver=ver, date=date, st='auto', sum=[], reviewed=False, src='<a href="%s">Yealink release note</a>' % url.replace('"', '%22'))
    row.pop('verNote', None); row.pop('dateNote', None)
    for p in d['products']:
        if p['m'] == 'Yealink' and p['name'] == pname: p.update(ver=ver, date=date)
    text = '%s %s' % (label, ver)
    if not any(r['m'] == 'Yealink' and r['text'] == text for r in d['releases']):
        d['releases'].append(dict(m='Yealink', text=text, sort=iso, date=date, st='auto', url=url))
    return True

def main():
    from playwright.sync_api import sync_playwright
    path = os.path.join(root, 'data.json'); d = json.load(open(path, encoding='utf-8'))
    today = datetime.date.today().isoformat(); read, new, failed = 0, 0, []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for rid, pname, label, page in PRODUCTS:
            pg = b.new_page()
            try:
                resp = pg.goto(BASE + page + '?resourceType=1', wait_until='networkidle', timeout=60000)
                if resp and resp.status in (401, 403, 429): raise RuntimeError('HTTP %d' % resp.status)
                hit = newest(pg.evaluate(JS, page.split('/')[0]))
                if not hit: raise RuntimeError('ingen version hittad')
                read += 1; new += apply(d, rid, pname, label, *hit, today)
            except Exception as e:
                failed.append('%s: %s' % (label, str(e)[:100]))
            pg.close()
        b.close()
    if read: json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('Yealink: %d av %d sidor lästa, %d nya versioner' % (read, len(PRODUCTS), new))
    for f in failed: print('Yealink ej läst -', f)

if __name__ == '__main__':
    main()
