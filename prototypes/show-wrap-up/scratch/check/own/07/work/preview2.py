import importlib.util
from PIL import Image
sp=importlib.util.spec_from_file_location("l7", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_07.py"); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
bg=Image.new("RGB",(1800,1100),(40,24,70)); a=m.art_bush(2.0); bg.paste(a,(10,10),a); c=m.art_calendar(1.2); bg.paste(c,(1200,10),c)
x=m.art_cross(1.2); bg.paste(x,(1200,700),x); x=m.art_circle(1.2); bg.paste(x,(1400,700),x)
bg.save(r"$VIBECUT_SHOW_ROOT\_derived\check\own\07\work\art2.jpg",quality=90)
