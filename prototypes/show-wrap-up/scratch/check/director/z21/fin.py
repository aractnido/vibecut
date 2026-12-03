import json,statistics
R='$VIBECUT_SHOW_ROOT/'; Z=R+'_derived/check/director/z21/'
D=json.load(open(Z+'draft.json')); sh=D['shots']; role=D['role']
dyn=json.load(open(R+'metadata/dynamics/21.json'))
hits=[5.13,5.88,6.61,7.32]
notes={'hit':'cut on the stab at %s'}
for s in sh:
    d=s['end']-s['start']; q='quiet' if s['intensity']<0.35 else 'mid' if s['intensity']<0.65 else 'loud'
    why=f"{s['section']} intensity {s['intensity']} ({q}); {d:.1f} s on a bar line; subject {s['subject']} on {s['camera']}"
    if s['start'] in (5.13,5.88,6.61,7.32): why+='; intro stab hit, cut ON it'
    if s['start']<0.1: why='count-in/talk over the band wide, slow push; first Nikon frame is 4.785 so GoPro1 holds until the first stab 5.13'
    if s['move']!='hold': why+=f"; slow servo {s['move']} (<=0.03 log/s)"
    if s['aspect']=='9:16': why+='; vertical slice, different camera on both sides'
    if s['panels']: why+='; split of different cameras, each a different player'
    if s['camera']=='GoPro2' and s['framing']=='wide': why+='; band + BAND sign, anchored to the top'
    s['why']=why
sh[-1]['special']=['fade_out']; sh[-1]['why']+='; fade out 245.4-248.8, done before the talk (~249.0)'
for i,s in enumerate(sh):
    if s['start']==13.35 or abs(s['start']-dyn['bars'][8])<0.01: s['why']+='; chorus-riff downbeat, 0.78->1.0, fast cuts through the loud instrumental'
    if abs(s['start']-dyn['bars'][60])<0.01: s['why']+='; fill/hit at 91.37 (intensity .87), hard cut on it'
    if abs(s['start']-dyn['bars'][112])<0.01: s['why']+='; fill at 169.34'
    if abs(s['start']-dyn['bars'][48])<0.01: s['why']+='; fill at 73.38 (drummer)'
sh[0]['i']=0
plan=dict(song='21',title='Zombie',version='v1 director draft 2026-11-30',fps=29.97003,n_shots=len(sh),
 median_shot_s=round(statistics.median([s['end']-s['start'] for s in sh]),2),mean_shot_s=round(statistics.mean([s['end']-s['start'] for s in sh]),2),
 end=248.8,fade_out=[245.4,248.8],
 sources={'GoPro1':'_derived/media/GoPro1/21-Zombie.mp4 raw 3840x2160, file t = song t, whole song','GoPro2':'_derived/media/GoPro2/21-Zombie.mp4 raw, file t = song - 1.137; blockers (heads) in front of the stage move: only GoPro2 wides, tight guitar/bass slices kept short','Nikon':'_derived/media/Nikon/21-Zombie.mp4 raw 4K, file t = song - 4.785; used from 5.13. Blockers (people in front of the stage left) stay below the guitar crop by framing high'},
 rect_format='source pixels [x0,y0,x1,y1] in the RAW _derived/media files; zoom = 1440/rect height; 16:9 = 2560x1440; 9:16 vertical slice with fill blur; panels = N vertical panels (2560/N)x1440; moves rect_start->rect_end constant log zoom',
 music_end='mix drop at 253.54; vocal stem 250.04 is the "God bless you" talk (whisper 249.0), so the fade ends 248.8, cutting the last ~5 s of the solo/tail (final hits at 252.76-253.35 are not shown)',
 seconds_per_role_visible={k:round(v,1) for k,v in role.items()},
 roles_note='lead vocal = guitar (centre mic); drums only visible well on GoPro1 (hidden behind the guitarist on the Nikon); band wides count for all four; panels count per role',
 shots=sh)
json.dump(plan,open(R+'_derived/check/director/21-plan.json','w'),indent=1)
L=['# 21 Zombie, director plan v1','',f"{len(sh)} shots, median {plan['median_shot_s']} s, mean {plan['mean_shot_s']} s, fade 245.4-248.8",'','| i | start | end | camera | subject | framing | move | sec | int |','|---|---|---|---|---|---|---|---|---|']
for s in sh: L.append(f"| {s['i']} | {s['start']:.2f} | {s['end']:.2f} | {s['camera']} | {s['subject']} | {s['framing']} | {s['move']} | {s['section']} | {s['intensity']} |")
open(R+'_derived/check/director/21-plan.md','w').write('\n'.join(L))
