import json, sys
sys.path.insert(0,r'$VIBECUT_SHOW_ROOT\_derived\check\director\12_frames')
import build
from PIL import Image, ImageDraw
sh=build.mk()
OUT=r'$VIBECUT_SHOW_ROOT\_derived\check\director'
roles={'guitar':0,'keys':0,'drums':0,'bass':0}; subj={'guitar':0,'keys':0,'drums':0,'bass':0,'crowd':0,'band':0}
for x in sh:
    for r in x['roles_visible']: roles[r]+=x['dur']
    for k in subj:
        if x['subject']==k or (k!='band' and k in x['subject'].replace('+',' ').split() ): subj[k]+=x['dur']
d=sorted(x['dur'] for x in sh)
plan=dict(song='12',title='Rock You Like A Hurricane',version='v1 director draft 2026-11-30',fps=30,n_shots=len(sh),
 median_shot_s=round(d[len(d)//2],2),mean_shot_s=round(sum(d)/len(d),2),end=build.END,fade_out=build.FADE,
 sources={'GoPro1':'_derived/media/GoPro1/12-Rock you like a Hurricane.mp4 (raw 3840x2160): file t = song, whole song.',
  'GoPro2':'_derived/media/GoPro2/12-Rock you like a Hurricane.mp4 (raw): file t = song - 0.251; crowd/blockers move, used behind-the-crowd band shots at 2-2.4x and dancers on the right.',
  'Nikon':'_derived/media/Nikon/12-Rock you like a Hurricane.mp4 (raw 3840x2160): file t = song - 37.439; runs song 37.44-263.49. All shots from 37.48 on that are sung lines are Nikon 16:9 except short GoPro1/GoPro2 variety shots.'},
 rect_format='source pixels [x0,y0,x1,y1] in the RAW _derived/media files. zoom = 1440 / rect height. 16:9 = 2560x1440; 9:16 = 810x1440 slice with blurred fill. Moves: rect_start -> rect_end, constant log zoom (<=0.045 log/s), smootherstep.',
 zoom_limits='GoPro1 <= 1.54, GoPro2 <= 3.16, Nikon <= 2.0 (one brief 3.0x drummer shot #%d, 1.9 s)'%[x['i'] for x in sh if x['framing']=='NDt'][0],
 seconds_per_role_visible={k:round(v,1) for k,v in roles.items()},
 seconds_per_role_as_subject={k:round(v,1) for k,v in subj.items()},
 roles_note='keys = the woman at the centre mic (vocalist; she plays no keys in this song). Lead voice assumed guitar (centre-left mic), keys/vocal and bass also have mics.',
 fade_note='Band ends with the mix hit 259.25; crowd chant 259.5-261.4; last sung "Here I am" 262.0; the mix is <-13 dB after 262.95 (applause/talk 263-270). Fade 262.3-265.8 (Nikon ends 263.49, GoPro1 covers the last shot).',
 text_room='Nikon frames keep the stage in the upper two thirds; the floor/crowd heads are the lower third. Lyric version places words on the Nikon plane.',
 shots=sh)
json.dump(plan,open(OUT+r'\12-plan.json','w'),indent=1)
L=['# 12 Rock You Like A Hurricane - director plan v1','',f"{len(sh)} shots, median {plan['median_shot_s']} s, mean {plan['mean_shot_s']} s, fade_out {build.FADE}",'',
 '| # | time | cam | framing | move | sec | int | why |','|---|---|---|---|---|---|---|---|']
for x in sh:
    L.append(f"| {x['i']} | {x['start']:.2f}-{x['end']:.2f} | {x['camera']} | {x['framing']} {x['zoom_start']}x | {x['move']} | {x['section']} | {x['intensity']} | {x['why']} |")
L+=['','Seconds per role (visible): '+json.dumps(plan['seconds_per_role_visible']),'As subject: '+json.dumps(plan['seconds_per_role_as_subject'])]
open(OUT+r'\12-plan.md','w',encoding='utf-8').write('\n'.join(L))
# contact
W,H=240,135;cols=8
rows=(len(sh)+cols-1)//cols
M=Image.new('RGB',(cols*W,rows*H));dr=ImageDraw.Draw(M)
for k,x in enumerate(sh):
    try: im=Image.open(OUT+r'\12_frames\t\%03d.jpg'%x['i'])
    except Exception: continue
    im.thumbnail((W,H)); ox=(k%cols)*W; oy=(k//cols)*H
    M.paste(im,(ox+(W-im.width)//2,oy))
    dr.rectangle([ox,oy,ox+112,oy+12],fill=(0,0,0)); dr.text((ox+2,oy+1),f"#{x['i']} {x['start']:.1f}",fill=(255,255,0))
M.save(OUT+r'\12-contact.jpg',quality=85)
print(plan['seconds_per_role_visible'],plan['seconds_per_role_as_subject'])
