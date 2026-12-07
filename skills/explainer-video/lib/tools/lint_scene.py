"""Static checks of a scene (or primitive) file. Catches the cheap mistakes before a render: red-green colour pairs
(the user is red-green colour-blind), raw colours, sync pitfalls, TTS spellings on screen, glyphs CMU Serif lacks,
ASCII decimals (lang ru) / hyphen-minus in numbers, tiny fonts.

    source env.sh <project>; $PY tools/lint_scene.py scenes/<scene_id>.py [more.py ...]   -> "file:line: [ERR|WARN] msg"
Project rules come from config.toml: TTS spellings = the replacements of [tts] say; optional
    [lint]
    internal = ['\bS1\b', '\bV2\b']               # internal variant names that must never reach the screen (WARN)
    banned = [['такер', '«такер» -> «тейкер»']]      # project-specific forbidden on-screen strings (ERR)
Exit 1 on any ERR. Lint passing is necessary, not sufficient: the frames are the real check.
"""
import ast
import io
import re
import sys
import tokenize
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from vkit.config import CFG, LANG

RED = re.compile(r"\bC\.(red|salmon|pink)\b")
GREEN = re.compile(r"\bC\.(green|teal)\b")
MANIM_COLOURS = re.compile(r"(RED|GREEN|BLUE|TEAL|PINK|MAROON|PURPLE|YELLOW|GOLD|ORANGE|LIGHT_BROWN|DARK_BROWN)(_[A-E])?")
HEX = re.compile(r"[\"']#[0-9A-Fa-f]{6}[\"']")
_L = CFG.get("lint", {})
_SAY = [re.escape(rep) for _, rep in CFG["tts"].get("say", [])]                  # spoken spellings from [tts] say
TTS = _SAY and re.compile("|".join(_SAY), re.I)
INTERNAL = _L.get("internal") and re.compile("|".join(_L["internal"]))
BANNED = [(re.compile(rx, re.I), msg) for rx, msg in _L.get("banned", [])]
NO_GLYPH = re.compile(r"[▲▼△▽●◆■□▪✓✗≈≥≤≠′↔]")
ASCII_DEC = re.compile(r"(?<![\d:.])(?!(?:0[1-9]|[12]\d|3[01])\.(?:0[1-9]|1[0-2])(?![\d:]))\d+\.\d+(?![\d:])")
# ^ 0.5 / 50.5 in on-screen text (only for lang = "ru": decimal comma); timestamps and dd.mm dates excluded
HYPHEN_MINUS = re.compile(r"(^|[\s(=])-\d")
TEXT_CALLS = {"T", "TT", "pill", "heading", "callout", "legend", "chapter_card", "Text", "MarkupText"}
SIZED = TEXT_CALLS | {"M", "Num", "HNum", "counter", "text_lines", "text_block", "sym", "approx", "approx_text"}   # size= is a font size


def _code_only(src):
    """Source lines with comments and string literals blanked (hex-colour strings kept): colour names inside on-screen
    text («GOLD») or docstrings are not code."""
    out = [list(l) for l in src.splitlines()]
    blank = (tokenize.STRING, tokenize.COMMENT, getattr(tokenize, "FSTRING_MIDDLE", -1))
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type in blank and not HEX.fullmatch(tok.string):
            (r0, c0), (r1, c1) = tok.start, tok.end
            for r in range(r0, r1 + 1):
                for c in range(c0 if r == r0 else 0, c1 if r == r1 else len(out[r - 1])):
                    out[r - 1][c] = " "
    return ["".join(l) for l in out]


def _name(f):
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""


def lint(path):
    src = open(path, encoding="utf-8").read()
    out = []
    say = lambda line, lvl, msg: out.append(f"{path}:{line}: [{lvl}] {msg}")
    for i, (line, code) in enumerate(zip(src.splitlines(), _code_only(src)), 1):
        if HEX.search(code):
            say(i, "ERR", f"raw hex colour: use C.*: {HEX.search(code).group(0)}")
        for rx in (RED, GREEN):
            if rx.search(code):
                say(i, "WARN", f"{rx.search(code).group(0)}: never let red vs green carry meaning (blue/orange, shape, label)")
        if re.search(r"\brm\s+-", code):
            say(i, "ERR", "rm in a scene file")
    code_all = "\n".join(_code_only(src))
    if RED.search(code_all) and GREEN.search(code_all):
        say(1, "ERR", "file uses both a red-ish and a green-ish colour: colour-blind viewers cannot tell them apart")
    tree = ast.parse(src)
    spoken = {id(x) for c in ast.walk(tree) if isinstance(c, ast.Call) and _name(c.func) == "word" and c.args
              for x in ast.walk(c.args[0])}                     # word("L L M", ...) matches the TTS spelling: allowed
    own = {x.id for x in ast.walk(tree) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store)} | \
          {a.arg for x in ast.walk(tree) if isinstance(x, ast.arguments) for a in x.args + x.kwonlyargs}
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id not in own \
                and MANIM_COLOURS.fullmatch(node.id):        # a variable of the file named GOLD is not manim's GOLD
            say(node.lineno, "ERR", f"manim colour constant: use C.*: {node.id}")
        if isinstance(node, ast.Call):
            n, kw = _name(node.func), {k.arg: k.value for k in node.keywords}
            if n == "ramp":
                say(node.lineno, "WARN", "ramp(): never through red -> green (use one hue, light -> dark)")
            if n == "kusd":
                say(node.lineno, "WARN", "kusd() rounds to WHOLE thousands (2345 -> $2 тыс.); one decimal: project helper")
            if n == "play_at" and "run_time" in kw and "until" in ast.unparse(kw["run_time"]):
                say(node.lineno, "ERR", "play_at(..., run_time=self.until(..)) overruns: wait_until(a); play(x, run_time=until(b))")
            if n in ("play_at", "wait_until") and node.args and isinstance(node.args[0], ast.Constant) \
                    and isinstance(node.args[0].value, (int, float)):
                say(node.lineno, "ERR", f"{n}({node.args[0].value}): absolute time; use marks / word()")
            if n == "wait" and node.args and isinstance(node.args[0], ast.Constant) \
                    and isinstance(node.args[0].value, (int, float)) and node.args[0].value > 1.5:
                say(node.lineno, "WARN", f"self.wait({node.args[0].value}): hard-coded wait; use wait_until(mark)")
            if n in ("Text", "MathTex", "Tex", "MarkupText"):
                say(node.lineno, "WARN", f"{n}(): use T / M / TT (fonts, sizes)")
            if n == "set_stroke" and isinstance(kw.get("background"), ast.Constant) and kw["background"].value:
                say(node.lineno, "WARN", "set_stroke(background=True): fine on lines, never on text (notches glyphs, "
                                         "«4,0» -> «4.0»); text halo = a copy behind it (guide §3.9)")
            fs = kw.get("font_size", kw.get("size") if n in SIZED else None)
            fs = node.args[1] if fs is None and n in ("T", "TT") and len(node.args) > 1 else fs
            if isinstance(fs, ast.Constant) and isinstance(fs.value, (int, float)) and fs.value < 22:
                say(node.lineno, "ERR", f"font size {fs.value} < FS.tiny (22)")
            if n in TEXT_CALLS:
                for a in node.args[:1]:
                    for s in (x.value for x in ast.walk(a) if isinstance(x, ast.Constant) and isinstance(x.value, str)):
                        if NO_GLYPH.search(s):
                            say(node.lineno, "WARN", f"glyph {NO_GLYPH.search(s).group(0)!r} may be missing in CMU Serif (font fallback): check the frame, or use geometry / icon / M()")
                        if LANG == "ru" and ASCII_DEC.search(s):
                            say(node.lineno, "WARN", f"ASCII decimal {ASCII_DEC.search(s).group(0)!r}: use fmt() (ru comma)")
                        if HYPHEN_MINUS.search(s):
                            say(node.lineno, "WARN", f"hyphen-minus before a digit in {s!r}: use fmt() (real minus)")
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in spoken:
            s = node.value
            if TTS and TTS.search(s):
                say(node.lineno, "ERR", f"TTS spelling on screen: {TTS.search(s).group(0)!r}; screen = written form")
            if INTERNAL and INTERNAL.search(s):
                say(node.lineno, "WARN", f"internal variant name? {INTERNAL.search(s).group(0)!r} (never on screen)")
            for rx, msg in BANNED:
                if rx.search(s):
                    say(node.lineno, "ERR", msg)
    return out


if __name__ == "__main__":
    lines = [l for p in sys.argv[1:] for l in lint(p)]
    print("\n".join(lines) or "lint: clean")
    sys.exit(1 if any("[ERR]" in l for l in lines) else 0)
