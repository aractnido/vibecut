import sys, importlib.util
from PIL import Image
sp=importlib.util.spec_from_file_location("l7", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_07.py"); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
items=[m.art_phone(1.0), m.art_car(1.2), m.art_wheel(1.2), m.art_bolt(1.0), m.art_arcs(1.0), m.art_glint(1.0), m.art_leaf(1.3), m.art_word("DIRTY",200,"red"), m.art_word("TELEPHONE",120,"alm"), m.art_word("TOUCH",160,"grn"), m.art_pad_key(4,1.0), m.art_hand("s",1.0)]
bg=Image.new("RGB",(2560,2000),(52,22,84))
x=y=10; rh=0
for im in items:
    if x+im.size[0]>2550: x=10; y+=rh+10; rh=0
    bg.paste(im,(x,y),im); x+=im.size[0]+10; rh=max(rh,im.size[1])
bg.save(r"$VIBECUT_SHOW_ROOT\_derived\check\own\07\work\art.jpg",quality=88)
