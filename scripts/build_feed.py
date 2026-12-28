#!/usr/bin/env python3
"""Bygger feed.xml (Atom) ur data.json. Körs efter varje datauppdatering: python3 refresh/build_feed.py"""
import json, html, os
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(root, 'data.json'), encoding='utf-8'))
V = json.load(open(os.path.join(root, 'vertical.json'), encoding='utf-8'))
names = {k: l for _, vs in d['vendors'] for k, l in vs}
rel = sorted(d['releases'], key=lambda r: r['sort'], reverse=True)
def iso(s):
    y, m, dd = s.split('-')
    return f"{y}-{m}-{dd if dd != '00' else '01'}T00:00:00Z"
out = ['<?xml version="1.0" encoding="utf-8"?>', '<feed xmlns="http://www.w3.org/2005/Atom">',
       f"<title>{html.escape(V['feed_title'])}</title>", '<id>tag:radar,2026:releases</id>',
       f"<updated>{d['updated']}T00:00:00Z</updated>"]
for r in rel:
    t = f"{names.get(r['m'], r['m'])}: {r['text']}"
    out += ['<entry>', f"<title>{html.escape(t)}</title>", f"<id>tag:radar,2026:{html.escape(r['m'])}:{html.escape(r['text'].replace('End of sale', 'slutsåld'))}:{r['sort']}</id>",
            f"<updated>{iso(r['sort'])}</updated>", f"<link href=\"{html.escape(r['url'])}\"/>",
            f"<summary>{html.escape(r['date'] + ('. Behöver kontrolleras.' if r['st'] != 'auto' else '. Automatiskt hämtad.'))}</summary>", '</entry>']
out.append('</feed>')
open(os.path.join(root, 'feed.xml'), 'w', encoding='utf-8').write('\n'.join(out))
print('feed.xml', len(rel), 'poster')
