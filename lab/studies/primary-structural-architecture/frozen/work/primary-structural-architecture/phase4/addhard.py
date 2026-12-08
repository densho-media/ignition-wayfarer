import json,sys
p,src,tag=sys.argv[1],sys.argv[2],sys.argv[3]
c=json.load(open(p)); h=json.load(open(src)); c['hardening']=h['hardening']
for g,s in h['sections'].items():
    if g.startswith('hard:') or g.endswith('-hp'): c['sections'][g]=s
c['tag']=tag; json.dump(c,open(f'results/p3_closure/{tag}.json','w'),indent=1)
