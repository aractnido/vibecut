import json, sys
from PIL import Image, ImageDraw, ImageFont
P=json.load(open(r"$VIBECUT_SHOW_ROOT\_derived\check\director\07-plan.json"))
F=ImageFont.truetype("arial.ttf",16)
X0,X1,Y0,Y1=1300,2700,900,1450
w=700; h=int(w*(Y1-Y0)/(X1-X0))
rows=[]
for s in P["shots"]:
    cams=[s["camera"]] if not s["panels"] else [p["camera"] for p in s["panels"]]
    if "GoPro2" in cams: rows.append(s)
a,b=int(sys.argv[1]),int(sys.argv[2]); rows=rows[a:b]
S=Image.new("RGB",(2*w,len(rows)*(h+20)),"black"); d=ImageDraw.Draw(S)
for k,s in enumerate(rows):
    for j,t in enumerate([s["start"]+0.1,s["end"]-0.1]):
        n=min(457,int(round(t*2)))
        im=Image.open(f"f2/{n:04d}.jpg").crop((X0//2,Y0//2,X1//2,Y1//2)).resize((w,h))
        dd=ImageDraw.Draw(im)
        for gx in range(1400,2700,100):
            X=int((gx-X0)*w/(X1-X0)); dd.line([(X,0),(X,8)],fill="cyan"); dd.text((X-14,9),str(gx//100),fill="cyan",font=F)
        rects=[s["rect_start_px"]] if not s["panels"] else [p["rect"] for p in s["panels"] if p["camera"]=="GoPro2"]
        for r in rects:
            dd.rectangle([ (r[0]-X0)*w/(X1-X0),(r[1]-Y0)*h/(Y1-Y0),(r[2]-X0)*w/(X1-X0),(r[3]-Y0)*h/(Y1-Y0)],outline="yellow",width=2)
        S.paste(im,(j*w,k*(h+20)+20))
    d.text((4,k*(h+20)+2),f"{s['i']} {s['start']:.2f}-{s['end']:.2f} {s['subject']} {s['framing']}",fill="yellow",font=F)
S.save(f"g2grid_{a}.jpg",quality=85)
print(len(rows))
