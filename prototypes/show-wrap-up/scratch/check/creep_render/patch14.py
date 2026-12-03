p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()
old = '''    plan = json.load(open(a.plan, encoding="utf-8"))'''
new = '''    plan = json.load(open(a.plan, encoding="utf-8"))
    if os.environ.get("CREEP_GOPRO1_ROLE"):                      # test switch: GoPro1 on the other palette
        c = list(CAMS["GoPro1"]); c[3] = os.environ["CREEP_GOPRO1_ROLE"]; CAMS["GoPro1"] = tuple(c)'''
assert old in s; open(p, "w", encoding="utf-8").write(s.replace(old, new)); print("patched")
