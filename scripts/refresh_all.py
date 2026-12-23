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
 ('poly-4x', 'Poly', 'https://h30434.www3.hp.com/t5/Poly-Video-Conferencing-Knowledge-Base/tkb-p/VideoKB', "[...document.querySelectorAll('a')].map(a=>a.innerText.trim()).filter(t=>/Software\\].*(G7500|Studio X)/.test(t)).slice(0,10).join('\\n')"),
]

# Gemensamt för källorna nedan: vänta, läs sidans synliga text (även inuti shadow DOM) och behåll raderna som matchar.
def lines(rx, n=12, wait=8, sel=None):
    pick = ("[...document.querySelectorAll('%s')].map(e=>e.innerText.replace(/\\s+/g,' ').trim())" % sel) if sel else "t.split('\\n').map(l=>l.trim())"
    return ("(async()=>{await new Promise(r=>setTimeout(r,%d));"
            "const W=n=>{let s='';for(const e of n.querySelectorAll('*'))if(e.shadowRoot)s+=W(e.shadowRoot)+'\\n';return (n.body?n.body.innerText:[...n.children].map(c=>c.innerText||'').join('\\n'))+'\\n'+s};"
            "const t=W(document);return [...new Set(%s.filter(l=>%s.test(l)))].slice(0,%d).join('\\n')})()") % (wait * 1000, pick, rx, n)

OWL = 'https://support.owllabs.com/s/knowledge/'
SOURCES += [
 ('owl-meeting-owl-5', 'Owl Labs', OWL + 'meeting-owl-5-software-release-notes', lines(r'/^Version \d+\.\d+/', 4, 10)),
 ('owl-meeting-owl-5-pro', 'Owl Labs', OWL + 'meeting-owl-5-pro-software-release-notes', lines(r'/^Version \d+\.\d+/', 4, 10)),
 ('owl-bar', 'Owl Labs', OWL + 'owl-bar-software-release-notes', lines(r'/^Version \d+\.\d+/', 4, 10)),
 ('owl-meeting-owl-4-plus', 'Owl Labs', OWL + 'meeting-owl-4-plus-software-release-notes', lines(r'/^Version \d+\.\d+/', 4, 10)),
 ('owl-meeting-owl-3', 'Owl Labs', OWL + 'meeting-owl-3-software-release-notes', lines(r'/^Version \d+\.\d+/', 4, 10)),
 ('poly-security', 'Poly', 'https://support.hp.com/us-en/security-bulletins', lines(r'/Poly/i', 20, 12, 'tr')),
 ('zoom-security', 'Zoom', 'https://www.zoom.com/en/trust/security-bulletin/', lines(r'/ZSB-\d+/', 12, 6, 'tr')),
 ('zoom-controller', 'Zoom', 'https://developers.zoom.us/changelog/zoom-rooms-controller/', lines(r'/^Version \d+\.\d+\.\d+/', 4, 6)),
 ('pexip-security', 'Pexip', 'https://docs.pexip.com/admin/security_bulletins.htm', lines(r'/CVE-\d{4}-\d+/', 15, 3)),
 ('mividas-core', 'Mividas', 'https://docs.mividas.com/docs/release-notes/mividas-core-and-rooms/', lines(r'/\b20\d\d\.\d+\.\d+\b/', 5, 3)),
 ('mividas-portal', 'Mividas', 'https://docs.mividas.com/docs/release-notes/mividas-meeting-portal/', lines(r'/\b20\d\d\.\d+\.\d+\b/', 5, 3)),
 ('humly-release', 'Humly', 'https://support.humly.com/release-notes-2.5', lines(r'/\b2\.\d+\.\d+\b/', 12, 4)),
 ('axis-os', 'Axis', 'https://help.axis.com/en-us/axis-os-release-notes', lines(r'/^Release date/i', 4, 6)),
 ('sennheiser-cc', 'Sennheiser', 'https://docs.cloud.sennheiser.com/en-us/control-cockpit/release-notes.html', lines(r'/^Sennheiser Control Cockpit \d/', 3, 5)),
 ('bose-vb1', 'Bose Professional', 'https://boseprofessional.com/products/videobars/vb1/videobar-vb1', lines(r'/VB1 Firmware \d/', 3, 5)),
 ('bose-vbs', 'Bose Professional', 'https://www.boseprofessional.com/en-us/bose-videobar-vb-s', lines(r'/VB-S Firmware \d/', 3, 5)),
 ('qsys-security', 'Q-SYS', 'https://insights.acuitybrands.com/psirt', "(async()=>{await new Promise(r=>setTimeout(r,5000));return [...new Set([...document.querySelectorAll('a')].filter(a=>/\\/psirt\\//.test(a.href)&&/q-?sys|hardcoded-authorization/i.test(a.href+a.innerText)).map(a=>a.href.split('#')[0]))].sort().join('\\n')})()"),
 ('jabra-vbs40', 'Jabra', 'https://www.jabra.com/en-hk/support/release-notes/release-note-jabra-panacast-40-vbs', lines(r'/^\d+\.\d+\.\d+-\d+$/', 3, 6)),
 ('jabra-vbs50', 'Jabra', 'https://www.jabra.com/supportpages/jabra-panacast-50-video-bar-system', lines(r'/^(Version:? ?)?\d+\.\d+\.\d+/', 4, 6)),
 ('biamp-camera-controller', 'Biamp', 'https://support.biamp.com/Parl%C3%A9/Biamp_Camera_Controller_Software/Biamp_Camera_Controller_Release_Notes', lines(r'/^\d+\.\d+\.\d+$/', 3, 5)),
 ('teams-rooms-windows', 'Microsoft', 'https://learn.microsoft.com/en-us/microsoftteams/rooms/rooms-release-note', lines(r'/\b5\.\d+\.\d+\.\d+\b/', 5, 4)),
 ('crestron-xio', 'Crestron XiO Cloud', 'https://docs.crestron.com/en-us/8214/Content/Topics/Home.htm', lines(r'/version \d+\.\d+/i', 3, 5)),
]

# Lenovo ThinkSmart: sidans egen nedladdningslista (robots.txt tillåter /se/sv). Bara BIOS, firmware och Management Service.
LENOVO_JS = r"""(async()=>{const out=[];for(const p of ['thinksmart-bar','thinksmart-bar-180','thinksmart-core-gen-2-teams','thinksmart-core-device-basic','thinksmart-hub-3','thinksmart-hub-teams','thinksmart-one-microsoft-teams-rooms','thinksmart-tiny-kit']){const j=await fetch('/se/sv/api/v4/downloads/drivers?productId='+encodeURIComponent('smart/smart-collaboration/'+p)).then(r=>r.json());for(const x of (j.body?.DownloadItems||[])){if(!/bios (for|update)|^bios|firmware updater|management service/i.test(x.Title))continue;const f=(x.Files||[]).filter(f=>!/TXT|PDF|HTM/i.test(f.TypeString)).sort((a,b)=>b.Date.Unix-a.Date.Unix)[0];if(f)out.push(x.DocId+' | '+f.Version+' | '+new Date(f.Date.Unix).toISOString().slice(0,10)+' | '+x.Title.replace(/\s+/g,' ').slice(0,90))}await new Promise(r=>setTimeout(r,500))}return [...new Set(out)].sort().join('\n')})()"""
SOURCES += [('lenovo-thinksmart', 'Lenovo', 'https://smartsupport.lenovo.com/se/sv/products/smart/smart-collaboration/thinksmart-bar/downloads/driver-list', LENOVO_JS)]

# Logitech: sajtkartan listar alla CollabOS-inlägg, så nya versioner syns utan att adressen ändras.
LOGITECH_JS = r"""(async()=>{let out=[];for(const p of ['rallybar','rallybarmini','rallybarhuddle']){const x=await fetch('/'+p+'/sitemap.xml').then(r=>r.text());out=out.concat([...x.matchAll(/<loc>[^<]*\/post\/(collabos-\d[^<]*)<\/loc>(?:\s*<lastmod>([^<T]*))?/g)].map(m=>(m[2]||'')+' | '+p+' | '+m[1]))}return out.sort().slice(-12).join('\n')})()"""
# Cisco Control Hub och Pexip Service: nyhetssidorna, från den senaste rubriken och nedåt.
def section(start, size=1200, wait=8):
    return ("(async()=>{await new Promise(r=>setTimeout(r,%d));const t=document.body.innerText;const i=t.search(%s);"
            "return i<0?'':t.slice(i,i+%d).split('\\n').map(l=>l.trim()).filter(Boolean).join('\\n')})()") % (wait * 1000, start, size)
SOURCES += [
 ('logitech-collabos', 'Logitech', 'https://hub.sync.logitech.com/rallybar', LOGITECH_JS),
 ('axis-security', 'Axis', 'https://help.axis.com/en-us/security-advisories', lines(r'/^CVE-20(2[6-9])-\d+/', 150, 6, 'tr')),
 ('yealink-statements', 'Yealink', 'https://www.yealink.com/en/trust-center/resources', lines(r'/Security Statement|Security Bulletin|Vulnerability|^\d\d\/\d\d\/20\d\d$/', 24, 5)),
 ('barco-clickshare', 'Barco ClickShare', 'https://www.barco.com/en/support/software/R3306680', lines(r'/\b2\.\d+\.\d+(\.\d+)?\b/', 6, 8)),
 ('barco-security', 'Barco ClickShare', 'https://www.barco.com/en/support/knowledge-base/16242-clickshare-base-affected-by-php-vulnerabilities-cve-2026-109618-and-cve-2026-109619', lines(r'/CVE-20\d\d-\d+|hotfix v?\d/i', 10, 6)),
 ('cisco-controlhub', 'Cisco Control Hub', 'https://help.webex.com/en-us/article/u9dlxd/What%27s-new-in-Control-Hub', section(r'/(January|February|March|April|May|June|July|August|September|October|November|December) 20\d\d/')),
 ('pexip-service', 'Pexip Control Center', 'https://help.pexip.com/service/new.htm', section(r'/The changes below are already live/', 1500, 4)),
 ('aver-vb350', 'AVer', 'https://www.aver.com/Downloads/search?q=VB350', "(async()=>{await new Promise(r=>setTimeout(r,5000));const t=document.body.innerText;const i=t.indexOf('Software/Firmware');return i<0?'':t.slice(i,i+2500).split('\\n').map(l=>l.trim()).filter(l=>l&&l!=='Download').slice(0,40).join('\\n')})()"),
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
                resp = pg.goto(url, wait_until='domcontentloaded', timeout=60000)
                try: pg.wait_for_load_state('networkidle', timeout=20000)
                except Exception: pass  # vissa sidor tystnar aldrig; läs det som hunnit laddas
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
    json.dump(dict(date=TODAY, checked=len(SOURCES), changes=changes, unreadable=bad), open(os.path.join(root, 'changes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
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
