"""THIS MORNING'S SCRIPTS (cf_*.py) AGAIN ON THE NEW REPLAYS: the script is run as it stands but for the two names "CF" / "K3", read as "CFt" / "K3t" - in it and in every
cf_* module it imports (nothing on disk is changed). Its outputs go to careful/swamp/ under the names they have in careful/.

    python tools/brain/cf_swamp_run.py cf_hits_eye [args] [--ground]      --ground: cf_spot_lib's floors with the ground (17) among them
"""
import importlib.abc
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cf_swamp_lib as W  # noqa: E402


def renamed(src):
    for a in ("CF", "K3"):
        src = src.replace(f'"{a}"', f'"{a}t"').replace(f"'{a}'", f"'{a}t'")
    return src


class Finder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, name, path, target=None):
        if name.startswith("cf_") and not name.startswith(("cf_swamp", "cf_lib")) and (HERE / f"{name}.py").exists():
            return importlib.util.spec_from_file_location(name, HERE / f"{name}.py", loader=self)

    def create_module(self, spec):
        return None

    def exec_module(self, m):
        exec(compile(renamed(Path(m.__file__ or HERE / f"{m.__name__}.py").read_text(encoding="utf-8")), str(HERE / f"{m.__name__}.py"), "exec"), m.__dict__)


sys.meta_path.insert(0, Finder())


def run(name, args=()):
    if "--ground" in args:
        import cf_spot_lib as Z
        Z.RAISED = (17, *Z.RAISED)
        args = [a for a in args if a != "--ground"]
    sys.argv = [name, *args]
    f = HERE / f"{name}.py"
    exec(compile(renamed(f.read_text(encoding="utf-8")), str(f), "exec"), {"__name__": "__main__", "__file__": str(f)})


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2:])
