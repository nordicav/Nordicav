"""Jämför förinläst startsida (utan JavaScript) med den JavaScript ritar, rad för rad.
Kräver playwright. Kör från repots rot: python3 scripts/static_browser_test.py [bildmapp]"""
import functools, http.server, sys, threading
from playwright.sync_api import sync_playwright

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory='.'))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/' % srv.server_port

# Det JavaScript lägger till utöver den förinlästa texten tas bort före jämförelsen.
GRAB = """() => {
  const txt = e => { const c = e.cloneNode(true);
    c.querySelectorAll('details, button i, [class*=kev]').forEach(x => x.remove());
    if (e.closest('#sec')) c.querySelectorAll('.chip.k').forEach(x => x.remove());  // CISA-märkningar
    return c.textContent.replace(/\\s+/g, ' ').trim(); };
  const links = e => [...e.querySelectorAll('a[href]')].filter(a => !a.closest('details, [class*=kev]')).map(a => a.getAttribute('href'));
  const all = s => [...document.querySelectorAll(s)].map(e => ({t: txt(e), l: links(e)}));
  return {firmware: all('#tb tr[data-m], #tb tr.grp'), sakerhet: all('#sec > li[data-m]'),
          nyheter: all('#nylist > li'), handelser: all('#notes > [data-m]')};
}"""

bad = 0
shots = sys.argv[1] if len(sys.argv) > 1 else None
with sync_playwright() as p:
    b = p.chromium.launch()
    res = {}
    for js in (False, True):
        pg = b.new_page(java_script_enabled=js, viewport={'width': 1200, 'height': 900}, locale='sv-SE')
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto(URL, wait_until='networkidle')
        res[js] = pg.evaluate(GRAB)
        assert 'Läser in' not in pg.inner_text('body'), 'Läser in-text kvar'
        if errors: print('JS-fel:', errors); bad += 1
        if shots:
            pg.screenshot(path='%s/%s.png' % (shots, 'med-js' if js else 'utan-js'))
            pg.screenshot(path='%s/%s-hela.png' % (shots, 'med-js' if js else 'utan-js'), full_page=True)
        pg.close()
    for name in res[False]:
        a, c = res[False][name], res[True][name]
        if name == 'sakerhet':
            # utan JavaScript får poster saknas, men ingen får finnas som JavaScript inte visar
            key = lambda r: (r['t'], tuple(r['l']))
            shown = {key(r) for r in c}
            extra = [r for r in a if key(r) not in shown]
            print('%-10s statiskt %d, JavaScript %d, avvikande %d' % (name, len(a), len(c), len(extra)))
            bad += len(extra)
            for r in extra[:3]: print('  ', r['t'][:160])
        else:
            diff = [(x, y) for x, y in zip(a, c) if x != y]
            print('%-10s statiskt %d, JavaScript %d, avvikande %d' % (name, len(a), len(c), len(diff) + abs(len(a) - len(c))))
            bad += len(diff) + abs(len(a) - len(c))
            for x, y in diff[:3]: print('   statiskt:', x['t'][:200], '\n   JS      :', y['t'][:200])

    # data går inte att hämta
    pg = b.new_page()
    pg.route('**/data.json*', lambda r: r.abort())
    pg.goto(URL, wait_until='networkidle')
    n = pg.evaluate("[document.querySelectorAll('#sec li[data-m]').length, document.querySelectorAll('#tb tr[data-m]').length, document.querySelectorAll('#tb tr.shut').length]")
    print('utan data.json: säkerhetsposter %d (ska vara 0), firmwarerader %d, dolda rader %d (ska vara 0)' % tuple(n))
    bad += n[0] + n[2]
    b.close()
srv.shutdown()
print('OK' if not bad else 'FEL: %d avvikelser' % bad)
sys.exit(1 if bad else 0)
