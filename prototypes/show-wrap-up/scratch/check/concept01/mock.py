import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F='C:/Windows/Fonts/'
def font(n,s): return ImageFont.truetype(F+n,s)
SLATE=(30,36,33,235); CHALK=(237,237,228); VENUE=(167,203,68); AMBER=(211,146,48)
X0,Y0,X1,Y1=50,70,840,700

def chalk_text(layer,xy,txt,f,col,alpha=255,seed=0):
    # draw slightly jittered copies for a dusty chalk edge
    rnd=random.Random(seed); d=ImageDraw.Draw(layer)
    for i in range(4):
        dx,dy=rnd.uniform(-2,2),rnd.uniform(-2,2)
        d.text((xy[0]+dx,xy[1]+dy),txt,font=f,fill=col+(int(alpha*0.45),))
    d.text(xy,txt,font=f,fill=col+(alpha,))

def grain(layer,seed):
    # erase random specks so strokes look chalky
    rnd=random.Random(seed); px=layer.load(); w,h=layer.size
    for _ in range(60000):
        x,y=rnd.randrange(X0,X1),rnd.randrange(Y0,Y1)
        r,g,b,a=px[x,y]; px[x,y]=(r,g,b,int(a*0.3))

def board(base,header):
    ov=Image.new('RGBA',base.size,(0,0,0,0)); d=ImageDraw.Draw(ov)
    d.rounded_rectangle((X0-18,Y0-18,X1+18,Y1+18),12,fill=(92,62,38,240))   # wood frame
    d.rectangle((X0,Y0,X1,Y1),fill=SLATE)
    sm=Image.new('RGBA',base.size,(0,0,0,0)); sd=ImageDraw.Draw(sm); rnd=random.Random(3)   # old smudges
    for _ in range(14):
        x,y=rnd.randrange(X0,X1-260),rnd.randrange(Y0+80,Y1-70)
        sd.ellipse((x,y,x+rnd.randrange(80,240),y+rnd.randrange(20,60)),fill=(90,96,92,45))
    ov.alpha_composite(sm.filter(ImageFilter.GaussianBlur(12))); d=ImageDraw.Draw(ov)
    d.text((X0+30,Y0+22),header,font=font('bahnschrift.ttf',34),fill=AMBER+(255,))
    d.line((X0+30,Y0+70,X1-30,Y0+70),fill=CHALK+(120,),width=2)
    ov=ov.filter(ImageFilter.GaussianBlur(0.6))
    return ov

def tally(d,x,y,n,col,h=46):
    for i in range(n):
        g,k=divmod(i,5)
        gx=x+g*80
        if k<4: d.line((gx+k*14,y,gx+k*14+3,y+h),fill=col+(240,),width=5)
        else: d.line((gx-6,y+h-8,gx+52,y+8),fill=col+(240,),width=5)

def frame(t):
    im=Image.open(f'f{t}.png').convert('RGBA').resize((2560,1440),Image.LANCZOS); return im

def logo(im):
    try:
        lg=Image.open('$VIBECUT_LIBRARY/.agents/gig-promo/assets/lime_logo.png').convert('RGBA')
        lg=lg.resize((220,int(220*lg.height/lg.width))); im.alpha_composite(lg,(X1-lg.width-10,Y1-lg.height+4))
    except Exception: pass

ink=font('Inkfree.ttf',96); ink_s=font('Inkfree.ttf',64); ink_b=font('Inkfree.ttf',150)

# 1: roll call
im=frame(12); im.alpha_composite(board(im,'TONIGHT AT THE VENUE  ·  LINEUP'))
L=Image.new('RGBA',im.size,(0,0,0,0)); d=ImageDraw.Draw(L)
chalk_text(L,(X0+40,Y0+110),'Jimmy',ink,CHALK,seed=1); tally(d,X0+430,Y0+140,4,VENUE)
chalk_text(L,(X0+40,Y0+240),'Jody',ink,CHALK,seed=2);  tally(d,X0+430,Y0+270,5,VENUE)
chalk_text(L,(X0+40,Y0+390),'me + a six-string',ink_s,VENUE,seed=3)
d.line((X0+40,Y0+480,X0+560,Y0+472),fill=VENUE+(200,),width=4)
grain(L,1); im.alpha_composite(L); logo(im); im.convert('RGB').save('1.png')

# 2: the forevers, increasingly smudged
im=frame(85); im.alpha_composite(board(im,'FOREVER  ·  SPECIALS 4 / 4'))
L=Image.new('RGBA',im.size,(0,0,0,0))
for i,(a,blur) in enumerate([(255,0),(200,2),(140,4),(110,7)]):
    S=Image.new('RGBA',im.size,(0,0,0,0)); chalk_text(S,(X0+60+i*30,Y0+100+i*125),'forever',ink,CHALK if i<3 else VENUE,alpha=a,seed=10+i)
    if blur: S=S.filter(ImageFilter.GaussianBlur(blur))
    L.alpha_composite(S)
d=ImageDraw.Draw(L)
d.ellipse((X0+520,Y0+470,X0+720,Y0+560),fill=(120,126,120,40))  # thumb swipe
grain(L,2); im.alpha_composite(L); logo(im); im.convert('RGB').save('2.png')

# 3: outro chant, the board fills with crowd tallies
im=frame(200); im.alpha_composite(board(im,'CROWD COUNT  ·  OUTRO'))
L=Image.new('RGBA',im.size,(0,0,0,0)); d=ImageDraw.Draw(L)
chalk_text(L,(X0+70,Y0+120),"summer of '69",font('Inkfree.ttf',110),CHALK,seed=20)
d.ellipse((X0+40,Y0+100,X1-40,Y0+280),outline=VENUE+(230,),width=6)
for r in range(3): tally(d,X0+50,Y0+330+r*90,9-r*2,VENUE if r%2==0 else CHALK)
chalk_text(L,(X1-300,Y1-60-170),'best days!',ink_s,AMBER,seed=21)
grain(L,3); im.alpha_composite(L); logo(im); im.convert('RGB').save('3.png')
