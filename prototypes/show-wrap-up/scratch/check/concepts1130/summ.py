import json, sys
n = sys.argv[1]
B = r'$VIBECUT_SHOW_ROOT'
L = json.load(open(rf'{B}\metadata\lyrics\{n}.json', encoding='utf-8'))
M = json.load(open(rf'{B}\metadata\song_map\{n}.json', encoding='utf-8'))
P = json.load(open(rf'{B}\_derived\check\director\{n}-plan.json', encoding='utf-8'))
print('TITLE', L.get('title'), 'dur', M.get('duration'), 'bpm', M.get('bpm'), 'bar', M.get('bar_s'))
print('--- LYRICS (screen/start/end/ok/text)')
for b in L['blocks']:
    for l in b['lines']:
        print(f"s{b.get('screen')} {l['start']:7.2f}-{l['end']:7.2f} {'ok' if l.get('ok') else '!!'} {l['text']}")
print('--- PHRASES')
for p in M['phrases']:
    print(f"{p['t0']:7.2f}-{p['t1']:7.2f} {p.get('section')} ch={p.get('chorus_guess')} e={p.get('energy_db')} v={p.get('vocal_share')} dance={p.get('crowd_dancing')}")
print('instrumental', M.get('instrumental'))
print('banter', M.get('banter'))
print('--- PLAN notes')
for k in ['music', 'voices', 'pacing', 'text_room', 'end', 'fade_out', 'zoom_limits']:
    print(k, ':', P.get(k))
for k in P:
    if k not in ('shots', 'sources') and k not in ['music', 'voices', 'pacing', 'text_room', 'end', 'fade_out', 'zoom_limits']:
        v = P[k]
        if isinstance(v, str) and len(v) > 60:
            print(k, ':', v[:600])
print('--- SHOTS')
for s in P['shots']:
    print(f"{s['start']:7.2f} {s['camera']:7s} {str(s.get('framing')):22s} {str(s.get('subject')):8s} {s.get('aspect')} {s.get('move')} | {str(s.get('note') or s.get('why') or '')[:90]}")
