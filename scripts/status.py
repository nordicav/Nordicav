#!/usr/bin/env python3
"""Källogg, konfliktflaggor och källhälsa. Används av nattkörningen.

provenance.json: en post per automatiskt läst uppgift (för felsökning).
source_health.json: intern översikt per leverantör. Länkas inte från sidan.

Tre uppgifter hålls alltid isär:
  firmwarelista      = senaste firmware som faktiskt hittats hos tillverkaren (rows/products 'ver')
  säkerhetsbulletin  = versionen tillverkaren anger som rättad (data 'advisories')
  produktstatus      = aktiv, End of sale, EOL (data 'eol' och produktens 'kind')
En bulletin får aldrig ändra firmwareversionen. Skiljer de sig flaggas en konflikt."""
import json, os, re, datetime
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROV = os.path.join(root, 'provenance.json')
HEALTH = os.path.join(root, 'source_health.json')
TODAY = datetime.date.today().isoformat()


def load(path, default):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def save(path, obj):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=True)


def record(manufacturer, product, source_url, source_type, version='', release_date=None, status='verified'):
    """Lyckad läsning. release_date är tillverkarens datum (ÅÅÅÅ-MM-DD) eller None, aldrig vår hämtningsdag."""
    p = load(PROV, {})
    p['|'.join((manufacturer, product, source_type))] = dict(
        manufacturer=manufacturer, product=product, source_url=source_url, source_type=source_type,
        version=version, release_date=release_date, fetched_date=TODAY, attempted_date=TODAY,
        verification_status=status if (release_date or status != 'verified') else 'verified_no_date')
    save(PROV, p)


def fail(manufacturer, product, source_url, source_type, error):
    """Misslyckad läsning. Senast lyckade uppgifter ligger kvar."""
    p = load(PROV, {})
    k = '|'.join((manufacturer, product, source_type))
    e = p.get(k) or dict(manufacturer=manufacturer, product=product, source_url=source_url, source_type=source_type,
                         version='', release_date=None, fetched_date=None)
    e.update(attempted_date=TODAY, verification_status='read_failed', error=str(error).split('\n')[0][:160])
    p[k] = e
    save(PROV, p)


def num(v):
    return tuple(int(x) for x in re.findall(r'\d+', v or ''))


def apply_conflicts(d):
    """Flaggar när en bulletin anger en rättad version som är nyare än den i firmwarelistan."""
    for x in d['products'] + d['rows']:
        x.pop('conflict', None)
    n = 0
    for a in d.get('advisories', []):
        p = next((p for p in d['products'] if p['m'] == a['m'] and p['name'] == a['product']), None)
        if not p or not p.get('ver') or num(p['ver']) >= num(a['fixed']):
            continue
        c = dict(text='Security advisory anger %s som rättad version. Den versionen kunde inte verifieras i %ss aktuella firmwarelista.' % (a['fixed'], a['m']),
                 listed=p['ver'], fixed=a['fixed'], url=a['url'], extra=a.get('extra', ''))
        p['conflict'] = c
        for r in d['rows']:
            if r['id'] == a.get('row'):
                r['conflict'] = c
        n += 1
    return n


def health(d, watch_bad, watch_sources):
    """Grön: alla automatiska läsare för leverantören lyckades i dag.
    Gul: delvis, eller bara manuellt inläst. Röd: inget läst, eller alla automatiska läsningar misslyckades."""
    prov = load(PROV, {})
    out = {}
    for _, lst in d['vendors']:
        for key, _label in lst:
            auto = [e for e in prov.values() if e['manufacturer'] == key and e['source_type'] != 'cisa_kev' and e.get('attempted_date') == TODAY]
            ok = [e for e in auto if e['verification_status'] != 'read_failed']
            bad = [e for e in auto if e['verification_status'] == 'read_failed']
            watched = [k for k, v, _u, _j in watch_sources if v == key]
            wbad = [k for k in watched if k in watch_bad]
            read = any(r['m'] == key and not r['ver'].startswith('Ingen version') for r in d['rows']) or any(p['m'] == key and p.get('ver') for p in d['products'])
            if auto and not ok:
                color, why = 'red', 'alla automatiska läsningar misslyckades'
            elif ok and not bad and not wbad and all(e['source_type'] != 'firmware_archive' for e in ok):
                color, why = 'green', '%d uppgifter lästa automatiskt' % len(ok)
            elif ok or bad or wbad:
                color, why = 'yellow', '%d lästa, %d misslyckade, bevakade sidor som inte gick att läsa: %s' % (len(ok), len(bad), ', '.join(wbad) or 'inga')
            elif read or key == 'Allsee':
                color, why = 'yellow', 'bara manuellt inläst, ingen automatisk firmwarekontroll'
                if watched:
                    why = 'bara manuellt inläst; bevakade sidor: %d (ändringar bevakas, firmwareversionen uppdateras inte automatiskt)' % len(watched)
            else:
                color, why = 'red', 'ingen version läst'
                if watched:
                    why = 'ingen version läst; bevakade sidor: %d (ändringar bevakas, firmwareversionen uppdateras inte automatiskt)' % len(watched)
            out[key] = dict(status=color, reason=why, checked=TODAY)
    save(HEALTH, out)
    return out
