import json
d=json.load(open('boxes.json'))
def g1(s):
    r={}
    for b in s['boxes']:
        x0,y0,x1,y1,c=b; cx=(x0+x1)/2; h=y1-y0
        if x0>2450 and h>850 and 'bass' not in r: r['bass']=b
        elif 1550<cx<2180 and 1100<y0<1350 and h>550 and 'guitar' not in r: r['guitar']=b
        elif 2180<=cx<2650 and 1100<y0<1350 and h>550 and 'keys' not in r: r['keys']=b
        elif 2650<cx<3150 and 1050<y0<1250 and h<800 and 'drums' not in r: r['drums']=b
    return r
def g2(s):
    st=[];bl=[]
    for b in s['boxes']:
        x0,y0,x1,y1,c=b; h=y1-y0
        if 960<y0<1100 and 230<h<480 and 1300<x0<2600: st.append([int(x0),int(y0),int(x1),int(y1)])
        if 1090<y0<1250 and h>600 and 1300<x1 and x0<2700: bl.append([int(x0),int(y0),int(x1),int(y1)])
    return sorted(st),bl
import sys
for i in range(0,len(d['GoPro1']),2):
    s=d['GoPro1'][i]; r=g1(s)
    line=f"{s['t']:6.1f} G1 "+' '.join(f"{k[0]}:{int(v[0])}-{int(v[2])}" for k,v in sorted(r.items()))
    if i < len(d['GoPro2']):
        st,bl=g2(d['GoPro2'][i]); line+=" | G2 st:"+str([(a[0],a[2]) for a in st])+" bl:"+str([(a[0],a[1],a[2]) for a in bl])
    print(line)
