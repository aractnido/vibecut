from PIL import Image, ImageDraw, ImageFont, ImageFilter
F="C:/Windows/Fonts/"
bg=Image.open("g1_140.jpg").resize((1800,1012)).convert("RGBA")
d=ImageDraw.Draw(bg)
y=10
for fn,txt,sz,col in [("FRAMDCN.TTF","Where it began  ·  I can't begin to [...]",54,"#F4F6EE"),
                       ("FRADMCN.TTF","SPRING  summer  shoulders",80,"#F4F6EE"),
                       ("ROCCB___.TTF","spring summer shoulders",80,"#F4F6EE"),
                       ("GILC____.TTF","Where it began - I can't begin",54,"#F4F6EE"),
                       ("SCRIPTBL.TTF","Sweet Caroline",120,"#C9F24B"),
                       ("BRUSHSCI.TTF","Sweet Caroline",120,"#C9F24B"),
                       ("FRSCRIPT.TTF","Sweet Caroline",120,"#C9F24B"),
                       ("segoescb.ttf","Sweet Caroline",100,"#C9F24B")]:
    f=ImageFont.truetype(F+fn,sz)
    g=Image.new("RGBA",bg.size,(0,0,0,0)); ImageDraw.Draw(g).text((20,y),txt,font=f,fill="#1E6B4F",stroke_width=4,stroke_fill="#1E6B4F")
    bg.alpha_composite(g.filter(ImageFilter.GaussianBlur(6)))
    d.text((20,y),txt,font=f,fill=col); d.text((1500,y),fn,font=ImageFont.truetype(F+"arial.ttf",20),fill="white")
    y+=int(sz*1.25)
bg.convert("RGB").save("fonts.jpg")
