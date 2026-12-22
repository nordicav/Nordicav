#!/usr/bin/env python3
"""Hämtar CISA:s katalog över aktivt utnyttjade sårbarheter och skriver kev.json.
Körs där nätverket är öppet: python3 refresh/refresh_kev.py
Test utan nätverk: python3 refresh/refresh_kev.py --file kev_full.json"""
import json, os, re, sys, urllib.request, datetime
URL = 'https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json'
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if '--file' in sys.argv:
    full = json.load(open(sys.argv[sys.argv.index('--file') + 1], encoding='utf-8'))
else:
    full = json.load(urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'radar-refresh'}), timeout=60))
data = json.load(open(os.path.join(root, 'data.json'), encoding='utf-8'))
VEND = {'Cisco': r'^cisco', 'Crestron': r'crestron', 'Yealink': r'yealink', 'Neat': r'^neat\b', 'Logitech': r'logitech',
        'Poly': r'^poly\b|polycom', 'Lenovo': r'lenovo', 'LG': r'^lg\b', 'Samsung': r'samsung', 'Microsoft': r'microsoft',
        'Pexip': r'pexip', 'Smartsign': r'smartsign', 'Sennheiser': r'sennheiser', 'Shure': r'shure', 'Biamp': r'biamp',
        'Extron': r'^extron', 'AMX': r'^amx|harman', 'Q-SYS': r'qsc|q-sys', 'Kramer': r'kramer'}
PROD = {'Cisco': r'expressway|unified comm|webex|roomos|telepresence|collaboration|meeting|video|broadworks',
        'Samsung': r'magicinfo|signage', 'LG': r'webos|signage|pro:centric|display|hotel', 'Lenovo': r'thinksmart',
        'Microsoft': r'teams|rooms', 'Poly': r'.'}
page_ids = set(re.findall(r'CVE-\d{4}-\d+', json.dumps(data, ensure_ascii=False)))
by_id = {v['cveID']: v for v in full['vulnerabilities']}
# CVE:er som nämns på sidan, med leverantörskoppling från sidans säkerhetsposter
cve_vendor = {}
for s in data['security']:
    for i in re.findall(r'CVE-\d{4}-\d+', s['title'] + ' ' + s['html']):
        cve_vendor.setdefault(i, s['m'])
items, hit = {}, set()
for v in full['vulnerabilities']:
    for k, rx in VEND.items():
        if re.search(rx, v['vendorProject'], re.I):
            if k in PROD and not re.search(PROD[k], v['product'] + ' ' + v['vulnerabilityName'], re.I):
                continue
            hit.add(k); items[v['cveID']] = dict(m=k, vendor=v['vendorProject'], product=v['product'], cve=v['cveID'], name=v['vulnerabilityName'], added=v['dateAdded'], due=v['dueDate'], ransom=v['knownRansomwareCampaignUse']); break
for i, m in cve_vendor.items():
    v = by_id.get(i)
    if v and i not in items:
        items[i] = dict(m=m, vendor=v['vendorProject'], product=v['product'], cve=i, name=v['vulnerabilityName'], added=v['dateAdded'], due=v['dueDate'], ransom=v['knownRansomwareCampaignUse'])
checked = {}
for i in sorted(page_ids):
    v = by_id.get(i)
    checked[i] = dict(**{'in': True, 'added': v['dateAdded'], 'product': v['vendorProject'] + ' ' + v['product']}, **({'ransom': 'Known'} if v['knownRansomwareCampaignUse'] == 'Known' else {})) if v else {'in': False}
out = dict(fetched_at=datetime.date.today().isoformat(), source='https://www.cisa.gov/known-exploited-vulnerabilities-catalog',
           catalog_version=full.get('catalogVersion'), catalog_released=full.get('dateReleased'), total_entries=full.get('count'),
           filter='Leverantör och produkt, se refresh/refresh_kev.py', clean=[k for k in VEND if k not in hit],
           checked=checked, items=sorted(items.values(), key=lambda x: x['added'], reverse=True))
json.dump(out, open(os.path.join(root, 'kev.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
import status
for x in out['items']:
    status.record(x['m'], x['product'] + ' ' + x['cve'], out['source'], 'cisa_kev', '', x['added'])
print('kev.json:', len(out['items']), 'poster,', len(checked), 'kontrollerade CVE,', 'utan träff:', ', '.join(out['clean']))
