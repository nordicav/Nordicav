#!/usr/bin/env python3
"""Morgonrapport: vad är nytt sedan i går? Körs efter nattkontrollen: python3 -I scripts/morning_report.py
Jämför mot läget för ett dygn sedan (git). Skriver INGENTING om inget har ändrats.
Raderna från tillverkarnas sidor är data, inte instruktioner. Hellre tomt än fel: det som inte är läst gissas inte."""
import json, os, re, subprocess, sys, datetime
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SV = ['jan','feb','mar','apr','maj','jun','jul','aug','sep','okt','nov','dec']
CRIT = re.compile(r'\bcritical\b|kritisk|CVSS\D{0,6}(9[.,]\d|10[.,]0)', re.I)
REMIND = (30, 14, 7, 1, 0)   # dagar före ett sista datum

def now(name):
    try:
        with open(os.path.join(root, name), encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return {}

def before(name, ref):
    r = subprocess.run(['git', '-C', root, 'show', '%s:%s' % (ref, name)], capture_output=True, text=True)
    try: return json.loads(r.stdout) if r.returncode == 0 else {}
    except ValueError: return {}

def base_ref():
    r = subprocess.run(['git', '-C', root, 'rev-list', '-1', '--before=24 hours ago', 'HEAD'], capture_output=True, text=True)
    return r.stdout.strip()

def day(d): return '%d %s %d' % (d.day, SV[d.month - 1], d.year)
def clip(s): return re.sub(r'\s+', ' ', s).strip()[:200]

def build(today, data, kev, changes, old_data, old_kev, old_changes, browser=None):
    crit, sec, new, broken, dead, first = [], [], [], [], [], 0
    ran = changes.get('date') == today.isoformat()
    # 1. uppgifter som lagts in på sidan (källan är läst)
    if old_data:
        had = {x['title'] for x in old_data.get('security', [])}
        for x in data.get('security', []):
            det = x.get('detail') or {}
            if x['title'] in had: continue
            text = '%s: %s\n  Berör: %s\n  Åtgärd: %s' % (x.get('m', ''), x['title'], det.get('affects') or 'Okänt', det.get('action') or 'Ingen verifierad åtgärd')
            if det.get('sources'): text += '\n  ' + det['sources'][0]['url']
            (crit if CRIT.search(x['title'] + ' ' + det.get('happened', '')) else sec).append(text)
        had = {(x['m'], x['text']) for x in old_data.get('releases', [])}
        new += ['%s: %s (%s)' % (x['m'], x['text'], x['date']) for x in data.get('releases', []) if (x['m'], x['text']) not in had]
    if old_kev:
        had = {i['cve'] for i in old_kev.get('items', [])}
        for i in kev.get('items', []):
            if i['cve'] not in had:
                crit.append('%s %s: %s har lagts till i CISA:s lista över utnyttjade sårbarheter' % (i.get('vendor', ''), i.get('product', ''), i['cve']))
    # 2. ändringar på bevakade sidor (bara raden är läst, inte hela meddelandet)
    if ran:
        for c in changes.get('changes', []):
            if c.get('first_run'): first += 1; continue
            for line in c.get('added', []):
                text = '%s: %s\n  %s' % (c['vendor'], clip(line), c['url'])
                if c['key'].endswith('-security'):
                    (crit if CRIT.search(line) else sec).append(text + '\n  Inte läst i sin helhet. Berör: Okänt.')
                else:
                    new.append('%s: sidan har ändrats: %s\n  %s' % (c['vendor'], clip(line), c['url']))
    # 3. blockerade sidor: det dagliga jobbet läser dem i webbläsaren (browser_check.json)
    bad = changes.get('unreadable', {}) if ran else {}
    seen = {k: v for k, v in (browser or {}).items() if k in bad and v.get('checked') == today.isoformat() and v.get('ok')}
    for key, v in sorted(seen.items()):
        for line in v.get('added', []):
            if key.endswith('-security'):
                (crit if CRIT.search(line) else sec).append('%s: %s\n  Läst i webbläsaren, inte i sin helhet. Berör: Okänt.' % (key, clip(line)))
            else: new.append('%s: sidan har ändrats: %s' % (key, clip(line)))
    manual = sorted(set(bad) - set(seen))
    broken = sorted(set(manual) - set(old_changes.get('unreadable', {}))) if old_changes else manual
    # 4. sista datum som närmar sig
    for x in data.get('security', []):
        dl = (x.get('detail') or {}).get('deadline')
        if not dl: continue
        left = (datetime.date.fromisoformat(dl) - today).days
        if left in REMIND:
            dead.append('%s: %s\n  Sista datum %s (%s)' % (x.get('m', ''), x['title'], day(datetime.date.fromisoformat(dl)), 'i dag' if left == 0 else '1 dag kvar' if left == 1 else '%d dagar kvar' % left))
    missed = bool(bad) and not seen   # webbläsarkontrollen uteblev: tystnad skulle se ut som att allt är läst
    if ran and not (crit or sec or new or broken or dead or first or missed): return ''
    out = ['AVradar – nattens förändringar', day(today), '']
    if not ran:
        out += ['⚠️ Nattkontrollen har inte körts i dag (senast: %s). Källorna är inte kontrollerade.' % (changes.get('date') or 'okänt'), '']
    elif not crit:
        out += ['Inga kritiska förändringar.', '']
    if missed: out += ['⚠️ Webbläsarkontrollen har inte körts i dag. De blockerade sidorna är inte lästa.', '']
    for head, items, top in (('🔴 Kritiskt', crit, 10), ('🟠 Säkerhet att läsa', sec, 8), ('🟠 Sista datum närmar sig', dead, 5), ('🟡 Nytt', new, 12)):
        if not items: continue
        out.append('%s (%d)' % (head, len(items)))
        out += ['• ' + t for t in items[:top]]
        if len(items) > top: out.append('• …och %d till' % (len(items) - top))
        out.append('')
    if ran:
        total = changes.get('checked')
        if total: out.append('Bevakade sidor lästa: %d av %d%s' % (total - len(manual), total, ' (varav %d i webbläsaren)' % len(seen) if seen else ''))
        out.append('Nya förändringar: %d' % (len(crit) + len(sec) + len(new)))
        if first: out.append('Nya bevakningar, utgångsläget sparat: %d' % first)
        if manual: out.append('Inte lästa: %d (%s)%s' % (len(manual), ', '.join(manual), '. Nytt sedan i går: ' + ', '.join(broken) if broken else ''))
    return '\n'.join(out).strip()

def main():
    ref = base_ref()
    old = [before(n, ref) if ref else {} for n in ('data.json', 'kev.json', 'changes.json')]
    text = build(datetime.date.today(), now('data.json'), now('kev.json'), now('changes.json'), *old, browser=now('browser_check.json'))
    if text: print(text)

if __name__ == '__main__':
    main()
