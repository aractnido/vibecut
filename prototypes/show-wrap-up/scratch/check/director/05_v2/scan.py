import json
d=json.load(open('metadata/dynamics/05.json'))
L=json.load(open('_derived/overnight/lyrics_05_timing.json'))
p=json.load(open('_derived/check/director/05-plan.v1.json'))
bars=d['bars']; beats=d['beats']
def inline(t):
    for x in L:
        if x['t0']+0.03<t<x['t_end']-0.03: return x
for s in p['shots']:
    x=inline(s['start'])
    tx=[ (round(l['t0'],2),round(l['t_end'],2),l['show']) for l in L if l['t0']<s['end'] and l['t_end']>s['start']]
    print(s['i'],s['start'],round(s['dur'],2),s['camera'][:9],s['aspect'],s['subject'],s['section'],'INSIDE' if x else '', x and x['show'], len(tx))
print('bars',bars)
