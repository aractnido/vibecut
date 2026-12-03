p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()
a = s.index("                    if fl:                                            # film overexposure"); b = s.index('                    if "fade_in" in sp:')
s = s[:a] + '''                    if fl:      # film overexposure: the light gains, loses colour, and BLOOMS into the dark around it (halation),
                        Y = LK.luma(x); x = Y + (x - Y) * (1 - 0.8 * fl)       # so blacks near light lift and far blacks stay black
                        g = (x * (1 + 3.5 * fl)).clamp(0, 3)
                        b1 = LK.gblur(g, 22); b2 = LK.gblur(F.avg_pool2d(g[None], 4)[0], 20)
                        b2 = F.interpolate(b2[None], size=g.shape[1:], mode="bilinear", align_corners=False)[0]
                        x = g + fl * (0.8 * b1 + 1.1 * b2) * warm
                        x = (1 - torch.exp(-x * 1.3)) / (1 - math.exp(-1.3 * 2.2))
''' + s[b:]
open(p, "w", encoding="utf-8").write(s); print("patched")
