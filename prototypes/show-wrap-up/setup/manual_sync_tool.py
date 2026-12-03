"""Manual sync page for Phone2's short clips: H.264 720p SDR previews (GPU: NVDEC, libplacebo tone map for HLG,
NVENC) + an HTML page that plays her clip next to the reference camera at an adjustable offset.
Out: _derived\\check\\manual_sync\\index.html"""
import json, os, subprocess

ROOT = r"$VIBECUT_SHOW_ROOT"
OUT = os.path.join(ROOT, "_derived", "check", "manual_sync")
os.makedirs(OUT, exist_ok=True)
t = json.load(open(os.path.join(ROOT, "timeline.json"), encoding="utf-8"))
anchor = {c["song_num"]: c for c in t["cameras"]["anchor"]}
nikon = {c["song_num"]: c for c in t["cameras"].get("Nikon", []) if c["verified"]}
ale = {os.path.basename(c["file"]): c for c in t["cameras"]["Phone2"]}
CLIPS = ["12-Rock you like a Hurricane-02 (the guitarist, the drummer).mp4", "15-Creep-01.mp4", "16-Don't Cry-04 (the guitarist).mp4",
         "18-Smells Like Teen Spirit-10 (the guitarist).mp4"]
STD = os.path.join(ROOT, "_derived", "standard", "Phone2")
cand = {}
cp = os.path.join(ROOT, "_derived", "check", "phone2_candidates.json")
if os.path.exists(cp):
    for r in json.load(open(cp)):
        cand.setdefault(r["clip"], []).append(r["offset_in_song"])


def proxy(src, dst, hlg):
    if os.path.exists(dst):
        return
    vf = ("libplacebo=w=-2:h=720:colorspace=bt709:color_primaries=bt709:color_trc=bt709:tonemapping=hable:format=yuv420p"
          if hlg else "scale_cuda=-2:720:format=yuv420p,hwdownload,format=yuv420p")
    pre = ["-init_hw_device", "vulkan"] if hlg else ["-hwaccel", "cuda", "-hwaccel_output_format", "cuda"]
    r = subprocess.run(["ffmpeg", "-v", "error", "-y"] + pre + ["-i", src, "-vf", vf, "-c:v", "h264_nvenc",
                        "-preset", "p4", "-cq", "26", "-c:a", "aac", "-b:a", "128k", dst], capture_output=True, text=True)
    if r.returncode:
        # fallback for the HLG path: CPU tone map (named: libplacebo/vulkan unavailable for this file)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-i", src, "-vf",
                        "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable,zscale=t=bt709:m=bt709:r=tv,"
                        "format=yuv420p,scale=-2:720", "-c:v", "h264_nvenc", "-preset", "p4", "-cq", "26", "-c:a", "aac",
                        dst], check=True)


items = []
for i, name in enumerate(CLIPS, 1):
    num = name[:2]
    if num in nikon:
        ref, shift, cam = nikon[num]["file"], nikon[num]["offset_in_song"], "Nikon"
    else:
        ref, shift, cam = anchor[num]["file"], 0.0, "GoPro1 (original)"
    a = f"ale{i}.mp4"
    b = f"ref{num}.mp4"
    proxy(os.path.join(STD, name), os.path.join(OUT, a), hlg=True)
    proxy(ref, os.path.join(OUT, b), hlg=False)
    clock = ale.get(name, {}).get("offset_in_song")
    start = (cand.get(name) or [clock if clock is not None else 0.0])[0]
    items.append({"n": i, "clip": name, "song": num, "ale": a, "ref": b, "refcam": cam, "shift": shift,
                  "start": round(start, 2), "candidates": cand.get(name, []), "clock": clock})
    print("ready", i, name)

html = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Phone2 manual sync</title>
<style>
:root{--bg:#111;--ink:#eee;--mut:#9a9a9a;--acc:#ffd36b}
body{background:var(--bg);color:var(--ink);font:15px system-ui,sans-serif;margin:16px}
h1{font-size:20px;margin:0 0 8px} .mut{color:var(--mut)}
.row{display:flex;gap:12px;align-items:flex-start;margin:10px 0}
video{height:420px;background:#000;border-radius:6px}
button,select,input{font:inherit;background:#222;color:var(--ink);border:1px solid #444;border-radius:6px;padding:6px 10px}
button:hover{border-color:var(--acc)} .off{font:600 22px ui-monospace,monospace;color:var(--acc)}
pre{background:#1b1b1b;padding:10px;border-radius:6px;white-space:pre-wrap}
</style></head><body>
<h1>Phone2 manual sync</h1>
<p class="mut">Left: Phone2 (30 fps). Right: reference camera. Nudge the offset until both move together (watch a
strum, a jump, a light change). Space = play/pause both. Offset = where her clip starts in the song (seconds).</p>
<div class="row"><select id="pick"></select>
<button data-d="-5">-5 s</button><button data-d="-1">-1 s</button><button data-d="-0.1">-0.1</button>
<button data-d="-0.033">-1 frame</button><button data-d="0.033">+1 frame</button><button data-d="0.1">+0.1</button>
<button data-d="1">+1 s</button><button data-d="5">+5 s</button>
<span>offset <span class="off" id="off"></span> s</span><button id="play">play both</button><button id="save">this one is right</button></div>
<div class="row"><video id="a" muted playsinline></video><video id="b" playsinline></video></div>
<div class="mut" id="info"></div>
<h1 style="margin-top:16px">Results (paste back to Claude)</h1><pre id="out">{}</pre>
<script>
const items = ITEMS;
const res = {};
let cur = 0, off = 0;
const A = document.getElementById('a'), B = document.getElementById('b');
const pick = document.getElementById('pick');
items.forEach((it, i) => { const o = document.createElement('option'); o.value = i;
  o.textContent = it.n + '. ' + it.clip; pick.appendChild(o); });
function load(i) { cur = i; const it = items[i]; off = (res[it.clip] ?? it.start);
  A.src = it.ale; B.src = it.ref; show();
  document.getElementById('info').textContent = 'reference: ' + it.refcam + ' (song ' + it.song + ')' +
    (it.candidates.length ? ' | light-colour candidates: ' + it.candidates.map(x => x.toFixed(1)).join(', ') : '') +
    (it.clock !== null ? ' | her clock: ' + it.clock.toFixed(1) : ''); }
function show() { document.getElementById('off').textContent = off.toFixed(3); seek(); }
function seek() { const it = items[cur]; B.currentTime = Math.max(0, off - it.shift + A.currentTime); }
pick.onchange = () => load(+pick.value);
document.querySelectorAll('button[data-d]').forEach(b => b.onclick = () => { off += +b.dataset.d; show(); });
function playBoth() { if (A.paused) { seek(); A.play(); B.play(); } else { A.pause(); B.pause(); seek(); } }
document.getElementById('play').onclick = playBoth;
document.addEventListener('keydown', e => { if (e.code === 'Space') { e.preventDefault(); playBoth(); } });
A.addEventListener('seeked', () => { if (A.paused) seek(); });
A.addEventListener('ended', () => { B.pause(); A.currentTime = 0; seek(); });
document.getElementById('save').onclick = () => { res[items[cur].clip] = +off.toFixed(3);
  document.getElementById('out').textContent = JSON.stringify(res, null, 1); };
A.controls = true;
load(0);
</script></body></html>"""
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(html.replace("ITEMS", json.dumps(items)))
print("page:", os.path.join(OUT, "index.html"))
