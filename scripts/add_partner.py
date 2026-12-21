#!/usr/bin/env python3
"""Läser ett GitHub-ärende (issue-formulär) från miljövariabeln ISSUE_BODY och lägger till företaget i partners.json.
Avvisar post med e-post, telefonnummer, icke-https-adress eller för långa fält. Skriver utfallet till stdout (första raden OK eller AVVISAD)."""
import json, os, re, sys, datetime
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(root, 'partners.json')
TYPES = {'AV-integratör', 'Återförsäljare', 'Distributör', 'Serviceföretag', 'Utbildare'}
MAKERS = {'Cisco','Crestron','Yealink','Poly','Logitech','Neat','Shure','Sennheiser','Biamp','Q-SYS','Kramer','Extron','AMX','LG','Samsung','Lenovo'}

def sections(body):
    out, key = {}, None
    for line in body.replace('\r', '').split('\n'):
        if line.startswith('### '): key = line[4:].strip(); out[key] = []
        elif key is not None: out[key].append(line)
    return {k: '\n'.join(v).strip() for k, v in out.items()}

def parse(body, today=None):
    s = sections(body)
    name, web, city, typ = (s.get(k, '').strip() for k in ('Företag', 'Webbplats', 'Huvudort', 'Typ av verksamhet'))
    makers = sorted(m for m in MAKERS if re.search(r'- \[[xX]\] ' + re.escape(m) + r'\s*$', s.get('Tillverkare ni arbetar med (valfritt)', ''), re.M))
    if not re.search(r'- \[[xX]\] Jag får företräda', s.get('Bekräftelse', '')): return None, 'samtycke saknas'
    if not (2 <= len(name) <= 80 and 2 <= len(city) <= 60): return None, 'namn eller ort har fel längd'
    if typ not in TYPES: return None, 'okänd typ'
    if not re.match(r'^https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/[^\s]*)?$', web) or len(web) > 200: return None, 'webbplatsen måste vara en https-adress'
    for v in (name, city, web):
        if re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', v) or re.search(r'\+?\d[\d\s-]{7,}\d', v): return None, 'e-post eller telefonnummer får inte stå i fälten'
    return dict(name=name, web=web, city=city, type=typ, makers=makers, added=today or datetime.date.today().isoformat(), source='egen anmälan, ej verifierad'), None

def main():
    rec, err = parse(os.environ.get('ISSUE_BODY', ''))
    if err: print('AVVISAD: ' + err); return 1
    data = json.load(open(PATH, encoding='utf-8')) if os.path.exists(PATH) else []
    if any(p['name'].lower() == rec['name'].lower() or p['web'].rstrip('/') == rec['web'].rstrip('/') for p in data):
        print('AVVISAD: finns redan'); return 1
    data.append(rec); data.sort(key=lambda p: (p['city'].lower(), p['name'].lower()))
    json.dump(data, open(PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('OK: ' + rec['name']); return 0

if __name__ == '__main__': sys.exit(main())
