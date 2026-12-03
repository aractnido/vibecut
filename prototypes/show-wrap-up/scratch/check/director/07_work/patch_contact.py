import re
p = r"$VIBECUT_SHOW_ROOT\_derived\check\director\07_work\contact.py"
s = open(p).read()
lines = s.splitlines()
for k, l in enumerate(lines):
    if l.startswith("P = json.load("):
        lines[k] = 'P = json.load(open(os.environ.get("PLAN") or (R + r"\_derived\check\director\07-plan.json")))'
    if l.startswith("import json, sys, math") and "os" not in l:
        lines[k] = "import json, sys, math, os"
open(p, "w").write("\n".join(lines) + "\n")
print("ok")
