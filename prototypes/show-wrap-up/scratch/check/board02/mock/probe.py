import sys, time, numpy as np
from PIL import Image
import lyric_fx_02 as B
t=66.6
t0=time.time()
can=B.draw(t,None,0,0,0)
print('draw',time.time()-t0, can.size, can.getbbox())
base=Image.open(r'$VIBECUT_SHOW_ROOT/_derived/check/board02/src/C_66.6.png').convert('RGBA')
base.alpha_composite(can)
base.convert('RGB').save(r'$VIBECUT_SHOW_ROOT/_derived/check/board02/mock/probe.png')
pub=np.asarray(Image.open(r'$VIBECUT_SHOW_ROOT/_derived/check/board02/src/L_66.6.png').convert('RGB'),np.float32)
m=np.asarray(base.convert('RGB'),np.float32)
print('mean abs diff', np.abs(pub-m).mean(), 'in board box', np.abs(pub-m)[40:420,1000:1380].mean())
