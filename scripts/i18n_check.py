#!/usr/bin/env python3
"""Listar texter i data.json och kev.json som saknar översättning. Körs från repots rot.

    python3 scripts/i18n_check.py           skriver nya texter som JSON-lista
    python3 scripts/i18n_check.py --seen    markerar resten som genomgångna (behöver ingen översättning)

En text är ny om den saknas i någon av i18n/en.json, de.json, fr.json (data eller ui) och inte finns i i18n/seen.json.
"""
import json, re, sys

DATE = re.compile(r'^(\d{1,2}(–\d{1,2})? )?(jan|feb|mars?|apr|maj|juni?|juli?|aug|sep|okt|nov|dec)[a-z]* \d{4}$', re.I)


def strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, list):
        for v in o:
            yield from strings(v)
    elif isinstance(o, dict):
        for k, v in o.items():
            if k not in ('url', 'id'):
                yield from strings(v)


def load(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return default


LANGS = ('en', 'de', 'fr')
dicts = [load('i18n/%s.json' % l) for l in LANGS]
en = dicts[0]
seen = set(load('i18n/seen.json', []))
new = []
rules = [re.compile(r[0]) for r in en.get('rules', [])]
for s in [*strings(load('data.json')), *strings(load('kev.json', {}))]:
    if (all(s in d['data'] or s.strip() in d['ui'] for d in dicts) or s in seen or s in new
            or s.startswith('http') or any(r.fullmatch(s) for r in rules)
            or re.match(r'^<a [^>]*>[^<]*</a>$', s) or re.fullmatch(r'CVE-\d{4}-\d+', s) or DATE.match(s) or not re.search(r'[A-Za-zÅÄÖåäö]{3}', s)):
        continue
    new.append(s)

if '--seen' in sys.argv:
    with open('i18n/seen.json', 'w', encoding='utf-8') as f:
        json.dump(sorted(seen | set(new)), f, ensure_ascii=False, indent=0)
    print(len(new), 'markerade')
else:
    print(json.dumps(new, ensure_ascii=False, indent=1))
