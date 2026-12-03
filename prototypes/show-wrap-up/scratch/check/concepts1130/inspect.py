import json, sys
n = sys.argv[1]
B = r'$VIBECUT_SHOW_ROOT'
def peek(o, depth=0, maxd=3):
    pad = '  ' * depth
    if isinstance(o, dict):
        for k, v in list(o.items())[:25]:
            if isinstance(v, (dict, list)) and depth < maxd:
                print(f'{pad}{k}: {type(v).__name__}[{len(v)}]')
                peek(v, depth + 1, maxd)
            else:
                print(f'{pad}{k}: {str(v)[:120]}')
    elif isinstance(o, list):
        if o:
            print(f'{pad}[0] of {len(o)}:')
            peek(o[0], depth + 1, maxd)
for k in ['lyrics', 'song_map']:
    print('=====', k)
    peek(json.load(open(rf'{B}\metadata\{k}\{n}.json', encoding='utf-8')))
print('===== plan')
peek(json.load(open(rf'{B}\_derived\check\director\{n}-plan.json', encoding='utf-8')))
