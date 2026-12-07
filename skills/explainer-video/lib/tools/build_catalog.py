"""Primitive catalogue: render demos, extract previews, regenerate primitives/CATALOG.md (rules: primitives/README.md).

    source env.sh template_project
    $PY tools/build_catalog.py                       # every demo, in parallel
    $PY tools/build_catalog.py market/orderbook charts/vkit_bars [-j 8]
    $PY tools/build_catalog.py --no-render           # only regenerate CATALOG.md from existing previews
Each demo renders at 960x540, 15 fps, --disable_caching into its own media dir $OAV_HEAVY/_catalog/<cat>/<name>
(default heavy dir: <repo>/heavy). Preview = the demo's PREVIEW frames (seconds; default: the last frame):
1 frame -> 960x540 PNG, 2-4 frames -> 2-column contact sheet; quantised to 256 colours if > 150 KB.
A failed demo is re-run once in-process without rendering (manim dry run) and its plain traceback is printed, cut to
the frames inside this repo (demo line, primitive line, the error message): no need for a debug script.
    $PY tools/build_catalog.py --trace primitives/<cat>/demos/<name>_demo.py <DemoClass>     (the same by hand)
Every demo also gets a layout check (vkit/sync.py layout_check after each play, dry run): its [layout] lines are
printed under the demo and counted at the end; the catalogue must have none.
    $PY tools/build_catalog.py --layout primitives/<cat>/demos/<name>_demo.py <DemoClass>    (the same by hand)
"""
import argparse, ast, io, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parent.parent
PRIM = REPO / "primitives"
HEAVY = Path(os.environ.get("OAV_HEAVY", REPO / "heavy")) / "_catalog"
ORDER = ["core", "charts", "market", "diagrams", "chat", "ml", "story", "physics"]          # then any other category, _template last
MANIM, PY = os.environ.get("MANIM", "manim"), os.environ.get("PY", sys.executable)
FFMPEG, FFPROBE = os.environ.get("FFMPEG", "ffmpeg"), os.environ.get("FFPROBE", "ffprobe")
W, H, MAX_BYTES = 960, 540, 150 * 1024
IMPORT = re.compile(r"^\s*(from (?:primitives|vkit)\.[\w.]+ import .+)$", re.M)
SOURCE = re.compile(r"^Source:\s*(.+(?:\n.+)*)", re.M)
FONT = ImageFont.truetype(str(REPO / "vkit/fonts/JetBrainsMono-Regular.ttf"), 16)


def all_entries():
    return [(d.parent.parent.name, d.name[:-len("_demo.py")]) for d in sorted(PRIM.glob("*/demos/*_demo.py"))
            if d.parent.parent.name != "_incubator"]


def info(cat, name):
    demo, mod = PRIM / cat / "demos" / f"{name}_demo.py", PRIM / cat / f"{name}.py"
    doc = ast.get_docstring(ast.parse((mod if mod.exists() else demo).read_text()))
    tree = ast.parse(demo.read_text())
    preview = [ast.literal_eval(n.value) for n in tree.body
               if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "PREVIEW"]
    return dict(cat=cat, name=name, demo=demo, mod=mod if mod.exists() else None, summary=doc.splitlines()[0],
                imp=IMPORT.search(doc).group(1).strip(), source=" ".join(SOURCE.search(doc).group(1).split()),
                cls=next(n.name for n in tree.body if isinstance(n, ast.ClassDef)), times=preview[0] if preview else None)


def frame(mp4, t):
    png = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{t:.3f}", "-i", str(mp4), "-frames:v", "1", "-f", "image2pipe",
                          "-vcodec", "png", "-"], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGB")


def sheet(mp4, times):
    dur = float(subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                               capture_output=True, text=True).stdout)
    ts = [min(t, dur - 0.07) for t in (times or [dur])]
    if len(ts) == 1:
        return frame(mp4, ts[0]).resize((W, H), Image.LANCZOS)
    tw, th = W // 2, H // 2
    out = Image.new("RGB", (W, th * ((len(ts) + 1) // 2)), "black")
    draw = ImageDraw.Draw(out)
    for i, t in enumerate(ts):
        x, y = i % 2 * tw, i // 2 * th
        out.paste(frame(mp4, t).resize((tw, th), Image.LANCZOS), (x, y))
        draw.text((x + 6, y + th - 22), f"{t:.1f}s", fill="#F9DC5C", font=FONT)   # bottom-left: the heading lives top centre
    return out


def build(e):
    t0, media = time.time(), HEAVY / e["cat"] / e["name"]
    env = dict(os.environ, VKIT_PROJECT=str(REPO / "template_project"), PYTHONPATH=str(REPO))
    lint = subprocess.run([PY, str(REPO / "tools/lint_scene.py"), str(e["demo"])] + ([str(e["mod"])] if e["mod"] else []),
                          env=env, capture_output=True, text=True).stdout.strip()
    r = subprocess.run([MANIM, "-ql", "-r", f"{W},{H}", "--disable_caching", "--media_dir", str(media), str(e["demo"]),
                        e["cls"]], env=env, capture_output=True, text=True)
    if r.returncode:
        tb = subprocess.run([PY, __file__, "--trace", str(e["demo"]), e["cls"]], env=env, capture_output=True, text=True)
        return f"FAILED {e['cat']}/{e['name']} ({media}):\n" + (tb.stdout + tb.stderr).rstrip()
    mp4 = max(media.glob(f"videos/**/{e['cls']}.mp4"), key=os.path.getmtime)
    png = PRIM / e["cat"] / "previews" / f"{e['name']}.png"
    png.parent.mkdir(exist_ok=True)
    im = sheet(mp4, e["times"])
    im.save(png, optimize=True)
    if png.stat().st_size > MAX_BYTES:
        im.quantize(256, dither=Image.Dither.NONE).save(png, optimize=True)
    lay = subprocess.run([PY, __file__, "--layout", str(e["demo"]), e["cls"]], env=env, capture_output=True, text=True)
    late = "\n  ".join(l for l in r.stdout.splitlines() + lay.stdout.splitlines() if l.startswith(("[sync]", "[layout]")))
    return (f"ok {e['cat']}/{e['name']}: {time.time() - t0:.0f} s, preview {png.stat().st_size // 1024} KB, {mp4}"
            + ("\n  " + lint.replace("\n", "\n  ") if lint != "lint: clean" else "") + (f"\n  {late}" if late else ""))


def catalog(entries):
    cats = sorted({c for c, _ in entries}, key=lambda c: (c == "_template", ORDER.index(c) if c in ORDER else 99, c))
    by = {c: [info(c, n) for cc, n in entries if cc == c] for c in cats}
    md = ["# Primitive catalogue", "",
          "Generated by `tools/build_catalog.py` from the demos: do not edit by hand. Conventions: `README.md`.",
          "Look here before coding a visual. Each entry: summary, preview (demo frames), import line, demo, source.", ""]
    for c in cats:
        md.append(f"- **{c}**: " + ", ".join(f"[{e['name']}](#{e['name']})" for e in by[c]))
    for c in cats:
        md += ["", f"## {c}", ""]
        for e in by[c]:
            png = PRIM / c / "previews" / f"{e['name']}.png"
            if not png.exists():
                print(f"WARN no preview for {c}/{e['name']} (run build_catalog.py {c}/{e['name']})")
            md += [f"### {e['name']}", "", e["summary"], "",
                   f'<img src="{c}/previews/{e["name"]}.png" width="640">' if png.exists() else "**NO PREVIEW YET**", "",
                   "```python", e["imp"], "```",
                   f"demo: `{c}/demos/{e['name']}_demo.py`" + (f" · module: `{c}/{e['name']}.py`" if e["mod"] else "")
                   + f" · source: {e['source']}", ""]
    (PRIM / "CATALOG.md").write_text("\n".join(md))
    print(PRIM / "CATALOG.md", f"({len(entries)} entries)")


def layout(demo, cls):
    """Dry-run one demo with a layout check after every play (prints [layout] lines)."""
    import runpy
    from manim import Scene, config
    from vkit.sync import layout_check
    config.dry_run = config.disable_caching = True
    config.verbosity, config.progress_bar = "ERROR", "none"
    config.media_dir = str(HEAVY / "_layout" / Path(demo).stem)      # own text cache: parallel runs never race
    play = Scene.play
    Scene.play = lambda self, *a, **k: (play(self, *a, **k), layout_check(self, f"play{self.renderer.num_plays}"))
    runpy.run_path(demo, run_name="demo")[cls]().render()


def trace(demo, cls):
    """Dry-run one demo scene (no rendering, no files) and print the traceback frames that are inside this repo."""
    import runpy, traceback
    from manim import config
    config.dry_run = config.disable_caching = True
    try:
        runpy.run_path(demo, run_name="demo")[cls]().render()
        print("trace: no error in a dry run (the failure is in rendering / ffmpeg: see the manim output)")
    except Exception as ex:
        for f in traceback.extract_tb(ex.__traceback__):
            if (f.filename.startswith(str(REPO)) or f.filename == str(Path(demo).resolve())) and f.filename != __file__:
                print(f"  {f.filename.replace(str(REPO) + '/', '')}:{f.lineno} in {f.name}\n      {f.line}")
        print("".join(traceback.format_exception_only(ex)).rstrip())


if __name__ == "__main__":
    if sys.argv[1:2] == ["--trace"]:
        sys.exit(trace(*sys.argv[2:4]))
    if sys.argv[1:2] == ["--layout"]:
        sys.exit(layout(*sys.argv[2:4]))
    ap = argparse.ArgumentParser()
    ap.add_argument("targets", nargs="*", help="<category>/<name> (default: all)")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("-j", type=int, default=max(1, min(16, os.cpu_count() // 2)))
    a = ap.parse_args()
    entries = all_entries()
    todo = [] if a.no_render else [tuple(t.split("/")) for t in a.targets] or entries
    nl = 0
    with ThreadPoolExecutor(a.j) as ex:
        for msg in ex.map(build, [info(c, n) for c, n in todo]):
            print(msg, flush=True)
            nl += msg.count("[layout]")
    if todo:
        print(f"layout: {nl} [layout] lines in {len(todo)} demos")
    catalog(entries)
