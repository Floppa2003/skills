"""API card of a primitive or vkit module, read from the source (no import, instant): summary, import line,
classes with constructor signature and public methods (signature + first docstring line), public functions, and
how the demo uses it. Read this instead of the source; --doc adds the full module docstring (the usage notes).

    $PY tools/api.py charts/money_ladder [--doc]          (tools/oav <project> api ... works too)
    $PY tools/api.py vkit.sync        $PY tools/api.py primitives/core/look.py
"""
import ast, re, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
arg = sys.argv[1]
path = (Path(arg) if arg.endswith(".py") else REPO / (arg.replace(".", "/") + ".py") if arg.startswith("vkit")
        else REPO / "primitives" / f"{arg}.py")
tree = ast.parse(path.read_text())
doc = ast.get_docstring(tree) or ""


def sig(fn, skip_self=True):
    a = fn.args
    if skip_self and a.args and a.args[0].arg in ("self", "cls"):
        a = ast.arguments(posonlyargs=a.posonlyargs, args=a.args[1:], vararg=a.vararg, kwonlyargs=a.kwonlyargs,
                          kw_defaults=a.kw_defaults, kwarg=a.kwarg, defaults=a.defaults[-len(a.args) + 1:] if len(a.defaults) >= len(a.args) else a.defaults)
    return f"({ast.unparse(a)})"


def first(node):
    d = ast.get_docstring(node)
    return f"  # {d.splitlines()[0]}" if d else ""


rel = path.relative_to(REPO)
print(f"{rel}: {doc.splitlines()[0] if doc else ''}")
for line in re.findall(r"^\s*(from (?:primitives|vkit)\.[\w.]+ import .+)$", doc, re.M)[:2]:
    print(f"  {line.strip()}")
publics, methods = [], set()
for n in tree.body:
    if isinstance(n, ast.ClassDef) and not n.name.startswith("_"):
        publics.append(n.name)
        bases = ", ".join(ast.unparse(b) for b in n.bases)
        init = next((m for m in n.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"), None)
        print(f"\nclass {n.name}({bases}){first(n)}")
        if init:
            print(f"  {n.name}{sig(init)}")
        for m in n.body:
            if isinstance(m, ast.FunctionDef) and not m.name.startswith("_"):
                methods.add(m.name)
                prop = any(ast.unparse(d) == "property" for d in m.decorator_list)
                print(f"  .{m.name}{'' if prop else sig(m)}{first(m)}")
funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]
if funcs:
    print("\nfunctions:")
    for n in funcs:
        publics.append(n.name)
        print(f"  {n.name}{sig(n, False)}{first(n)}")
demo = path.parent / "demos" / f"{path.stem}_demo.py"
if demo.exists() and publics:
    use = re.compile(r"\b(" + "|".join(publics) + r")\b" + (r"|\.(" + "|".join(methods) + r")\(" if methods else ""))
    lines = [l.strip() for l in demo.read_text().splitlines()
             if use.search(l) and not l.lstrip().startswith(("from ", "import ", "#", "class ", "def ", '"""'))]
    print(f"\ndemo {demo.relative_to(REPO)} ({len(lines)} calls, first 14):")
    for l in lines[:14]:
        print(f"  {l[:150]}")
if "--doc" in sys.argv:
    print("\n" + doc)
