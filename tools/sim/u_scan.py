"""u: who uses the old simulators (tests/arena.py, tests/arena_floors.py, tests/mover_world.py, neuro/nav/sim.py). Read only.

For every .py of a checkout: its imports (also inside functions) of those four, directly or through another file; the names imported; attributes
read on their instances (a light data flow, to be checked by hand); script names it names in strings; docstring's first sentence; last commit date.

    python tools/sim/u_scan.py <checkout> <out.json>
"""
import ast, json, re, subprocess, sys
from pathlib import Path

ROOT, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
CORE = {"tests/arena.py": "arena", "tests/arena_floors.py": "arena_floors", "tests/mover_world.py": "mover_world", "neuro/nav/sim.py": "nav.sim"}
files = [f for f in subprocess.run(["git", "-C", str(ROOT), "ls-files", "*.py"], capture_output=True, text=True).stdout.split("\n") if f]
trees = {f: ast.parse((ROOT / f).read_bytes().decode("utf-8-sig", "replace")) for f in files if (ROOT / f).exists()}
stems = {}
for f in trees:
    if f.startswith(("tests/", "tools/")):
        stems.setdefault(Path(f).stem, []).append(f)


def resolve(mod, src):
    """module name -> repo file, or None."""
    p = mod.replace(".", "/")
    for c in (p + ".py", p + "/__init__.py"):
        if c in trees:
            return c
    c = stems.get(mod, [])
    same = [x for x in c if Path(x).parent == Path(src).parent]
    return (same or c or [None])[0]


def imports(f):
    for n in ast.walk(trees[f]):
        if isinstance(n, ast.Import):
            for a in n.names:
                t = resolve(a.name, f)
                if t:
                    yield t, None, a.asname or a.name.split(".")[0], n.lineno
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            if n.level:
                base = Path(f).parts[:-n.level]
                mod = ".".join([*base, mod] if mod else base)
            t = resolve(mod, f) if mod else None
            for a in n.names:
                s = resolve(mod + "." + a.name, f)
                if s and s != t and (t is None or t.endswith("__init__.py")):
                    yield s, None, a.asname or a.name, n.lineno
                elif t:
                    yield t, a.name, a.asname or a.name, n.lineno


imp = {f: list(imports(f)) for f in trees}
users = {f: {c for c, *_ in imp[f] if c in CORE} for f in trees}
direct = {f for f, u in users.items() if u}
# through another file
via, frontier = {}, {f for f in direct if f.startswith(("tests/", "tools/"))} - set(CORE)
seen = set(frontier) | set(CORE)
while frontier:
    nxt = set()
    for f in trees:
        for t, name, as_, line in imp[f]:
            if t in frontier:
                via.setdefault(f, {}).setdefault(t, []).append(name or "*")
                if f not in seen and f.startswith(("tests/", "tools/")):
                    nxt.add(f)
    seen |= nxt
    frontier = nxt
rows = []
for f in sorted(set(direct) | set(via) | set(CORE)):
    if f not in trees:
        continue
    doc = (ast.get_docstring(trees[f]) or "").strip()
    names = {}
    for t, name, as_, line in imp[f]:
        if t in CORE:
            names.setdefault(CORE[t], []).append(f"{name or ('module as ' + as_)}@{line}")
    date = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%ad", "--date=short", "--", f], capture_output=True, text=True).stdout.strip()
    src = (ROOT / f).read_text(encoding="utf-8", errors="replace")
    rows.append({"file": f, "direct": names, "via": {k: sorted(set(v)) for k, v in via.get(f, {}).items()},
                 "doc": re.split(r"(?<=[.:])\s", " ".join(doc.split()))[0][:300], "doc400": " ".join(doc.split())[:400],
                 "plan_refs": sorted(set(re.findall(r"PLAN-[a-z\-]+|MV-\d(?:-\d)?|[Ss]tep \d[ab]?(?:-\d[ab]?)?|D-\d|2b-\d[ab]?|M\d\b|E\d\b", doc))),
                 "date": date, "pytest": f.startswith("tests/test_"), "lines": src.count("\n")})
OUT.write_text(json.dumps(rows, indent=1), encoding="utf-8")
print(len(rows), "files;", sum(bool(r["direct"]) for r in rows), "direct")
for r in rows:
    print(f"{r['file']} | {r['date']} | D={ {k: [x.split('@')[0] for x in v] for k, v in r['direct'].items()} } | via={r['via']} | {r['plan_refs']}")
