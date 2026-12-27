#!/usr/bin/env python3
"""Lit tous les flux, retire doublons et rubriques sans intérêt, imprime les titres récents.
Usage : python3 -I collecte.py [heures=36]"""
import sys,re,html,time,subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET
RTS='https://www.rts.ch/info/%s?format=rss/news'
T='https://partner-feeds.publishing.tamedia.ch/rss/'
SOURCES=[('RTS',RTS%s) for s in('','suisse','monde','economie','sciences-tech','sante','environnement',
  *('regions/'+x for x in('fribourg','valais','vaud','geneve','neuchatel','jura','berne','autres-cantons')))]+[
('Le Temps','https://www.letemps.ch/articles.rss'),('Heidi.news','https://www.heidi.news/articles.rss'),
('Tribune de Genève',T+'tdg/'),('24 heures',T+'24heures/'),
('Tribune de Genève',T+'tdg/geneve'),('24 heures',T+'24heures/vaud-regions'),('Berner Zeitung',T+'bernerzeitung/'),
('Tribune de Genève',T+'tdg/suisse'),('24 heures',T+'24heures/suisse'),('Le Temps','https://www.letemps.ch/suisse.rss'),
('RSI','https://www.rsi.ch/info/svizzera/?f=rss'),('Blick','https://www.blick.ch/fr/suisse/rss.xml'),
('RSI','https://www.rsi.ch/info/ticino-grigioni-e-insubria/?f=rss'),('Südostschweiz','https://www.suedostschweiz.ch/feed/graubuenden'),
('laRegione','https://media.laregione.ch/files/domains/laregione.ch/rss/rss_ticino.xml'),('Tio','https://media.tio.ch/files/domains/tio.ch/rss/rss_ticino.xml'),
('Watson','https://www.watson.ch/fr/api/1.0/rss/index.xml'),
('France 24','https://www.france24.com/fr/rss'),('France 24','https://www.france24.com/fr/%C3%A9co-tech/rss'),
('Euronews','https://fr.euronews.com/rss?format=mrss&level=theme&name=news'),
('RTBF','https://rss.rtbf.be/article/rss/highlight_rtbf_info.xml'),
('Radio-Canada','https://ici.radio-canada.ca/rss/4159'),('Radio-Canada','https://ici.radio-canada.ca/rss/4165'),
('Le Devoir','https://www.ledevoir.com/rss/manchettes.xml'),('ONU Info','https://news.un.org/feed/subscribe/fr/news/all/rss.xml'),
('Vert','https://vert.eco/feed'),('Futura','https://www.futura-sciences.com/rss/actualites.xml'),
('The Conversation','https://theconversation.com/fr/articles.atom'),
('BBC','https://feeds.bbci.co.uk/news/world/rss.xml'),('BBC','https://feeds.bbci.co.uk/news/science_and_environment/rss.xml'),
('BBC Afrique','https://feeds.bbci.co.uk/afrique/rss.xml'),('DW','https://rss.dw.com/xml/rss-en-all'),
('Al Jazeera','https://www.aljazeera.com/xml/rss/all.xml'),('Good News Network','https://www.goodnewsnetwork.org/feed/'),
('El País','https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada'),
('El País','https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/internacional/portada'),
('The Japan Times','https://www.japantimes.co.jp/feed'),
('AllAfrica','https://fr.allafrica.com/tools/headlines/rdf/latest/headlines.rdf'),
('AllAfrica','https://allafrica.com/tools/headlines/rdf/latest/headlines.rdf')]
LENT=re.compile(r'/regions/|/tdg/geneve|/vaud-regions|/ticino-grigioni|/feed/graubuenden') # pages régionales : 4 jours au lieu de 36 h, l'actualité locale est plus lente
SKIP=re.compile(r'/(escaparate|deportes|gente|television|estilo|sports?|football|tennis|people|horoscope|jeux|recettes?|gastronomie[^/]*|faits-divers|podcasts?|opinions?)/',re.I)
SKIPT=re.compile(r'\b(horoscope|mots croisés|sudoku|NBA|Ligue 1|Premier League|bons plans|soldes)\b',re.I)
def clean(s):return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',html.unescape(s or '')))).strip()
def when(s):
    for f in(parsedate_to_datetime,lambda x:datetime.fromisoformat(x.strip().replace('Z','+00:00'))):
        try:return f(s).timestamp()
        except Exception:pass
def read(src):
    n,u=src
    b=subprocess.run(['curl','-sL','--compressed','-m','15',u],capture_output=True).stdout.strip()
    if b'<!ENTITY' in b[:3000]:return n,u,None
    try:r=ET.fromstring(b)
    except Exception:return n,u,None
    out=[]
    for e in r.iter():
        if e.tag.split('}')[-1] not in('item','entry'):continue
        k={}
        for c in e:
            t=c.tag.split('}')[-1]
            if t=='link' and c.get('href') and c.get('rel','alternate')!='alternate':continue
            k.setdefault(t,(c.text or c.get('href') or '').strip())
        d=when(k.get('pubDate') or k.get('published') or k.get('updated') or k.get('date') or '')
        l=k.get('link','').split('?')[0].split('#')[0].replace('http://','https://')
        if d and l:out.append((d,n,clean(k.get('title')),l,clean(k.get('description') or k.get('summary'))))
    return n,u,out
def words(t):return {w for w in re.findall(r'\w{4,}',t.lower())}
def main():
    h=float(sys.argv[1]) if len(sys.argv)>1 else 36
    now=time.time();items=[];bad=[];lents=set()
    for n,u,o in ThreadPoolExecutor(12).map(read,SOURCES):
        if o is None:bad.append(f'{n} ({u})')
        else:
            items+=o
            if h>=24 and LENT.search(u):lents|={x[3] for x in o}
    total=len(items);kept=[];seen=set()
    for i in sorted(items,reverse=True):
        d,n,t,l,s=i
        if d<now-(max(h,96) if l in lents else h)*3600 or d>now+3600 or l in seen or SKIP.search(l) or SKIPT.search(t):continue
        seen.add(l);w=words(t)
        for k in kept:
            if len(w&k[1])>=3 and len(w&k[1])/max(1,min(len(w),len(k[1])))>=.6:k[2].add(n);break
        else:kept.append([i,w,{n}])
    print(f'# {total} articles lus, {len(kept)} sujets distincts sur {h:.0f} h. Flux en panne : {", ".join(bad) or "aucun"}')
    for (d,n,t,l,s),_,ns in kept:
        also=ns-{n}
        print(time.strftime('%d/%m',time.localtime(d)),n+(f' (+{", ".join(sorted(also))})' if also else ''),t,l,s[:420],sep=' | ')
if __name__=='__main__':main()
