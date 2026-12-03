import json,sys
exec(open(r'$VIBECUT_SHOW_ROOT\setup\gopro2_tripod.py').read().split('songs =')[0].replace('if "--draw" in sys.argv','if False'))
n=sys.argv[1]
P=json.load(open(rf'$VIBECUT_SHOW_ROOT\_derived\check\director\{n}-plan.json',encoding='utf-8'));S=P['shots']
def bad(s):
    it=[]
    if s['camera']=='GoPro2': it+= [s['rect_start_px'],s['rect_end_px']]
    it+=[p['rect'] for p in (s.get('panels') or []) if p.get('camera')=='GoPro2']
    return any(not ok(r) for r in it)
def d(s): return f"{s['i']:3d} {s['start']:6.2f}-{s['end']:6.2f} {s['camera']:7s} {s['subject']:12s} {s['framing']:22s} {s['aspect']} {s['rect_start_px']} {s['rect_end_px']} {s['move']} int={s.get('intensity')} sec={s.get('section')}"
print('--- framings by camera/subject (non-GoPro2)')
seen={}
for s in S:
    if s['camera'] in ('Nikon','GoPro1'):
        seen.setdefault((s['camera'],s['subject'],s['framing'],s['aspect']),[]).append(s['i'])
for k,v in sorted(seen.items()): print(k,v)
print('--- flagged with neighbors')
for j,s in enumerate(S):
    if bad(s):
        print('  ',d(S[j-1]) if j else '')
        print('>>',d(s))
        if s.get('panels'): print('   panels',s['panels'])
        print('  ',d(S[j+1]) if j+1<len(S) else '')
