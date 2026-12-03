"""Replace another show's hard-coded paths in Production-Staging scripts with showpaths (show.json-driven).
Usage: py refactor_paths.py [--go]   (dry run prints a diff summary per file)"""
import glob, os, re, sys

T = r"$VIBECUT_STAGING"
GO = "--go" in sys.argv
files = glob.glob(os.path.join(T, "scripts", "*.py")) + glob.glob(os.path.join(T, "scripts", "audio", "*.py")) \
    + glob.glob(os.path.join(T, "tools", "*.py"))
files = [f for f in files if not f.endswith("showpaths.py")]

C = r"2026-11-13 another show"
IMPORT = "from showpaths import WP, W, SOURCE, ARCHIVE, PY, CPU_WORKERS, NVENC_SESSIONS  # places come from show.json"
SYS_PARENT = ("import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.dirname("
              "_os.path.abspath(__file__))))  # scripts\\ for showpaths")
SYS_TOOLS = ("import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname("
             "_os.path.abspath(__file__))), 'scripts'))  # scripts\\ for showpaths")

line_subs = [
    # root variables -> showpaths
    (re.compile(r'^(W|W_|WORK)\s*=\s*r"$OTHER_SHOW_ROOT(Multicam|Audio)"\s*$'), lambda m: f"{m[1]} = W"),
    (re.compile(r'^MC = os\.environ\.get\("VIVECUT_SHOW_ROOT", r"$OTHER_SHOW_ROOT"\)\s*$'), lambda m: "MC = W"),
    (re.compile(r'^PY = r"$GPU_PYTHON\.exe"\s*$'), lambda m: "PY = PY"),
]
str_subs = [
    (r'r"$VIBECUT_LIBRARY\Shows\%s"' % C, "SOURCE"),
    (r'os.path.join("D:" + os.sep, "The archive", "Library", "Shows", "%s", ' % C, "os.path.join(ARCHIVE, "),
    (r'os.path.join("D:" + os.sep, "The archive", "Library", "Shows", "%s", ' % C, "os.path.join(SOURCE, "),
    (r'r"$VIBECUT_REPO\scripts"', r'_os_vibecut()'),
    (r'"$VIBECUT_REPO/scripts"', r'_os_vibecut()'),
    (r'r"$OTHER_SHOW_ROOT\people_v2\Phone1"', 'WP("people_v2", "Phone1")'),
    (r'r"$OTHER_SHOW_ROOT\soundtrack\stems"', 'WP("soundtrack", "stems")'),
    (r'r"$OTHER_SHOW_ROOT\soundtrack"', 'WP("soundtrack")'),
    (r'r"$OTHER_SHOW_ROOT\timeline.json"', 'WP("timeline.json")'),
    (r'r"$OTHER_SHOW_ROOT\std"', 'WP("std")'),
    (r'r"$OTHER_SHOW_ROOT\covers\v2"', 'WP("covers", "v2")'),
    (r'r"$OTHER_SHOW_ROOT\scripts"', 'os.path.join(TEMPLATE_SCRIPTS)'),
]
# archive subfolder literals: r"$VIBECUT_LIBRARY\Shows\2026-11-13 another show\X" -> os.path.join(ARCHIVE, r"X")
arc_re = re.compile(r'r"$VIBECUT_LIBRARY\\Shows\\2026-11-13 another show(?:\\([^"]*))?"')
join_re = re.compile(r"os\.path\.join\((W|WORK|W_|MC), ")

report = []
for f in files:
    src = open(f, encoding="utf-8").read()
    lines = src.split("\n")
    out, n = [], 0
    for ln in lines:
        new = ln
        for rx, fn in line_subs:
            m = rx.match(new)
            if m:
                new = fn(m)
        for a, b in str_subs:
            new = new.replace(a, b)
        new = arc_re.sub(lambda m: f'os.path.join(ARCHIVE, r"{m[1]}")' if m[1] else "ARCHIVE", new)
        new = join_re.sub("WP(", new)
        if new != ln:
            n += 1
        out.append(new)
    if not n:
        continue
    text = "\n".join(out)
    needs_vib = "_os_vibecut()" in text
    text = text.replace("_os_vibecut()", "VIBECUT")
    text = text.replace("os.path.join(TEMPLATE_SCRIPTS)", "SCRIPTS")
    # insert the import right after the module docstring + first import block
    lines = text.split("\n")
    i = 0
    if lines and lines[0].lstrip("r").startswith(('"""', "'''")):
        q = lines[0].lstrip("r")[:3]
        if not (lines[0].count(q) >= 2 and len(lines[0].strip()) > 3):
            i = 1
            while i < len(lines) and q not in lines[i]:
                i += 1
        i += 1
    while i < len(lines) and (lines[i].startswith(("import ", "from ")) or lines[i].strip() == "" or lines[i].startswith("#")):
        if lines[i].startswith("from __future__"):
            i += 1
            continue
        i += 1
        if i < len(lines) and not lines[i].startswith(("import ", "from ")) and lines[i].strip() != "":
            break
    imp = IMPORT.replace("PY, ", "PY, VIBECUT, SCRIPTS, ")
    pre = []
    rel = os.path.relpath(f, T)
    if rel.startswith("scripts\\audio"):
        pre.append(SYS_PARENT)
    elif rel.startswith("tools"):
        pre.append(SYS_TOOLS)
    lines[i:i] = pre + [imp]
    text = "\n".join(lines)
    report.append((rel, n))
    if GO:
        open(f, "w", encoding="utf-8", newline="\n").write(text)
for r, n in report:
    print(f"{n:3d}  {r}")
print(len(report), "files", "written" if GO else "(dry run)")
