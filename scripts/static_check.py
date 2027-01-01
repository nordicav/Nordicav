"""Stoppar om den förinlästa texten i index.html inte stämmer med data.json. Kör från repots rot."""
import json
import sys

import build_start

page = open('index.html', encoding='utf-8').read()
D = json.load(open('data.json', encoding='utf-8'))
if build_start.render(page, D) != page:
    sys.exit('FEL: index.html stämmer inte med data.json. Kör python3 scripts/build_pages.py.')
print('OK: förinläst text stämmer med data.json.')
