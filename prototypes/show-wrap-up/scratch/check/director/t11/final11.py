import json, statistics
from PIL import Image, ImageDraw
OUT='$VIBECUT_SHOW_ROOT/_derived/check/director/'
sh=json.load(open(OUT+'t11/shots_raw.json'))
prev=None
warn=[]
for s in sh:
    s['cut_on']='bar line %.2f'%s['start']
    s['special']=[]
    s['needs']=[]
    s['start_frame']=round(s['start']*30); s['end_frame']=round(s['end']*30)
    if prev and prev['camera']==s['camera']:
        r=(prev['rect_end_px'][2]-prev['rect_end_px'][0])/(s['rect_start_px'][2]-s['rect_start_px'][0])
        r=max(r,1/r)
        if r<1.5 and prev['subject']==s['subject']: warn.append((prev['i'],s['i'],round(r,2)))
    prev=s
sh[-1]['special']=['fade_out']; sh[-1]['needs']=['fade_out']
sh[-1]['why']+=' Fade 224.4-226.0 (picture and sound).'
durs=[s['dur'] for s in sh]
role={'guitar':0,'keys':0,'drums':0,'bass':0}
for s in sh:
    for r in s['roles_visible']: role[r]+=s['dur']
sub={}
for s in sh: sub[s['subject']]=sub.get(s['subject'],0)+s['dur']
plan=dict(song='11',title="We're Not Gonna Take It",version='v1 director draft 2026-11-30',fps=30,n_shots=len(sh),
 median_shot_s=round(statistics.median(durs),2),mean_shot_s=round(statistics.mean(durs),2),end=226.0,fade_out=[224.4,226.0],
 sources={'GoPro1':"_derived/media/GoPro1/11-We're not gonna take it.mp4 (raw 3840x2160): file t = song, whole song 0-231.",
          'GoPro2':"_derived/media/GoPro2/11-We're not gonna take it.mp4 (raw 3840x2160): file t = song + 0.753."},
 rect_format="source pixels [x0,y0,x1,y1] in the RAW _derived/media files; zoom = 1440 / rect height; moves rect_start -> rect_end, constant log zoom, smootherstep centre travel.",
 zoom_limits='GoPro1 <= 1.54x, GoPro2 <= 3.16x (all shots inside).',
 grammar="hard plain cuts on bar lines (bars from song_map). Intro 4.2 s + bars 2-bar shots; verses 3-bar shots (4.8 s); chorus 2 bars; bridge 87.98-100.73 and solo 135.95-151.95 one-bar cuts; final chorus climax one-bar cuts to the peak bar 220.73; band wide pull on the last hit 225.51. Whole song is loud (intensity 0.8-1.0 from bar 10), so pace contrast comes from section structure, not dynamics.",
 music_end="Drums stem last hit 225.51 (-19 dB), gone by 227; vocal stem has a gap 225.25-226.25 and the talk (\"any Scorpion fans\") is audible from ~225.7. The fade is 1.6 s only so the last hit still lands.",
 seconds_per_role_visible={k:round(v,1) for k,v in role.items()},
 seconds_per_subject={k:round(v,1) for k,v in sub.items()},
 same_cam_same_subject_small_change=warn,
 shots=sh)
json.dump(plan,open(OUT+'11-plan.json','w'),indent=1)
with open(OUT+'11-plan.md','w',encoding='utf-8') as f:
    f.write("# 11 We're Not Gonna Take It: director plan v1\n\n%d shots, median %.2f s, mean %.2f s, fade_out 224.4-226.0.\nSeconds visible per role: %s\n\n| # | start | end | cam | subject | framing | zoom | move | section | int | why |\n|---|---|---|---|---|---|---|---|---|---|---|\n"%(len(sh),plan['median_shot_s'],plan['mean_shot_s'],plan['seconds_per_role_visible']))
    for s in sh:
        f.write("| %d | %.2f | %.2f | %s | %s | %s | %.2f->%.2f | %s | %s | %.2f | %s |\n"%(s['i'],s['start'],s['end'],s['camera'],s['subject'],s['framing'],s['zoom_start'],s['zoom_end'],s['move'],s['section'],s['intensity'],s['why'].replace('|','/')))
# contact
cols=6; rows=(len(sh)+cols-1)//cols
im=Image.new('RGB',(cols*320,rows*180))
for k,s in enumerate(sh):
    a=Image.open(OUT+'t11/fr/%d_m.jpg'%s['i']).resize((320,180)); d=ImageDraw.Draw(a)
    d.rectangle([0,0,200,12],fill='black'); d.text((3,1),'%d %s %.1f-%.1f %s'%(s['i'],s['subject'],s['start'],s['end'],s['camera'][-1]),fill='yellow')
    im.paste(a,((k%cols)*320,(k//cols)*180))
im.save(OUT+'11-contact.jpg',quality=82)
print(plan['n_shots'],plan['median_shot_s'],plan['mean_shot_s'],plan['seconds_per_role_visible'],warn)
