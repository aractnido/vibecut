import json, sys
R=r'$VIBECUT_SHOW_ROOT\_derived\check\director'
def edge(y):
    if y < 780: return 0
    if y < 990: return 1340
    if y < 1070: return 1245
    if y < 1460: return 1205
    return 1220 + (1490 - 1220) * (y - 1460) / 700
def need(r): return max(edge(y) for y in range(int(r[1]), int(r[3]) + 1, 5)) + 20
NOTE=' [tripod 2026-12-01: '
def load(n): return json.load(open(rf'{R}\{n}-plan.json',encoding='utf-8'))
def save(n,P): json.dump(P,open(rf'{R}\{n}-plan.json','w',encoding='utf-8'),indent=1,ensure_ascii=False)
def shift(s):
    a,b=s['rect_start_px'],s['rect_end_px']
    dx=max(0,need(a)-a[0],need(b)-b[0])
    s['rect_start_px']=[a[0]+dx,a[1],a[2]+dx,a[3]]; s['rect_end_px']=[b[0]+dx,b[1],b[2]+dx,b[3]]
    s['why']+=NOTE+f'moved right {dx} px to clear the Nikon tripod]'
def switch(s,cam,r0,r1,extra=None,src=None):
    s['camera']=cam; s['rect_start_px']=list(r0); s['rect_end_px']=list(r1)
    if extra: s.update(extra)
    s['why']+=NOTE+f'GoPro2 wide showed the Nikon tripod and the keys player sits against it, so no clean band wide right of the edge; switched to the {cam} band wide{(" (framing of shot "+str(src)+")") if src is not None else ""}]'
n=sys.argv[1]; P=load(n); S=P['shots']; ch=[]
if n=='22':
    s=S[4]; z=S[0]
    switch(s,'Nikon',z['rect_start_px'],z['rect_end_px'],dict(zoom_start=z['zoom_start'],zoom_end=z['zoom_end'],source_file=z['source_file'],file_t_start=round(s['start']+(z['file_t_start']-z['start']),3)),0); ch.append(4)
elif n=='20':
    W0=[838,381,3062,1632]; push=[999,471,2902,1542]; pull=[698,303,3202,1711]
    for s in S:
        if s['camera']!='GoPro2': continue
        if s['subject']=='guitar': shift(s); ch.append(s['i']); continue
        if s['i']==55: switch(s,'Nikon',S[0]['rect_start_px'],S[0]['rect_start_px'],None,0)
        else:
            e={'push':push,'pull':pull}.get(s['move'],W0)
            switch(s,'GoPro1',W0,e,None,23 if s['move']=='push' else 34 if s['move']=='pull' else 23)
        ch.append(s['i'])
elif n=='21':
    for s in S:
        if s['camera']!='GoPro2' or s['aspect']=='9:16': continue
        if s['subject']=='guitar': shift(s); ch.append(s['i']); continue
        prev,nxt=S[s['i']-1]['camera'],S[s['i']+1]['camera']
        if 'GoPro1' not in (prev,nxt):
            r0=[673,287,3342,1789]; r1={'push':[995,407,3240,1670],'pull':[673,287,3342,1789]}.get(s['move'],r0)
            if s['move']=='pull': r0=[995,407,3240,1670]
            switch(s,'GoPro1',r0,r1,None,0)
        else:
            switch(s,'Nikon',[0,44,3400,1956],[0,44,3400,1956],dict(move='hold'),1)
        ch.append(s['i'])
save(n,P); print(n,'changed',ch)
for i in ch: s=S[i]; print(i,s['start'],s['camera'],s['subject'],s['move'],s['rect_start_px'],s['rect_end_px'], S[i-1]['camera'],S[i+1]['camera'])
