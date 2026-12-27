#!/usr/bin/env python3
"""Contrôle toutes les éditions, puis régénère editions/index.json. Échoue sans rien écrire en cas d'erreur."""
import json,re,sys
from pathlib import Path
TOPICS={'Politique','Monde','Économie','Climat','Santé','Science','Technologie','Société','Culture'}
B=Path(__file__).resolve().parent;R=B/'editions';err=[];days=[]
REG=json.loads(re.search(r'const REGIONS=(\{.*?\});',(B/'index.html').read_text())[1])
def region(c):return 'Suisse' if c=='CH' else 'Monde entier' if c in('','*') else next((r for r,l in REG.items() if c in l.split()),'Asie et Océanie')
for f in sorted(R.glob('????-??-??.json'),reverse=True):
    try:d=json.loads(f.read_text())
    except ValueError as e:err.append(f'{f.name}: JSON invalide, {e}');continue
    E=lambda m:err.append(f'{f.name}: {m}')
    if d.get('date')!=f.stem:E('date différente du nom de fichier')
    items=d.get('items') or [];tones=[i.get('tone') for i in items]
    if not items or tones.count('pos')!=tones.count('neg') or len(items)!=2*tones.count('pos'):E(f'déséquilibre : {tones.count("pos")} pos, {tones.count("neg")} neg, {len(items)} titres')
    if len({i.get('url') for i in items})!=len(items):E('lien en double')
    for i in items:
        if i.get('topic') not in TOPICS:E(f"{str(i.get('title'))[:40]}: rubrique inconnue {i.get('topic')}")
        t=str(i.get('title'))[:40]
        for k in('topic','source','when','title','why','url','lieu','pays'):
            if not isinstance(i.get(k),str) or (k!='pays' and not i[k].strip()):E(f'{t}: champ {k} manquant')
        if not re.match(r'https://',str(i.get('url'))):E(f'{t}: lien non https')
        if not re.match(r'(1er|[1-9]|[12]\d|3[01]) (janv\.|févr\.|mars|avril|mai|juin|juil\.|août|sept\.|oct\.|nov\.|déc\.)$',str(i.get('when'))):E(f'{t}: date illisible « {i.get("when")} », attendu par exemple « 25 déc. »')
        g=i.get('geo')
        if g is None:
            if i.get('pays')!='*':E(f'{t}: geo manquant (réservé aux sujets mondiaux, pays "*")')
        elif not(isinstance(g,list) and len(g)==2 and all(type(x) in(int,float) for x in g) and abs(g[0])<=90 and abs(g[1])<=180):E(f'{t}: geo invalide')
    if f.stem>='2026-12-27': # égalité dans chaque région depuis cette édition
        n={}
        for i in items:n.setdefault(region(i.get('pays')),[]).append(i.get('tone'))
        for r,l in n.items():
            if l.count('pos')!=l.count('neg'):E(f'{r} : {l.count("pos")} pos, {l.count("neg")} neg, il en faut autant')
    days.append(f.stem)
if err:sys.exit('\n'.join(err))
(R/'index.json').write_text(json.dumps(days)+'\n');print(f'{len(days)} édition(s) valides, la plus récente : {days[0] if days else "aucune"}')
