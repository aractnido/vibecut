import json,sys
n=sys.argv[1]; P=json.load(open(rf"$VIBECUT_SHOW_ROOT\_derived\check\director\{n}-plan.json",encoding="utf-8"))
print({k:(v if len(json.dumps(v))<200 else '...') for k,v in P.items() if k!='shots'})
t0=float(sys.argv[2]) if len(sys.argv)>2 else 0; t1=float(sys.argv[3]) if len(sys.argv)>3 else 1e9
tot={}
for s in P['shots']:
    tot[s['camera']]=tot.get(s['camera'],0)+s['end']-s['start']
    if s['end']<t0 or s['start']>t1: continue
    print(f"{s['i']:3d} {s['start']:7.2f}-{s['end']:7.2f} {s['camera']:7s} {s.get('subject','')[:12]:12s} {s.get('aspect','16:9'):5s} {s.get('section','')[:14]:14s} {(s.get('intensity') or 0):.2f} {s.get('rect_start_px')} {s.get('rect_end_px')} {'P' if s.get('panels') else ''} | {s.get('why','')[:90]}")
print({k:round(v,1) for k,v in tot.items()})
