"""Bygger min-utrustning/index.html ur data.json, historiken och provenance.json. Anropas av build_pages.py.
Sparad utrustning ligger hos användaren och påverkas inte. Inga säkerhetsbedömningar."""
import json,re,html,os,collections as C
def build(root):
    R=os.path.join(root,''); H=os.path.join(os.path.dirname(os.path.abspath(__file__)),'utrustning','')
    def load(p): return json.load(open(p,encoding='utf-8'))
    J=lambda f:load(R+f)
    d=J('data.json'); rows={r['id']:r for r in d['rows']}; PROV=J('provenance.json')
    have={(p['m'],p['name']) for p in d['products']}
    d['products']+=[p for p in load(H+'kompletterande.json') if (p['m'],p['name']) not in have]
    L=[json.loads(l) for l in open(R+'history/log.jsonl',encoding='utf-8') if l.strip()]
    bad={l.get('ref') for l in L if l['type']=='correction'}
    IDS={(m,n):i for m,n,i in load(H+'ids.json')}; used=set(IDS.values())
    def new_id(m,n):
        def slug(s):
            s=s.lower().replace('+',' plus ')
            for a,b in (('å','a'),('ä','a'),('ö','o'),('é','e'),('/',' ')): s=s.replace(a,b)
            return re.sub(r'[^a-z0-9]+','-',s).strip('-')
        v,x=slug(m),slug(n); i=base=x if x==v or x.startswith(v+'-') else v+'-'+x; k=2
        while i in used: i='%s-%d'%(base,k); k+=1
        used.add(i); return i
    def anchors(s): return [[html.unescape(u),html.unescape(re.sub('<[^>]+>','',t))] for u,t in re.findall(r'<a href="([^"]+)">(.*?)</a>',s or '')]
    def plain(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<a .*?</a>|<[^>]+>','',s or ''))).strip()
    names=C.defaultdict(list)
    for p in d['products']: names[p['m']].append(p['name'])
    def mentions(text,m,n):
        if not text: return False
        for o in sorted(names[m],key=len,reverse=True):
            if o!=n and n in o: text=text.replace(o,' ')
        return bool(re.search(r'(?<![\w-])'+re.escape(n)+r'(?![\w+-])(?!\s?(?:Pro|Plus|Mini|G2|G3)\b)',text))
    def history(key):
        out=[]
        for l in L:
            if l.get('type')=='observation' and l.get('field')=='version' and l.get('key')==key and l['id'] not in bad:
                out.append({'v':l['value'],'pub':l.get('published_at'),'obs':(l.get('first_seen') or l['observed_at'])[:10],'u':l.get('source_url')})
        return sorted(out,key=lambda x:x['obs'],reverse=True)
    P=[]
    for p in d['products']:
        m,n=p['m'],p['name']; r=rows.get(p.get('stream'))
        own=bool(p.get('ver'))
        ver=p.get('ver') or (r or {}).get('ver') or ''
        if ver=='Ingen version hämtad ännu': ver=''
        e={'m':m,'n':n,'k':p.get('kind',''),'series':bool(r and not own),'ver':ver,
           'vn':'' if own else (r or {}).get('verNote',''),'date':p.get('date') if own else (r or {}).get('date',''),'dn':'' if own else (r or {}).get('dateNote',''),
           'src':anchors(p.get('src') if own else (r or {}).get('src')),'note':p.get('note',''),'conf':(p.get('conflict') or (r or {}).get('conflict') or {}).get('text','')}
        e['hist']=history(f'product|{m.lower()}|{n}|version')
        if not e['hist'] and r and not own:
            e['hist']=[h for h in (history(f"row|{m.lower()}|{r['id']}|version"))]
        e['fix']=[{'v':a['fixed'],'d':a['date'],'u':a['url']} for a in d['advisories'] if a['m']==m and a['product']==n]
        e['bul']=[{'t':b['title'],'d':b.get('date'),'happened':b.get('happened'),'aff':b.get('affects'),'act':b.get('action'),
                   'src':[[s['url'],s['label']] for s in b.get('sources',[])] or ([[b['url'],'Källa']] if b.get('url') else anchors(b.get('src')))}
                  for b in d['bulletins'] if b['m']==m and mentions(b.get('affects','')+' | '+b['title'],m,n)]
        e['sec']=[];e['other']=[]
        for s in d['security']:
            if s['m']!=m: continue
            det=s.get('detail') or {}
            item={'t':s['title'],'x':plain(s.get('html')),'act':s.get('action'),'ai':s.get('meaning_status')=='ai_generated','src':anchors(s.get('html'))}
            hit=mentions(' | '.join([s['title'],plain(s.get('html')),json.dumps(det,ensure_ascii=False)]),m,n)
            (e['sec'] if hit else e['other']).append(item if hit else {'t':item['t'],'src':item['src']})
        e['end']=[]
        for x in d['eol']:
            if x['m']==m and n in x['items']:
                e['end'].append({'d':'','what':d['eolStatus'].get(x['status'],x['status']),'who':n,'note':x.get('note',''),'src':anchors(x.get('src')) or ([[x['url'],'Källa']] if x.get('url') else [])})
        e['sum']=[s[1] for s in (r or {}).get('sum') or []] if r and not own else []
        e['rel']=[{'t':x['text'],'d':x['date'],'u':x['url']} for x in d['releases'] if x['m']==m and mentions(x['text'],m,n)][:6]
        e['id']=IDS.get((m,n)) or new_id(m,n)
        e['vl']=[]  # inga produktkopplingar publiceras i testversionen
        # när källan senast lästes: bara det som faktiskt är loggat, annars tomt
        e['man']=bool(p.get('read'))
        e['chk']=p.get('read') or max((v['fetched_date'] for v in PROV.values() if v['manufacturer']==m and v['product']==n and v['source_type']!='cisa_kev' and v.get('fetched_date')),default='')
        P.append(e)
    P.sort(key=lambda e:(e['m'].lower(),e['n'].lower()))
    strings=set()
    def walk(o):
        if isinstance(o,str): strings.add(o)
        elif isinstance(o,list): [walk(x) for x in o]
        elif isinstance(o,dict): [walk(x) for x in o.values()]
    walk(P)
    i18n={}
    for l in ('en','de','fr'):
        j=J('i18n/%s.json'%l); D={**j['data'],**j['ui']}
        D.update({plain(k):plain(v) for k,v in j['data'].items() if '<' in k and plain(k) not in D})
        i18n[l]={s:D[s] for s in sorted(strings) if s in D}
    ui=load(H+'texter.json')
    data=json.dumps({'p':P,'i18n':i18n,'upd':d['updated']},ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    page=open(H+'sida.html',encoding='utf-8').read().replace('__UI__',json.dumps(ui,ensure_ascii=False)).replace('__DATA__',data)
    os.makedirs(R+'min-utrustning',exist_ok=True)
    open(R+'min-utrustning/index.html','w',encoding='utf-8').write(page)
    print('Byggde Min utrustning: %d produkter, %d med datum för senaste läsning.'%(len(P),sum(1 for e in P if e['chk'])))

if __name__=='__main__':
    build(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
