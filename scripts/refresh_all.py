#!/usr/bin/env python3
"""Ett kommando som kollar alla bevakade källor: python scripts/refresh_all.py
1. Kör CISA KEV och Shure (befintliga skript).
2. Läser varje källa i SOURCES med en riktig webbläsare (Playwright) och jämför med förra körningen (watch.json).
3. Skriver ändringar till changes.json och lägger en post i flödet märkt "Behöver kontrolleras". Ändrar aldrig befintliga rader.
Källor som inte går att läsa (bot-kontroll, inloggning, annat fel) listas i changes.json under 'unreadable'. Då har inget kollats, och det står tydligt."""
import json, os, subprocess, sys, datetime
import status
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date.today().isoformat()
SV = ['jan','feb','mar','apr','maj','jun','jul','aug','sep','okt','nov','dec']
# key, vendor, url, JS-uttryck som returnerar text (rad per fynd)
SOURCES = [
 ('yealink-windows-lists', 'Yealink', 'https://support.yealink.com/', "[...document.querySelectorAll('a')].map(a=>a.innerText.trim()).filter(t=>/Matching List/.test(t)).join('\\n')"),
 ('yealink-eos', 'Yealink', 'https://support.yealink.com/categories/video-conferencing-product/01985e29c13c770bbc41c9e7fed61696', "(async()=>{await new Promise(r=>setTimeout(r,3000));const e=[...document.querySelectorAll('*')].find(x=>x.children.length==0&&x.innerText&&x.innerText.trim()==='EOS Product');e&&e.click();await new Promise(r=>setTimeout(r,2000));return [...document.querySelectorAll('a')].filter(a=>/\\/products\\//.test(a.href)).map(a=>a.innerText.trim().split('\\n')[0]).join('\\n')})()"),
 ('kramer-latest', 'Kramer', 'https://k.kramerav.com/support/downloads.asp', "document.body.innerText.split('\\n').filter(l=>/^\\d+\\/\\d+\\/\\d{4} /.test(l.trim())).join('\\n')"),
 ('qsys-designer', 'Q-SYS', 'https://help.qsys.com/Content/Q-Sys_Designer/QDS_Release_Notes.htm', "[...new Set(document.body.innerText.match(/\\b10\\.\\d+\\.\\d+\\b/g)||[])].slice(0,8).join('\\n')"),
 ('neat-releases', 'Neat', 'https://support.neat.no/c/software-updates/', "[...document.querySelectorAll('a')].map(a=>a.href).filter(h=>/neat-devices-version|neat-pulse-platform|neat-open/.test(h)).join('\\n')"),
 ('cisco-room-status', 'Cisco', 'https://www.cisco.com/c/en/us/support/collaboration-endpoints/spark-room-kit-series/series.html', "[...document.querySelectorAll('a')].filter(a=>/Room (Bar|Kit|USB|55|70|Pan)/.test(a.innerText)).map(a=>a.innerText.trim()+' '+[...a.parentElement.querySelectorAll('img')].map(i=>i.alt||i.title).join(',')).join('\\n')"),
 ('cisco-desk-board-status', 'Cisco', 'https://www.cisco.com/c/en/us/support/collaboration-endpoints/desktop-collaboration-experience-dx600-series/series.html', "[...document.querySelectorAll('a')].filter(a=>/^(Webex )?(Desk|DX)/.test(a.innerText.trim())).map(a=>a.innerText.trim()+' '+[...a.parentElement.querySelectorAll('img')].map(i=>i.alt||i.title).join(',')).join('\\n')"),
 ('logitech-rallybar', 'Logitech', 'https://hub.sync.logitech.com/rallybar/post/collabos-2-2-0-2-2-166-pDLzDkPODOppW3d', "document.querySelector('main').innerText.slice(0,200)"),
 ('poly-4x', 'Poly', 'https://h30434.www3.hp.com/t5/Poly-Video-Conferencing-Knowledge-Base/tkb-p/VideoKB', "[...document.querySelectorAll('a')].map(a=>a.innerText.trim()).filter(t=>/Software\\].*(G7500|Studio X)/.test(t)).slice(0,10).join('\\n')"),
]

def run(script):
    r = subprocess.run([sys.executable, os.path.join(root, 'scripts', script)], capture_output=True, text=True)
    print(script, 'rc=%d' % r.returncode, (r.stdout + r.stderr).strip()[-300:])

def read_all():
    from playwright.sync_api import sync_playwright
    out, bad = {}, {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for key, vendor, url, js in SOURCES:
            pg = b.new_page()
            try:
                resp = pg.goto(url, wait_until='networkidle', timeout=60000)
                pg.wait_for_timeout(2500)
                if resp and resp.status in (401, 403, 429): raise RuntimeError('HTTP %d (bot-kontroll eller blockering)' % resp.status)
                txt = pg.evaluate(js)
                if not txt or len(txt.strip()) < 10: raise RuntimeError('tomt svar')
                out[key] = txt.strip()
            except Exception as e:
                bad[key] = str(e)[:160]
            pg.close()
        b.close()
    return out, bad

def main():
    run('refresh_kev.py'); run('refresh_releases.py'); run('refresh_yealink.py'); run('refresh_newline.py')
    new, bad = read_all()
    wp = os.path.join(root, 'watch.json')
    old = json.load(open(wp, encoding='utf-8')) if os.path.exists(wp) else {}
    changes = []
    for key, vendor, url, js in SOURCES:
        if key not in new: continue
        if key in old and old[key] != new[key]:
            a, b = set(old[key].split('\n')), set(new[key].split('\n'))
            changes.append(dict(key=key, vendor=vendor, url=url, added=sorted(b - a)[:15], removed=sorted(a - b)[:15]))
        elif key not in old:
            changes.append(dict(key=key, vendor=vendor, url=url, first_run=True))
    old.update(new)
    json.dump(old, open(wp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(dict(date=TODAY, changes=changes, unreadable=bad), open(os.path.join(root, 'changes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    dp = os.path.join(root, 'data.json'); d = json.load(open(dp, encoding='utf-8'))
    # Ändringar på en källa är interna signaler. De sparas i changes.json och läggs inte in i firmwarehistoriken.
    d['updated'] = TODAY
    print('Konflikter firmwarelista/bulletin:', status.apply_conflicts(d))
    h = status.health(d, bad, SOURCES)
    print('Källhälsa:', ', '.join('%s %d' % (c, sum(1 for v in h.values() if v['status'] == c)) for c in ('green', 'yellow', 'red')))
    for k, v in h.items():
        print({'green': '🟢', 'yellow': '🟡', 'red': '🔴'}[v['status']], k, '-', v['reason'])
    json.dump(d, open(dp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    run('build_feed.py')
    print('Ändringar:', len(changes), '| Ej läsbara:', len(bad), list(bad))

if __name__ == '__main__':
    main()
