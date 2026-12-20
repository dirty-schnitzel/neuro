"""A stand-in owner of a card hunt (PLAN-dashboard step 10, gate G10.2): it publishes what PLAN-card-hunt's program will -
`about` with `card`, `hunts` and `keys`, the phases "observing" / "hunting" / "control", a snapshot a look with `L` and
`age_ms` - and switches `keys` at each `control` it reads, so the board's Control button can be judged by eye with no
card, no board and no game. Nothing is pressed, nothing is opened but the channel's blocks.

    .venv\\Scripts\\python tools\\dash\\card\\standin_hunt.py [--good-file] [--seconds S]
    .venv\\Scripts\\python -m neuro dash --mode card                      (beside it, in a second console)

The commands, as PLAN-card-hunt C3-C4 say: `control` (empty = switch; "on" / "off") outside a hunt switches the keys
user <-> pc1, in a hunt pauses it ("control", the keys the user's) and again gives them back ("hunting", the bot's);
`hunt` while observing -> "hunting" (the owner before it remembered); `stop` -> "observing", the owner as remembered;
`flag` a numbered line; `mark`, `mode` a line (mode switched); `quit` ends it; anything else dropped with its line.
Every command is acked. The character's file is published as NOT reading (the Character button's orange, to be seen
beside Control's) unless --good-file.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from neuro.dash import channel as C  # noqa: E402

LOOK_S = 1 / 30
L_S = 0.0633                                     # the card's lateness shown on the Status (M4b's range: 0.046-0.078 s)


class StandIn:
    def __init__(self, prefix: str, good_file: bool):
        self.pub = C.Publisher(prefix)
        self.t0 = time.perf_counter()
        self.phase, self.keys, self.before, self.mode, self.flags, self.n = "observing", "pc1", "pc1", "auto", 0, 0
        self.about = {"program": "serve", "card": True, "hunts": True, "keys": self.keys, "character": "Neuralz",
                      "file": str(ROOT / "profiles" / "Neuralz.toml"), "file_ok": good_file,
                      **({} if good_file else {"file_error": "a stand-in: the file is said not to read"})}
        self.pub.about(self.about)
        self.status()
        self.say("stand-in card hunt: observing, the keys pc1's (Control switches them; Hunt, Stop, Flag, Mark, Mode, Exit)")

    def say(self, text: str) -> None:
        line = f"{time.perf_counter() - self.t0:7.2f}s {text}"
        print(line, flush=True)
        self.pub.log(line)

    def status(self) -> None:
        self.pub.status(C.pack_status("serve", self.phase, keys_up=self.keys != "bot", mode=self.mode))

    def own(self, keys: str) -> None:
        if keys != self.keys:
            self.say(f"the keys: {self.keys} -> {keys}")
            self.keys = self.about["keys"] = keys
            self.pub.about(self.about)

    def go(self, phase: str) -> None:
        if phase != self.phase:
            self.say(f"phase: {self.phase} -> {phase}")
            self.phase = phase

    def command(self, kind: str, arg: str) -> bool:
        hunt = self.phase in ("hunting", "control")
        if kind == "control":
            on = {"on": True, "off": False}.get(arg, self.keys != "user")
            if hunt:
                self.go("control" if on else "hunting")
                self.own("user" if on else "bot")
            else:
                self.own("user" if on else "pc1")
            self.say(f"control {'on' if on else 'off'} ({arg or 'a switch'})")
        elif kind == "hunt" and self.phase == "observing":
            self.before = self.keys
            self.go("hunting")
            self.own("bot")
        elif kind == "stop" and hunt:
            self.go("observing")
            self.own(self.before)
        elif kind == "flag":
            self.flags += 1
            self.say(f"FLAG {self.flags}")
        elif kind == "mark" and self.phase == "observing":
            self.say("mark: (a stand-in: no node)")
        elif kind == "mode" and self.phase == "observing":
            self.mode = "platform" if self.mode == "auto" else "auto"
            self.say(f"mode: {self.mode}")
        elif kind == "quit":
            self.say("quit")
            return False
        else:
            self.say(f"{kind} {arg!r} dropped in {self.phase!r}")
        self.status()
        return True

    def snapshot(self) -> None:
        self.n += 1
        hunt = self.phase in ("hunting", "control")
        s = {"tick": self.n, "t": round(time.perf_counter() - self.t0, 4), "hunt": 1, "map": None,
             "map_name": "Henesys Hunting Ground II (a stand-in)", "character": "Neuralz",
             "mode": "COMBAT" if hunt else "OBSERVE", "mobs": 0,
             "ms": {"grab": None, "perceive": 9.0, "brain": 0.4 if self.phase == "hunting" else None, "total": 9.4,
                    "gap": 33.3},
             "parts": {"fit": 4.0}, "keys": [], "down": [], "flags": [], "u": None,
             **({"L": L_S, "age_ms": 3.1} if hunt else {})}
        self.pub.state(json.dumps(s).encode(), self.n)

    def run(self, seconds: float) -> None:
        end = time.perf_counter() + seconds if seconds else float("inf")
        go, next_t = True, time.perf_counter()
        try:
            while go and time.perf_counter() < end:
                self.pub.beat()
                for n, kind, arg, t_ns in self.pub.poll():
                    go = self.command(kind, arg) and go
                    self.pub.ack(n, t_ns)
                self.snapshot()
                next_t += LOOK_S
                time.sleep(max(0.0, next_t - time.perf_counter()))
        except KeyboardInterrupt:
            pass
        finally:
            self.go("gone")
            self.pub.status(C.pack_status("serve", "gone", True))
            self.pub.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--good-file", action="store_true", help="publish the character's file as reading (Character blue)")
    ap.add_argument("--seconds", type=float, default=0.0, help="end after S seconds (default: at quit or Ctrl+C)")
    ap.add_argument("--prefix", default=C.PREFIX)
    a = ap.parse_args()
    try:
        StandIn(a.prefix, a.good_file).run(a.seconds)
    except C.Taken:
        sys.exit("another program holds the channel (a serve, a record or a replay): end it first")


if __name__ == "__main__":
    main()
