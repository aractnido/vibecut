import json,sys
L=json.load(open(rf"$VIBECUT_SHOW_ROOT\metadata\lyrics\{sys.argv[1]}.json",encoding='utf-8'))
t0=float(sys.argv[2]) if len(sys.argv)>2 else 0; t1=float(sys.argv[3]) if len(sys.argv)>3 else 1e9
for b in L['blocks']:
    for l in b['lines']:
        if t0<=l['start']<=t1: print(f"{l['start']:7.2f}-{l['end']:7.2f} {l['text']}")
