import json,sys
p=json.load(open(sys.argv[1],encoding='utf-8'))
t0=float(sys.argv[2]) if len(sys.argv)>2 else 0; t1=float(sys.argv[3]) if len(sys.argv)>3 else 1e9
print({k:(v if len(str(v))<200 else str(v)[:200]) for k,v in p.items() if k!='shots'})
for s in p['shots']:
  if s['end']>=t0 and s['start']<=t1:
    print(s['i'], s['start'], s['end'], s['camera'], s.get('subject'), s.get('aspect'), s.get('framing'), s.get('rect_start_px'), s.get('rect_end_px'), s.get('move'), s.get('section'), s.get('intensity'), '|', s.get('why','')[:150])
