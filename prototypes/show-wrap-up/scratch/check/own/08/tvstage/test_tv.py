"""Quick still test of layer_08's TV on the stage: apply the layer to source stills of shot 15 (no video render)."""
import importlib.util, sys
import numpy as np, torch
from PIL import Image
D = r"$VIBECUT_SHOW_ROOT\_derived\check\own\08\tvstage"
sp = importlib.util.spec_from_file_location("layer_08", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_08.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("08")
for t in sys.argv[1:]:
    x = torch.from_numpy(np.asarray(Image.open(rf"{D}\src-{t}.png").convert("RGB"), np.float32) / 255).cuda().permute(2, 0, 1).contiguous()
    y = L.apply(x, float(t)).clamp(0, 1)
    Image.fromarray((y.permute(1, 2, 0).cpu().numpy() * 255 + 0.5).astype(np.uint8)).save(rf"{D}\test-{t}.jpg", quality=90)
print("ok")
