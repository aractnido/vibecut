import subprocess, sys
from PIL import Image, ImageDraw, ImageFont
src = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine\07-Talk Dirty To Me.lyrics.mp4"; O = r"$VIBECUT_SHOW_ROOT\_derived\check\own\07"
T = [(6.2,"phone rings"),(8.36,"picked up"),(22.75,"row 1 first word"),(24.4,"row 1 glint"),(25.5,"row 2 first"),(27.5,"row 2 strike"),(34.3,"row 4 first (after the cut)"),(36.0,"row 4 double"),
 (51.0,"row 8 first + clock"),(51.7,"row 8"),(53.5,"row 9 first"),(54.6,"row 9"),(58.0,"row 10 first + calendar"),(59.8,"row 10 date circled"),(66.0,"row 12 first + keypad"),(66.5,"row 12 key pressed"),
 (71.0,"row 14 first, sign"),(71.6,"row 14"),(74.1,"row 15 first, car"),(75.2,"row 15 car brakes"),(76.7,"row 16 first"),(77.6,"row 16 bush"),(82.7,"row 18 first"),(83.9,"row 18 stairs"),
 (85.5,"row 19 first, bolt"),(87.3,"row 19 door"),(90.0,"row 21 first"),(91.2,"row 21 hook on cord"),(95.2,"row 23 first, dial"),(96.9,"row 23 ring"),(98.7,"row 24 first"),(100.4,"row 24 ring"),
 (106.1,"row 26 first"),(107.6,"row 26 handset"),(114.5,"row 28 first"),(115.1,"row 28"),(119.4,"row 30 first, sign"),(120.5,"row 30"),(122.9,"row 31 car"),(123.7,"row 31"),
 (125.2,"row 32 first"),(126.1,"row 32 bush"),(138.6,"row 37 first"),(139.7,"row 37 hook"),(141.7,"hand-off to guitar"),(144.5,"off the hook"),(149.0,"off the hook"),(152.5,"off the hook"),
 (167.45,"drum pad"),(170.05,"drum pad (4:3)"),(172.42,"drum pad"),(174.85,"row 39 first, sign"),(175.4,"row 39"),(177.5,"row 40 car"),(178.4,"row 40"),(179.85,"row 41 first"),
 (180.9,"row 41 bush"),(186.1,"row 43 first"),(187.6,"row 43 stairs"),(189.05,"row 44 first, bolt"),(190.6,"row 44 door"),(199.3,"row 48 first"),(200.5,"row 48 hook"),(205.9,"row 50 first"),
 (206.6,"row 50 hook"),(219.5,"hang-up: handset up"),(219.95,"hung up"),(222.5,"phone"),(224.0,"before fade (clean)"),(225.6,"fade (clean)")]
f = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 24); ims = []
for t, lab in T:
    subprocess.run(["ffmpeg","-y","-v","error","-ss",f"{t:.3f}","-i",src,"-frames:v","1","-vf","scale=640:360","-q:v","3",O+r"\work\q.jpg"],check=True)
    im = Image.open(O+r"\work\q.jpg").convert("RGB"); d = ImageDraw.Draw(im); d.rectangle([0,0,640,30],fill=(0,0,0)); d.text((6,2),f"{int(t//60)}:{t%60:05.2f}  {lab}",font=f,fill=(255,255,0)); ims.append(im)
rows = (len(ims)+3)//4; sh = Image.new("RGB",(2560,rows*360))
for j, im in enumerate(ims): sh.paste(im,((j%4)*640,(j//4)*360))
sh.save(O+r"\sheet.jpg",quality=88)
for k in range(0, rows, 6):
    sh.crop((0,k*360,2560,min(rows,k+6)*360)).save(O+rf"\work\sheet_part{k//6}.jpg",quality=88)
print(rows)
