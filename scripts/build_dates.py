"""Sidan Support End Dates (svenska och engelska), byggd ur lifecycle.json.

Varje datum visas med sin egen typ: ett certifieringsslut är inte ett supportslut.
Poster utan https-källa eller känd typ utelämnas.
"""
import calendar
import datetime
import json
import os
import re

MONTHS = (['januari', 'februari', 'mars', 'april', 'maj', 'juni', 'juli', 'augusti', 'september', 'oktober', 'november', 'december'],
          ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'])

TYPES = {  # typ: (svenska, engelska, färg)
    'support-end': ('End of Support', 'End of Support', 'crit'),
    'security-end': ('Säkerhetsrättningar upphör', 'Security fixes end', 'crit'),
    'full-sw-end': ('Full programvarusupport upphör', 'Full software support ends', 'warn'),
    'cert-end': ('Certifiering upphör (inte support)', 'Certification ends (not support)', 'warn'),
    'cert-expiry': ('Rotcertifikat går ut', 'Root certificates expire', 'warn'),
    'feature-end': ('Funktion upphör', 'Feature ends', 'warn'),
    'service-end': ('Tjänst avvecklas', 'Service discontinued', 'warn'),
}

T = {
    'title': ('Supportkalender: Support End Dates för professionell AV | AVradar', 'Support calendar: Support End Dates for professional AV | AVradar'),
    'name': ('Supportkalender', 'Support calendar'),
    'upcoming': ('Kommande datum', 'Upcoming dates'),
    'months': ('Månader med datum', 'Months with dates'),
    'prevm': ('Föregående månad', 'Previous month'),
    'nextm': ('Nästa månad', 'Next month'),
    'noday': ('Dag ej angiven', 'No day given'),
    'none': ('Inga datum i AVradars lista den här månaden.', 'No dates in AVradar’s list this month.'),
    'pick': ('Tryck på en rad för mer information och källa.', 'Select a line for details and source.'),
    'desc': ('Datum när support, säkerhetsrättningar, certifiering eller funktioner upphör för AV- och mötesrumsutrustning, med källa hos tillverkaren.',
             'Dates when support, security fixes, certification or features end for AV and meeting room equipment, each with the manufacturer’s source.'),
    'lead': ('Viktiga datum för support, certifiering och funktioner inom professionell AV.', 'Key dates for support, certification and features in professional AV.'),
    'note': ('Listan är inte komplett. Den visar de datum AVradar har läst hos tillverkaren. Ett certifieringsslut betyder inte att supporten upphör, så läs vilken typ av datum det är.',
             'The list is not complete. It shows the dates AVradar has read at the manufacturer. The end of a certification does not mean that support ends, so check what kind of date it is.'),
    'passed': ('Passerade datum', 'Dates that have passed'),
    'means': ('Vad det betyder', 'What it means'),
    'source': ('Källa', 'Source'),
    'read': ('Källan läst %s', 'Source read %s'),
    'prev': ('Enligt källan var datumet tidigare %s.', 'According to the source, the date was previously %s.'),
    'link': ('Hela supportkalendern', 'The full support calendar'),
}


def t(B, key):
    return T[key][1 if B.LANG == 'en' else 0]


def items(B):
    try:
        data = json.load(open(os.path.join(B.root, 'lifecycle.json'), encoding='utf-8'))['items']
    except (OSError, ValueError, KeyError):
        return []
    ok = [x for x in data if x.get('type') in TYPES and x.get('date') and x.get('product') and x.get('what')
          and str(x.get('source', {}).get('url', '')).startswith('https://')]
    return sorted(ok, key=lambda x: (last_day(x['date']), x['m'], x['product']))


def last_day(s):
    p = [int(v) for v in s.split('-')]
    return datetime.date(p[0], p[1], p[2] if len(p) > 2 else calendar.monthrange(p[0], p[1])[1])


def nice(B, s):
    """Anger källan bara månaden visas bara månaden."""
    p = s.split('-')
    m = MONTHS[1 if B.LANG == 'en' else 0][int(p[1]) - 1]
    return '%d %s %s' % (int(p[2]), m, p[0]) if len(p) > 2 else '%s %s' % (m if B.LANG == 'en' else m.capitalize(), p[0])


def entry(B, x):
    esc, tr = B.esc, B.tr
    kind = TYPES[x['type']]
    product = tr(x['product'])
    name = product if product.startswith(x['m']) else '%s %s' % (x['m'], product)
    o = ['<li data-d="%s" data-m="%s"><span class="small">%s</span><b>%s</b><span><span class="chip vq %s">%s</span></span><span>%s</span>' % (
        esc(x['date']), esc(x['m']), esc(nice(B, x['date'])), esc(name), kind[2], esc(kind[1 if B.LANG == 'en' else 0]), esc(tr(x['what'])))]
    if x.get('meaning'):
        o.append('<span class="small"><b>%s:</b> %s</span>' % (esc(t(B, 'means')), esc(tr(x['meaning']))))
    if x.get('previous_per_source'):
        o.append('<span class="small">%s</span>' % esc(t(B, 'prev') % nice(B, x['previous_per_source'])))
    read = (' · ' + t(B, 'read') % B.sd(x['read'])) if x.get('read') else ''
    o.append('<span class="small">%s: <a href="%s" rel="noopener">%s</a>%s</span></li>' % (
        esc(t(B, 'source')), esc(x['source']['url']), esc(tr(x['source']['label'])), esc(read)))
    return ''.join(o)


def vendor_section(B, k):
    mine = [x for x in items(B) if x['m'] == k]
    if not mine:
        return ''
    href = '../../../support-end-dates/en/' if B.LANG == 'en' else '../../support-end-dates/'
    return '<section id="slutdatum"><h2>%s</h2><div class="card"><ul class="plain">%s</ul><p class="small"><a href="%s">%s</a></p></div></section>' % (
        B.esc(t(B, 'name')), ''.join(entry(B, x) for x in mine), href, B.esc(t(B, 'link')))


CSS = """<style>
#kal[hidden]{display:none}
.mnav{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:10px}
.mnav b{font-family:var(--font-display);font-size:22px}
.mnav button,.mj button,.mg button{font:inherit;color:var(--ink);background:var(--surface);border:1px solid var(--line);cursor:pointer}
.mnav button{width:40px;height:40px;border-radius:50%%;font-size:18px}
.mg{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:4px;text-align:center}
.mg .wd{font-size:12px;font-weight:700;color:var(--muted);padding-block:4px}
.mg button,.mg .d{min-height:48px;min-width:0;border-radius:8px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;line-height:1.15;padding:3px}
.mg .d{color:var(--muted)}
.mg button{background:var(--warn-soft);border-color:var(--warn);font-weight:700}
.mg button.red{background:var(--crit-soft);border-color:var(--crit)}
.mg .who{font-size:12px;font-weight:600;max-width:100%%;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.mg .dot,.ml .dot{width:8px;height:8px;border-radius:50%%;background:var(--warn);flex:none}
.mg .red .dot,.ml .red .dot{background:var(--crit)}
.mg .dot{display:none}
.mg .today{outline:2px solid var(--ink);outline-offset:-2px}
@media (max-width:620px){.mg button,.mg .d{min-height:38px}.mg .who{display:none}.mg .dot{display:block}}
.ml{margin-top:12px;border-top:1px solid var(--line)}
.ml details{border:0;border-bottom:1px solid var(--line);border-radius:0;margin:0;padding:0;background:none}
.ml summary{color:var(--ink);font-weight:400;font-size:15px;margin:0;display:flex;align-items:baseline;gap:8px;padding:10px 0;cursor:pointer;list-style:none}
.ml summary::-webkit-details-marker{display:none}
.ml summary::after{content:'+';margin-left:auto;color:var(--muted);font-size:18px}
.ml details[open] summary::after{content:'−'}
.ml summary .dot{align-self:center}
.ml summary b{white-space:nowrap}
.ml summary .txt{min-width:0}
.ml summary small{display:block;color:var(--muted)}
.ml ul{margin:0 0 10px}
.mj{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}
.mj button{border-radius:999px;padding:5px 11px;font-size:13px}
.mj button[aria-pressed=true]{border-color:var(--accent);background:var(--accent-soft);color:var(--accent-ink);font-weight:700}
.mnav button:focus-visible,.mj button:focus-visible,.mg button:focus-visible,.ml summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
</style>"""

JS = """<script>
(function(){
var C=%s,box=document.getElementById('kal'),ev={};
document.querySelectorAll('.datelist li[data-d]').forEach(function(li){var d=li.getAttribute('data-d');(ev[d.slice(0,7)]=ev[d.slice(0,7)]||[]).push({d:d,li:li})});
var months=Object.keys(ev).sort();if(!months.length)return;
function two(n){return (n<10?'0':'')+n}
var now=new Date(),today=now.getFullYear()+'-'+two(now.getMonth()+1)+'-'+two(now.getDate());
var cur=months.filter(function(m){return ev[m].some(function(e){return (e.d.length>7?e.d:e.d+'-31')>=today})})[0]||months[months.length-1];
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e}
function label(m){var s=C.months[+m.slice(5)-1]+' '+m.slice(0,4);return s.charAt(0).toUpperCase()+s.slice(1)}
function btn(text,fn,aria){var b=el('button','',text);b.type='button';b.onclick=fn;if(aria)b.setAttribute('aria-label',aria);return b}
function step(n){var y=+cur.slice(0,4),m=+cur.slice(5)-1+n;go(y+Math.floor(m/12)+'-'+two((m%%12+12)%%12+1))}
function go(m){cur=m;draw()}
function open(n){var r=box.querySelectorAll('details[data-day="'+n+'"]');r.forEach(function(d){d.open=true});if(r[0]){r[0].querySelector('summary').focus();r[0].scrollIntoView({block:'nearest'})}}
function draw(){
  var a=document.activeElement,key=a&&box.contains(a)?a.getAttribute('data-k'):null;
  var y=+cur.slice(0,4),m=+cur.slice(5)-1,list=ev[cur]||[];
  var days={};list.forEach(function(e){if(e.d.length>7){var n=+e.d.slice(8);(days[n]=days[n]||[]).push(e)}});
  box.textContent='';
  var nav=el('div','mnav'),p=btn('‹',function(){step(-1)},C.prev),x=btn('›',function(){step(1)},C.next);p.setAttribute('data-k','p');x.setAttribute('data-k','n');
  var h=el('b','',label(cur));h.setAttribute('aria-live','polite');nav.appendChild(p);nav.appendChild(h);nav.appendChild(x);box.appendChild(nav);
  var g=el('div','mg');C.days.forEach(function(d){g.appendChild(el('span','wd',d))});
  var lead=(new Date(y,m,1).getDay()+6)%%7,len=new Date(y,m+1,0).getDate();
  for(var i=0;i<lead;i++)g.appendChild(el('span'));
  for(var n=1;n<=len;n++){(function(n){
    var c;if(days[n]){
      var who=[],red=false;days[n].forEach(function(e){var w=e.li.getAttribute('data-m');if(who.indexOf(w)<0)who.push(w);if(e.li.querySelector('.chip.crit'))red=true});
      c=btn('',function(){open(n)},n+' '+label(cur)+': '+days[n].map(function(e){return e.li.querySelector('b').textContent+', '+e.li.querySelector('.chip').textContent}).join('. '));
      c.appendChild(el('span','',String(n)));c.appendChild(el('span','who',who[0]+(days[n].length>1?' +'+(days[n].length-1):'')));c.appendChild(el('span','dot'));
      if(red)c.className='red';c.setAttribute('data-k','d'+n)}
    else c=el('span','d',String(n));
    if(cur+'-'+two(n)===today)c.className+=' today';
    g.appendChild(c)})(n)}
  box.appendChild(g);
  var info=el('div','ml');info.setAttribute('aria-live','polite');
  list.slice().sort(function(a,b){return (a.d.length>7?+a.d.slice(8):99)-(b.d.length>7?+b.d.slice(8):99)}).forEach(function(e){
    var chip=e.li.querySelector('.chip'),row=el('details',chip.className.indexOf('crit')>=0?'red':'');
    var day=e.d.length>7?+e.d.slice(8):0;if(day)row.setAttribute('data-day',day);
    var sum=el('summary');sum.appendChild(el('span','dot'));
    sum.appendChild(el('b','',day?day+' '+C.months[+e.d.slice(5,7)-1].slice(0,3):C.noday));
    var tx=el('span','txt',e.li.querySelector('b').textContent);tx.appendChild(el('small','',chip.textContent));sum.appendChild(tx);row.appendChild(sum);
    var u=el('ul','plain');u.appendChild(e.li.cloneNode(true));row.appendChild(u);info.appendChild(row)});
  if(!list.length)info.appendChild(el('p','small',C.none));else info.appendChild(el('p','small',C.pick));
  box.appendChild(info);
  var j=el('div','mj');j.setAttribute('role','group');j.setAttribute('aria-label',C.jump);
  months.forEach(function(mm){var b=btn(label(mm),function(){go(mm)});b.setAttribute('aria-pressed',mm===cur);b.setAttribute('data-k',mm);j.appendChild(b)});
  box.appendChild(j);
  if(key){var f=box.querySelector('[data-k="'+key+'"]');if(f)f.focus()}
}
box.hidden=false;draw();
})();
</script>"""

WEEKDAYS = (['Mån', 'Tis', 'Ons', 'Tor', 'Fre', 'Lör', 'Sön'], ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'])


def calendar_html(B):
    """Tom ruta som fylls i webbläsaren ur listan längre ned, så att det bara finns en källa."""
    i = 1 if B.LANG == 'en' else 0
    cfg = {'months': MONTHS[i], 'days': WEEKDAYS[i], 'prev': t(B, 'prevm'), 'next': t(B, 'nextm'),
           'noday': t(B, 'noday'), 'none': t(B, 'none'), 'pick': t(B, 'pick'), 'jump': t(B, 'months')}
    return CSS.replace('%%', '%'), '<section class="card" id="kal" hidden></section>', JS % json.dumps(cfg, ensure_ascii=False)


def start_count(B, n):
    """Antalet kommande datum i startsidans ruta."""
    f = os.path.join(B.root, 'index.html')
    s = open(f, encoding='utf-8').read()
    new = re.sub(r'(<!--SSR:cal-->).*?(<!--/SSR:cal-->)', lambda m: m.group(1) + str(n) + m.group(2), s)
    if new != s:
        open(f, 'w', encoding='utf-8').write(new)


def build(B):
    rows = items(B)
    if not rows:
        return []
    en = B.LANG == 'en'
    path = 'support-end-dates/en/' if en else 'support-end-dates/'
    depth = 2 if en else 1
    rel = '../' * depth
    today = datetime.date.fromisoformat(B.UPD)
    ld = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': t(B, 'name'), 'url': B.BASE + path}
    o = [B.head(t(B, 'title'), t(B, 'desc'), path, None, ld, depth=depth, up=rel + ('leverantor/en/' if en else 'leverantor/'),
                alt=('support-end-dates/', 'support-end-dates/en/'), css=rel + 'leverantor/sida.css')]
    o.append('<p class="crumbs"><a href="%s">AVradar</a> / %s</p><section><h1>%s</h1><p class="lead">%s</p><p class="small">%s</p></section>' % (
        rel, B.esc(t(B, 'name')), B.esc(t(B, 'name')), B.esc(t(B, 'lead')), B.esc(t(B, 'note'))))
    style, box, script = calendar_html(B)
    o.append(style + box)
    o.append('<h2>%s</h2>' % B.esc(t(B, 'upcoming')))
    ahead = [x for x in rows if last_day(x['date']) >= today]
    for year in sorted({x['date'][:4] for x in ahead}):
        o.append('<section><h3>%s</h3><div class="card"><ul class="plain datelist">%s</ul></div></section>' % (year, ''.join(entry(B, x) for x in ahead if x['date'][:4] == year)))
    past = [x for x in rows if last_day(x['date']) < today]
    if past:
        o.append('<section><h2>%s</h2><div class="card"><ul class="plain datelist">%s</ul></div></section>' % (B.esc(t(B, 'passed')), ''.join(entry(B, x) for x in reversed(past))))
    o.append(script)
    o.append(B.foot())
    d = os.path.join(B.root, *path.strip('/').split('/'))
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(''.join(o))
    if not en:
        start_count(B, len(ahead))
    return [path]
