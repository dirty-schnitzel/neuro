"""u: what the users of the old simulators read on a run. For every user file of u_scan.py's output: the attributes read or set on a variable that
holds an Arena / Floors / World / Sim / SimDriver (bound to their constructor, or whose attributes are clearly theirs). A light data flow: check
the odd ones by hand.

    python tools/sim/u_attrs.py <checkout> <u_scan.json> <out.json>
"""
import ast, json, sys
from pathlib import Path

ROOT, SCAN, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
CLASSES = {"Arena": "tests/arena.py", "Floors": "tests/arena_floors.py", "World": "tests/mover_world.py", "Sim": "neuro/nav/sim.py",
           "SimDriver": "neuro/nav/sim.py"}
own = {}
for cls, f in CLASSES.items():
    for n in ast.walk(ast.parse((ROOT / f).read_text(encoding="utf-8"))):
        if isinstance(n, ast.ClassDef) and n.name == cls:
            a = own.setdefault(cls, set())
            for x in ast.walk(n):
                if isinstance(x, ast.FunctionDef):
                    a.add(x.name)
                if isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name) and x.value.id == "self" and isinstance(x.ctx, ast.Store):
                    a.add(x.attr)
            for x in n.body:
                if isinstance(x, ast.Assign):
                    for t in x.targets:
                        for y in ast.walk(t):
                            if isinstance(y, ast.Name):
                                a.add(y.id)
own["Floors"] |= own["Arena"]
SIGN = {"casts", "sim", "touches", "film", "exp_steps", "motor", "brain", "kills", "mobs", "firsts", "landings", "wt", "tick", "let_go", "floors",
        "report", "casts", "b", "keys", "advance", "put", "go", "look", "step", "tap", "hold"}
res = {}
for row in json.loads(SCAN.read_text(encoding="utf-8")):
    f = row["file"]
    if f in CLASSES.values() or not f.endswith(".py") or f == "neuro/track/facts.py":
        continue
    tree = ast.parse((ROOT / f).read_bytes().decode("utf-8-sig", "replace"))
    bound = {}
    for n in ast.walk(tree):
        if isinstance(n, (ast.Assign, ast.withitem)):
            v = n.value if isinstance(n, ast.Assign) else n.context_expr
            tg = n.targets if isinstance(n, ast.Assign) else [n.optional_vars]
            for c in ast.walk(v):
                if isinstance(c, ast.Call):
                    name = c.func.id if isinstance(c.func, ast.Name) else c.func.attr if isinstance(c.func, ast.Attribute) else None
                    if name in CLASSES:
                        for t in tg:
                            if isinstance(t, ast.Name):
                                bound[t.id] = name
    used = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute):
            chain, x = [n.attr], n.value
            while isinstance(x, ast.Attribute):
                chain.append(x.attr); x = x.value
            if isinstance(x, ast.Name):
                used.setdefault(x.id, set()).add(".".join(reversed(chain)))
    out = {}
    for var, at in used.items():
        first = {a.split(".")[0] for a in at}
        cls = bound.get(var)
        if not cls:
            if var in ("self", "np", "math", "json", "sys", "cfg", "C", "Path"):
                continue
            if var in ("ar", "arena", "a", "f", "w", "run", "world", "floors", "r", "sim", "me", "g", "s") :
                for c in ("Floors", "World", "Sim"):
                    if len(first & own.get(c, set()) & SIGN) >= (1 if var in ("ar", "arena", "sim") else 2):
                        cls = c
                        break
        if cls:
            mine = sorted(a for a in at if a.split(".")[0] in own.get(cls, set()) | ({"b"} if cls == "Sim" else set()))
            if mine:
                out[var] = {"class": cls, "attrs": mine}
    res[f] = out
OUT.write_text(json.dumps(res, indent=1), encoding="utf-8")
for f, v in res.items():
    if v:
        print(f, "::", " ".join(f"[{k}:{d['class']}] " + ",".join(d["attrs"]) for k, d in v.items()))
    else:
        print(f, ":: -")
