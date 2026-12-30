#!/usr/bin/env python3
"""Läser firmwarefliken på varje Yealink-produktsida (Android) och uppdaterar data.json per produkt.
Varje produkt har egen version. Ett nummer för en produkt får aldrig användas för en annan.
Kan en sida inte läsas lämnas den produkten orörd."""
import json, os, re, datetime
import status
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
# End of sale (EOS) produkter som har firmwarelista. De kan fortfarande få rättningar.
EOS = [
    ('MeetingBoard (Windows)', 'meetingboard-windows/019cdcbcd7dc7e4ebf7e0506a60165dc'),
    ('MeetingBoard', 'meetingboard/0198e55ded6f771da0732a5dab787307'),
    ('MeetingBar A20', 'a20/01985e4b44eb7bf38ba84b3826400796'),
    ('RoomPanel Plus', 'roompanel-plus/01985eb40a1c7b648375ccb87b564ce5'),
    ('RoomPanel', 'roompanel/01985eb34ebb7b7998a0637b260bcbec'),
    ('RoomCast', 'roomcast/01985eb424027260b45a67e6862f8309'),
    ('RoomCast for Zoom Rooms', 'roomcast-for-zoom-rooms/01985ea4930a7a53bd7ee607775c0628'),
    ('MTouch II', 'mtouch-ii/01985eb5bccc7974901bc9aef0ee38dd'),
    ('MSpeaker II', 'mspeaker-ii/01985ebd7a4d78c48b83a99135eb120e'),
    ('MSpeech', 'mspeech/01985ebd2dc97a6b8bf86471fa18d8b9'),
    ('WPP20', 'wpp20/01985ebdaa3f7e9ea702a3cf0d072595'),
    ('ETV', 'etv/0198e55e2dfe7d678a18160cf825a082'),
    ('MeetingEye 800', 'meetingeye-800/01991427903b70f7bc4cf7026f815eab'),
    ('MeetingEye 600', 'meetingeye-600/0199142807967270900e19996c4a1a29'),
    ('MeetingEye 400 Pro', 'meetingeye-400-pro/0199142874a27c57825eb3bf71296d44'),
    ('MeetingEye 400', 'meetingeye-400/01991428cb4078b5b3b242bd77552d13'),
    ('UVC84', 'uvc84/01985eb7e51a77f782b5cbda95d235fa'),
    ('UVC80', 'uvc80/0199142c0091764bbaf700086df53a6f'),
    ('UVC50', 'uvc50/0199142c7ff37eb2a5d9939cceaf4e49'),
    ('UVC40', 'uvc40/01985eb83c607989800a440d666fbb61'),
    ('VC880/VC800/VC500', 'vc880/019914292b087177b7a4eb53121478e8'),
    ('VC200', 'vc200/0199142a144979dcb001e37c9c4a7644'),
    ('VC200-E', 'vc200-e/0199142b9fbc7ea4bdd298c100eb2f40'),
    ('CTP20', 'ctp20/01985eb60b2d7cdfb98e7120fee97992'),
    ('CP960 UVC Zoom Rooms Kit', 'cp960-uvc-zoom-rooms-kit/01991425e2ea7df482171e1a62bb83a2'),
    ('CP960 (USB-läge)', 'cp960-usb-mode/01985ebe35fe74debacf469b64cce4d2'),
]
EOS_JS = """(slug) => [...document.querySelectorAll('a[href*="/docs/' + slug + '/"]')].map(a => [a.href, a.innerText.replace(/\\s+/g, ' ')])"""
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
        m = re.search(r'(\d+\.\d+\.\d+\.\d+)(?:\.rom)? - Firmware & Release Note.*?(\d{4}-\d\d-\d\d)', text)
        if m: found.append((num(m.group(1)), m.group(1), m.group(2), href))
    return max(found)[1:] if found else None

def note_link(url):
    """Produktens källa: release noten för just den versionen."""
    return '<a href="%s">Yealink release note</a>' % url.replace('"', '%22')

def apply(d, rid, pname, label, ver, iso, url, today):
    row = next((r for r in d['rows'] if r['id'] == rid), None)
    if not row: return False
    row['checked'] = today
    if num(ver) <= num(row['ver']): return False
    y, mo, da = iso.split('-'); date = '%d %s %s' % (int(da), SV[int(mo) - 1], y)
    row.update(ver=ver, date=date, st='auto', sum=[], reviewed=False, src='<a href="%s">Yealink release note</a>' % url.replace('"', '%22'))
    row.pop('verNote', None); row.pop('dateNote', None)
    for p in d['products']:
        if p['m'] == 'Yealink' and p['name'] == pname: p.update(ver=ver, date=date, src=note_link(url))
    text = '%s %s' % (label, ver)
    if not any(r['m'] == 'Yealink' and r['text'] == text for r in d['releases']):
        d['releases'].append(dict(m='Yealink', text=text, sort=iso, date=date, st='auto', url=url))
    return True

def sv_date(iso):
    y, mo, da = iso.split('-'); return '%d %s %s' % (int(da), SV[int(mo) - 1], y)

def apply_eos(d, hits, today):
    """hits: {namn: (version, datum, länk)}. Lägger till årets släpp i historiken och skriver om EOS-noten."""
    year = today[:4]; new = 0
    recent = sorted(((h[1], n, h[0], h[2]) for n, h in hits.items() if h[1][:4] >= str(int(year))), reverse=True)
    for iso, name, ver, url in recent:
        text = '%s %s (End of sale)' % (name, ver)
        if not any(r['m'] == 'Yealink' and r['text'] == text for r in d['releases']):
            d['releases'].append(dict(m='Yealink', text=text, sort=iso, date=sv_date(iso), st='auto', url=url)); new += 1
    for p in d['products']:
        h = hits.get(p['name'])
        if p['m'] == 'Yealink' and h and 'End of sale' in p.get('kind', ''): p.update(ver=h[0], date=sv_date(h[1]), src=note_link(h[2]))
    e = next((e for e in d['eol'] if e['m'] == 'Yealink' and e['status'] == 'eos'), None)
    if e:
        base = 'Listan är Yealinks flik EOS Product (End of Sale). End of sale betyder inte att firmwaren slutat komma.'
        got = '; '.join('%s %s (%s)' % (n, v, sv_date(i)) for i, n, v, u in recent)
        e['note'] = base + (' Ny firmware under %s enligt produktsidorna: %s.' % (year, got) if got else '') + ' Kontrollerad %s.' % sv_date(today)
    return new

# Tillbehör (paneler, sensorer, styrplattor) med egen firmware
PERIPH = [
    ('MTouch Plus / E2 / MShare E2', 'mtouch-plus/01985ea5b87e775f81a506768c58d208'),
    ('MTouch Plus-MB', 'mtouch-plus-mb/019b4f0866d775e5aa6b843578eb5413'),
    ('MTouch Plus-EXT', 'mtouch-plus-ext/01985ea7ab187c278b0725f74548fa89'),
    ('CTP25', 'ctp25/01985ea6e8ee75c7bc68a537d5efe6b3'),
    ('CTP18', 'ctp18/0199273f8f9278219facbfe723ebcd51'),
    ('RoomPanel Plus E2', 'roompanel-plus-e2/0198ab6d8d1d7a8d9daa1f5fb290bf86'),
    ('RoomPanel E2', 'roompanel-e2/0198ab6d46677286b58a9ceb59d84193'),
    ('MeetingDisplay', 'meetingdisplay/0199177092c1768aa89ee7892ed76e4b'),
    ('RoomCast E2', 'roomcast-e2/01985ea47a5b7348a0b6da18fd6b4b1c'),
    ('RoomSensor Pro', 'roomsensor-pro/01985eae34e77329875e5b745c63b9da'),
    ('RoomSensor', 'roomsensor/01985eae935d7586a2527e629d4de58c'),
]

def apply_periph(d, hits, today):
    new = 0
    for name, (ver, iso, url) in hits.items():
        text = '%s %s' % (name, ver)
        if iso[:4] >= today[:4] and not any(r['m'] == 'Yealink' and r['text'] == text for r in d['releases']):
            d['releases'].append(dict(m='Yealink', text=text, sort=iso, date=sv_date(iso), st='auto', url=url)); new += 1
        p = next((p for p in d['products'] if p['m'] == 'Yealink' and p['name'] == name), None)
        if not p:
            p = dict(name=name, kind='Tillbehör', stream=None, m='Yealink', note='Firmware enligt Yealinks produktsida.',
                     src='<a href="https://support.yealink.com/categories/video-conferencing-product/01985e29c13c770bbc41c9e7fed61696">Yealink Support</a>')
            d['products'].append(p)
        # Säkerhetsbulletinen kan ange en nyare version än produktsidan. Skriv aldrig tillbaka en äldre.
        if p.get('ver') and num(ver) < num(p['ver']): continue
        p.update(ver=ver, date=sv_date(iso), src=note_link(url))
    return new

def read_eos(b, d, today):
    hits, failed = {}, []
    pg = b.new_page()
    for name, page in EOS + PERIPH:
        try:
            resp = pg.goto(BASE + page + '?resourceType=1', wait_until='domcontentloaded', timeout=45000)
            if resp and resp.status in (401, 403, 429): raise RuntimeError('HTTP %d' % resp.status)
            pg.locator('main .tab-title', has_text='Firmware & Tool').first.click(timeout=15000)
            slug = page.split('/')[0]
            pg.wait_for_selector('a[href*="/docs/%s/"]' % slug, state='attached', timeout=15000)
            pg.wait_for_timeout(1500)
            hit = newest(pg.evaluate(EOS_JS, slug))
            if not hit: raise RuntimeError('ingen version hittad')
            hits[name] = hit
            status.record('Yealink', name, BASE + page, 'firmware_list', hit[0], hit[1])
        except Exception as e:
            failed.append('%s: %s' % (name, str(e).split('\n')[0][:60]))
            status.fail('Yealink', name, BASE + page, 'firmware_list', e)
    pg.close()
    per = {n: hits.pop(n) for n, _ in PERIPH if n in hits}
    print('Yealink tillbehör: %d av %d sidor lästa, %d nya poster' % (len(per), len(PERIPH), apply_periph(d, per, today)))
    failed = [f for f in failed if f.split(':')[0] in dict(EOS)]
    new = apply_eos(d, hits, today) if len(hits) >= 20 else 0
    print('Yealink EOS: %d av %d sidor lästa, %d nya poster%s' % (len(hits), len(EOS), new, ', ej lästa: ' + ', '.join(f.split(':')[0] for f in failed) if failed else ''))
    return len(hits) >= 20 or bool(per)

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
                status.record('Yealink', pname, BASE + page, 'firmware_list', hit[0], hit[1])
            except Exception as e:
                failed.append('%s: %s' % (label, str(e)[:100]))
                status.fail('Yealink', pname, BASE + page, 'firmware_list', e)
            pg.close()
        eos = read_eos(b, d, today)
        b.close()
    if read or eos: json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('Yealink: %d av %d sidor lästa, %d nya versioner' % (read, len(PRODUCTS), new))
    for f in failed: print('Yealink ej läst -', f)

if __name__ == '__main__':
    main()
