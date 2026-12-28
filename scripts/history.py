#!/usr/bin/env python3
"""AVradars historiklogg: history/log.jsonl. Den bara växer. Ingen rad ändras eller tas bort.

  python3 scripts/history.py [--skriv]             det som är nytt sedan sist
  python3 scripts/history.py visa A40              visa historiken för en produkt eller sökord
  python3 scripts/history.py rattelse <id> fel     en tidigare rad var AVradars fel (eller: ostyrkt)
  python3 scripts/history.py backfill              en gång: fyll loggen ur gits tidigare data.json

Bara nattkörningen på GitHub (grenen main) skriver i loggen. En vanlig körning visar bara vad som
skulle läggas till, så testvärden och halvfärdiga ändringar kan inte hamna där. --skriv tvingar.

Radtyper:
  about         vad loggen är och inte är (första raden)
  observation   ett värde AVradar visade. change:
                  baseline   fanns när loggen startade
                  new        ny uppgift
                  value      nytt värde
                  text       samma versionsnummer eller annan källa, bara text/status ändrad
  removed       uppgiften visas inte längre i AVradar (säger inget om tillverkaren)
  verified      de rader vars värde den dagen lästes i källan
  correction    en tidigare rad var AVradars fel

first_seen    första dagen AVradar visade just det värdet
last_seen     senaste 'verified' för raden. Saknas den har värdet inte kunnat kontrolleras automatiskt.
observed_at   när raden skrevs (för baseline: när värdet sparades i AVradar)
published_at  tillverkarens datum, bara när ett helt datum är känt
previous_value       AVradars egen tidigare observation: AVradar har alltså sett ändringen
previous_per_source  vad källan själv säger gällde förut. Det är inte en AVradar-observation
change=precision     samma datum angivet mer exakt, inget har flyttats

Slutdatum kommer från lifecycle.json och tillverkarbesked från statements.json. Försvinner en post
eller en fil, eller går en källa inte att läsa, skrivs ingenting: senaste raden står kvar.

En ändring i AVradar är inte samma sak som ett släpp hos tillverkaren. Som tillverkarobservation räknas
bara en rad som har lästs i källan (verified) och inte har rättats.
"""
import datetime, hashlib, json, os, re, subprocess, sys
from zoneinfo import ZoneInfo

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(root, 'history', 'log.jsonl')
TZ = ZoneInfo('Europe/Stockholm')
ABOUT = ('AVradars historik börjar 21 december 2026. Historiken visar när AVradar har observerat en uppgift. '
         'Den är inte en komplett historik över tillverkarens publiceringar före detta datum.')
# Fasta, publika rättelsetexter. Interna förklaringar sparas inte i loggen.
NOTES = {'fel': 'Rättelse – AVradar. Tidigare uppgift var felaktig. Uppgiften har korrigerats efter kontroll mot källan.',
         'ostyrkt': 'Rättelse – AVradar. Tidigare uppgift kunde inte styrkas mot en källa och har tagits bort.'}
MON = {m: i + 1 for i, m in enumerate('jan feb mar apr maj jun jul aug sep okt nov dec'.split())}
EMPTY = ('', '–', '-', 'Ingen version hämtad ännu')


def load(name, default):
    try:
        with open(os.path.join(root, name), encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return default


def read_log():
    if not os.path.exists(LOG):
        return []
    with open(LOG, encoding='utf-8') as f:
        return [json.loads(l) for l in f if l.strip()]


def append(entries):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + '\n')


def slug(s):
    s = s.lower().replace('+', ' plus ')
    for a, b in (('å', 'a'), ('ä', 'a'), ('ö', 'o'), ('é', 'e')):
        s = s.replace(a, b)
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def iso(s):
    s = str(s or '').strip().lower().replace('uppdaterad ', '')
    if re.match(r'\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$', s):
        return s
    m = re.match(r'(\d{1,2}) ([a-z]{3})[a-z]* (\d{4})$', s)
    return '%s-%02d-%02d' % (m.group(3), MON[m.group(2)], int(m.group(1))) if m and m.group(2) in MON else None


def link(s):
    s = str(s or '')
    m = re.search(r'href="(https?://[^"]+)"', s)
    return m.group(1) if m else (s if s.startswith('http') else None)


# Poster i de här filerna tas aldrig som bortplockade: tystnad säger inget om tillverkaren.
KEEP = ('end_date:', 'statement:', 'version_status')
END_TYPES = ('service-end', 'feature-end', 'cert-expiry', 'support-end', 'cert-end', 'full-sw-end', 'security-end')
STATUSES = {'cve': ('affected', 'not_affected', 'fixed', 'investigating', 'none_found'),
            'version': ('withdrawn', 'corrected')}


def checked(name):
    """Poster ur lifecycle.json eller statements.json. En ofullständig post hoppas över, inget gissas."""
    for x in load(name, {}).get('items', []):
        src = x.get('source') or {}
        url = str(src.get('url') or '').startswith('https://')
        if name == 'lifecycle.json':
            ok = x.get('id') and x.get('m') and url and x.get('type') in END_TYPES and re.match(
                r'\d{4}-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?$', str(x.get('date')))
        else:
            ok = (x.get('m') and x.get('subject') and x.get('status') in STATUSES.get(x.get('kind'), ())
                  and (x.get('searched') if x.get('status') == 'none_found' else url))
        if ok:
            yield x
        else:
            print('Hoppar över ofullständig post i %s: %s' % (name, x.get('id') or x.get('subject')))


def facts(d, kev, ids):
    """Allt AVradar visar just nu, som {nyckel: uppgift}."""
    out = {}
    names = {}
    for i, p in ids.get('products', {}).items():
        for n in [p['name']] + p.get('aliases', []):
            names[(p['vendor'], n.lower())] = i
    vids = {}
    for i, v in ids.get('vendors', {}).items():
        for k in [v['key']] + v.get('aliases', []):
            vids[k] = i

    def add(kind, m, subject, field, value, product=None, **extra):
        if value in EMPTY or value is None:
            return
        # Ordet byttes 28 dec 2026. Loggens nycklar behåller det gamla, så att inget ser ut att ha ändrats.
        subject, value, product = (x.replace('End of sale', 'slutsåld') if isinstance(x, str) else x for x in (subject, value, product))
        v = vids.get(m, slug(m))
        key = '%s|%s|%s|%s' % (kind, v, subject, field)
        if key in out:
            if out[key]['value'] == str(value):
                return
            key += '|' + str(value)
        e = dict(key=key, vendor=v, subject=subject, field=field, value=str(value),
                 product=names.get((v, product.lower())) if product else None)
        e.update({k: x for k, x in extra.items() if x})
        out[key] = e

    # Äldsta versionerna av data.json saknar rad-id. Koppla dem till dagens id via leverantör och namn.
    who = lambda r: (r.get('m'), str(r.get('who', '')).split('<')[0])
    known = {who(r): r['id'] for r in load('data.json', {}).get('rows', []) if r.get('id')}
    rows = {}
    for r in d.get('rows', []):
        i = r.get('id') or known.get(who(r)) or slug(' '.join(map(str, who(r))))
        rows[i] = dict(r, id=i)
    for r in rows.values():
        if not r.get('nover'):
            add('row', r['m'], r['id'], 'version', r.get('ver'), source_url=link(r.get('src')),
                published_at=iso(r.get('date')), status=r.get('st'))
    for p in d.get('products', []):
        r = rows.get(p.get('stream'), {})
        add('product', p['m'], p['name'], 'version', p.get('ver'), product=p['name'], stream=p.get('stream'),
            source_url=link(p.get('src')) or link(r.get('src')), published_at=iso(p.get('date')))
    for r in d.get('releases', []):
        add('release', r['m'], r['text'], 'release', r['text'], source_url=r.get('url'),
            published_at=iso(r.get('sort')), status=r.get('st'))
    for field, items in (('security_alert', d.get('security', [])), ('security_bulletin', d.get('bulletins', []))):
        for s in items:
            det = s.get('detail') or s
            cves = sorted(set(re.findall(r'CVE-\d{4}-\d+', s.get('title', '') + ' ' + det.get('happened', ''))))
            src = det.get('sources') or []
            add('security', s['m'], ','.join(cves) or s['title'], field, s['title'], cves=cves,
                affects=det.get('affects'), action=det.get('action'),
                source=src[0]['label'] if src else None,
                source_url=src[0]['url'] if src else link(s.get('html')),
                published_at=iso(det.get('date')), published_text=det.get('date'), status=s.get('st'))
    for a in d.get('advisories', []):
        add('fix', a['m'], a['product'], 'security_fixed_version', a.get('fixed'), product=a['product'],
            source_url=a.get('url'), published_at=iso(a.get('date')))
    for x in kev.get('items', []):
        add('exploited', x['m'], x['cve'], 'cisa_kev', x.get('product') or x['cve'], source_url=kev.get('source'),
            published_at=iso(x.get('added')))
    for g in d.get('eol', []):
        for item in g.get('items', []):
            add('lifecycle', g['m'], item, 'status', g.get('status'), product=item, source_url=link(g.get('src')))
    for x in checked('lifecycle.json'):
        add('enddate', x['m'], x['id'], 'end_date:' + x['type'], x['date'], label=x.get('product'),
            source=x['source'].get('label'), source_url=x['source']['url'],
            published_at=iso(x.get('source_published')), source_updated=x.get('source_updated'),
            previous_per_source=x.get('previous_per_source'), read_on=x.get('read'))
    for x in checked('statements.json'):
        src = x.get('source') or {}
        field = 'statement:cve' if x['kind'] == 'cve' else 'version_status'
        add('statement', x['m'], x['subject'], field, x['status'], label=x.get('product'),
            versions=x.get('versions'), searched=x.get('searched'), source=src.get('label'),
            source_url=src.get('url'), published_at=iso(x.get('source_published')), read_on=x.get('read'))
    return out


def current(log):
    """Senaste gällande rad per nyckel."""
    cur = {}
    wrong = {e['ref'] for e in log if e['type'] == 'correction'}
    for e in log:
        if e['type'] == 'observation':
            if e['id'] not in wrong:
                cur[e['key']] = e
        elif e['type'] == 'removed':
            cur.pop(e['key'], None)
    return cur


def nums(s):
    return re.findall(r'\d+(?:\.\d+)+', s)


def kind_of_change(old, f):
    if not old:
        return 'new'
    if f['field'].startswith('end_date:') and f['value'] != old['value'] and f['value'].startswith(old['value']):
        return 'precision'
    if old['value'] == f['value'] or (f['field'] in ('version', 'security_fixed_version') and nums(f['value'])
                                      and nums(old['value']) == nums(f['value'])):
        return 'text'
    return 'value'


def diff(log, now, stamp, **flags):
    cur = current(log)
    first = {}
    for e in log:
        if e['type'] == 'observation':
            first.setdefault((e['key'], e['value']), e['first_seen'])
    day = stamp.astimezone(TZ).date().isoformat()
    at = stamp.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    # Produktkopplingen (product) är intern och ger aldrig en egen rad.
    same = ('value', 'source_url', 'status', 'affects', 'action', 'published_at', 'published_text',
            'previous_per_source', 'versions')
    new = []

    def rec(kind, f):
        e = dict(f, type=kind, observed_at=at, **flags)
        e['id'] = hashlib.sha1(('%s|%s|%s|%s' % (kind, f['key'], f.get('value'), at)).encode()).hexdigest()[:12]
        return e

    for key, f in now.items():
        old = cur.get(key)
        if old and all(old.get(k) == f.get(k) for k in same):
            continue
        change = kind_of_change(old, f)
        # Slutdatum och besked: upptäckt den dag källan lästes, även om nattkörningen skriver raden senare.
        found = iso(f.get('read_on')) or day
        seen = old['first_seen'] if change == 'text' else first.get((key, f['value']), found)
        e = dict(f, first_seen=seen, change=change, replaces=old['id'] if old else None)
        if old and old['value'] != f['value']:
            e['previous_value'] = old['value']
        new.append(rec('observation', e))
    gone = [e for k, e in cur.items() if k not in now and not k.startswith('release|')
            and not e['field'].startswith(KEEP)]
    if len(cur) > 50 and len(gone) > len(cur) * 0.3:
        sys.exit('Stoppar: %d av %d uppgifter saknas. Kontrollera data.json innan historiken skrivs.' % (len(gone), len(cur)))
    for e in gone:
        new.append(rec('removed', {'key': e['key'], 'vendor': e['vendor'], 'subject': e['subject'],
                                   'field': e['field'], 'value': e['value'], 'replaces': e['id']}))
    return new


def verified(log, today):
    """Rader vars versionsnummer står i den text som nattkontrollen läste i samma källa i dag."""
    watch, ch = load('watch.json', {}), load('changes.json', {})
    if ch.get('date') != today:
        return []
    with open(os.path.join(root, 'scripts', 'refresh_all.py'), encoding='utf-8') as f:
        code = f.read()
    urls = {}
    for key, url in re.findall(r"\('([a-z0-9-]+)',\s*'[^']*',\s*'(https?://[^']+)'", code):
        urls[key] = url.rstrip('/')
    bad = set(ch.get('unreadable', {}))
    done = {i for e in log if e['type'] == 'verified' and e['date'] == today for i in e['records']}
    ok = []
    for e in current(log).values():
        if e['field'] not in ('version', 'security_fixed_version') or e['id'] in done:
            continue
        nums = re.findall(r'\d+(?:\.\d+)+', e['value'])
        src = (e.get('source_url') or '').rstrip('/')
        for key, text in watch.items():
            if key in bad or urls.get(key) != src or not nums:
                continue
            if all(re.search(r'(?<![\d.])%s(?!\.?\d)' % re.escape(n), text) for n in nums):
                ok.append(e['id'])
                break
    return ok


def read_in_source(log):
    """Slutdatum och besked: 'read' i indatafilen säger vilken dag källan lästes. {dag: [rad-id]}."""
    now = facts({}, {}, load('ids.json', {}))
    done = {(e['date'], i) for e in log if e['type'] == 'verified' for i in e['records']}
    out = {}
    for key, e in current(log).items():
        f = now.get(key)
        if f and e['field'].startswith(KEEP) and f['value'] == e['value'] and f.get('source_url') == e.get('source_url'):
            day = iso(f.get('read_on'))
            if day and (day, e['id']) not in done:
                out.setdefault(day, []).append(e['id'])
    return out


def may_write():
    return '--skriv' in sys.argv or (os.environ.get('GITHUB_ACTIONS') == 'true'
                                     and os.environ.get('GITHUB_REF') == 'refs/heads/main')


def update(stamp=None):
    stamp = stamp or datetime.datetime.now(datetime.timezone.utc)
    log = read_log()
    if not log:
        sys.exit('Loggen saknas. Ingen ny logg startas automatiskt.')
    new = diff(log, facts(load('data.json', {}), load('kev.json', {'items': []}), load('ids.json', {})), stamp)
    today = stamp.astimezone(TZ).date().isoformat()
    ok = verified(log + new, today)
    days = read_in_source(log + new)
    if ok:
        days.setdefault(today, []).extend(ok)
    if may_write():
        append(new)
        append([{'type': 'verified', 'date': d, 'records': sorted(days[d])} for d in sorted(days)])
    print('%s: %d nya rader, %d värden kontrollerade i källan'
          % ('Historik' if may_write() else 'Provkörning, inget sparat', len(new), sum(map(len, days.values()))))


def backfill():
    if read_log():
        sys.exit('Loggen finns redan. Den skrivs aldrig om.')
    def git(*a):
        return subprocess.run(['git', '-C', root] + list(a), capture_output=True, text=True)
    ids = load('ids.json', {})
    log = []
    for line in git('log', '--reverse', '--format=%H %cI', '--', 'data.json', 'kev.json').stdout.split('\n'):
        if not line:
            continue
        h, when = line.split()
        snap = {}
        for n in ('data.json', 'kev.json'):
            r = git('show', '%s:%s' % (h, n))
            snap[n] = json.loads(r.stdout) if r.returncode == 0 else {}
        log += diff(log, facts(snap['data.json'], snap['kev.json'], ids), datetime.datetime.fromisoformat(when))
    # Byggdagarnas mellanled sparas inte. Kvar blir dagens värden och de uppgifter som ska visas som rättelser.
    errors = [('yealink-m500', '331.320.0.64', 'fel'), ('yealink-android', '331.320.0.64', 'fel'),
              ('Crestron Home (CP4-R)', 'Crestron Home OS 4.12', 'fel'), ('aver-hub', None, 'ostyrkt')]
    live = {e['id'] for e in current(log).values()}
    keep, fixes = [], []
    for e in log:
        if e['type'] != 'observation':
            continue
        hit = [n for s, v, n in errors if e['subject'] == s and (v == e['value'] or (v is None and '0.0.0000.32' in e['value']))]
        if e['id'] in live or hit:
            keep.append(dict(e, change='baseline', replaces=None))
        if hit and e['id'] not in live:
            fixes.append(correction(e, hit[0], datetime.datetime.now(datetime.timezone.utc)))
    today = datetime.datetime.now(TZ).date().isoformat()
    new = [{'type': 'about', 'text': ABOUT}] + keep + fixes
    ok = verified(new, today)
    append(new + ([{'type': 'verified', 'date': today, 'records': sorted(ok)}] if ok else []))
    print('Baslinje: %d uppgifter, %d rättelser, %d kontrollerade' % (len(keep), len(fixes), len(ok)))


def show(q):
    log = read_log()
    seen = {}
    for e in log:
        if e['type'] == 'verified':
            for i in e['records']:
                seen[i] = max(e['date'], seen.get(i, ''))
    wrong = {e['ref']: e['note'] for e in log if e['type'] == 'correction'}
    for e in log:
        if e['type'] in ('observation', 'removed') and q.lower() in (e['key'] + ' ' + e['value']).lower():
            print(e['id'], e.get('first_seen') or e['observed_at'][:10], e['type'], '|', e['vendor'], '|', e['subject'],
                  '|', e['field'], '=', e['value'][:60], '| last_seen', seen.get(e['id'], '–'),
                  ('| RÄTTAD: ' + wrong[e['id']]) if e['id'] in wrong else '')


def correction(row, kind, stamp):
    return {'type': 'correction', 'ref': row['id'], 'note': NOTES[kind], 'vendor': row['vendor'],
            'subject': row['subject'], 'value': row['value'],
            'observed_at': stamp.strftime('%Y-%m-%dT%H:%M:%SZ')}


def correct(ref, kind):
    row = next((e for e in read_log() if e.get('id') == ref and e['type'] == 'observation'), None)
    if not row or kind not in NOTES:
        sys.exit('Ange ett id ur loggen och "fel" eller "ostyrkt".')
    append([correction(row, kind, datetime.datetime.now(datetime.timezone.utc))])


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x != '--skriv']
    if not a:
        update()
    elif a[0] == 'backfill':
        backfill()
    elif a[0] == 'visa':
        show(a[1])
    elif a[0] == 'rattelse':
        correct(a[1], a[2])   # en rättelse är alltid avsiktlig
    else:
        sys.exit(__doc__)
