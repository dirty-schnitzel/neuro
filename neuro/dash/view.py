"""What the dashboard shows, as data (PLAN-dashboard.md D3) - no Qt here. `View` reads the bot's blocks (channel.Reader)
and keeps what the widgets need beyond the last snapshot: the log's lines, the key presses, the last 300 ticks, the
last draw and the last shot. The models below (`status`, `combat`, `exp`, `tick`, `keys`) are exactly what each widget
paints: the widgets format nothing of their own, so `dump()` is what is on the screen (gate G2.2 compares it with the
run's ticks.jsonl).

EVERY VALUE COMES FROM THE BLOCKS: the snapshot (link.snapshot: a tick's record), the header (phase, program, keys up,
F10's mode, the heartbeat) and `about` (the character's file; a card hunt's `hunts` and `keys`). A card hunt's snapshot
(PLAN-card-hunt C4, the dashboard's step 10) is the host's plus `L` (s: the card's lateness, on the Status) and
`age_ms`; in the phase "control" the user plays, and Combat and EXP say so. Nothing is inferred that the bot did not say, with
three rules of reading, written here once:
- THE DRAWN OPTION: on a decision tick (the brain's `u.choices` holds Combat's draw) its `chosen` and `target`; kept,
  with its age, until the next draw.
- PLAYED: the acts the brain sent this tick (`u.acts`). "the drawn shot was not played" = a shot was drawn (its row
  is a shot's: it has `turn`) and no act of this tick casts (jump_shot, ground_shot, back_shot, held_shot, keep). A
  `turn` act is always the doubted facing's tap (combat.py `take`: a turning shot turns inside its own gesture).
- THE LAST SHOT: a drawn shot whose tick also sent a casting act.
"""
import json
import re
from collections import deque

CASTS = ("jump_shot", "ground_shot", "back_shot", "held_shot", "keep")
SIDE = {1: "right", -1: "left"}
PERIOD_MS = 1000 / 30
LATE_MS = 40.0                           # a gap over this = a late tick (D3)
HISTORY = 300
LINES = 5000
KEY_ROWS = 64
BUSY = ("starting up", "hunt starting", "hunt ending", "marking a platform", "lie detector", "siren",
        "recording ending")              # phases in which the bot does not poll (M1): a stale heartbeat is "busy"
OK_MS = 500.0
LINE_T = re.compile(r"\s*(\d+\.\d+s)\s(.*)", re.S)
# the Tick widget's groups of `parts` (the mock-up's): label, part names (None = every other one), colour
GROUPS = (("fit", ("fit",), "blue"), ("clouds", ("clouds",), "cyan"),
          ("scene, movers", ("scene", "scenecam", "movers"), "green"),
          ("tracker", ("tags", "world", "track", "us_players", "ours", "spawns", "hints"), "yellow"),
          ("other", None, "grey"), ("brain", "brain", "accent"))


def act_text(a: dict) -> str:
    """One act of the brain as the header says it."""
    k, side = a.get("act"), SIDE.get(a.get("side"), "")
    if k == "turn":
        return f"turn {side} (facing doubt)"
    if k == "walk":
        return f"walk {side}" if side else "walk stop"
    if k == "keep":
        return "keep the hold"
    if k == "tap":
        return "hide" if a.get("role") == "hide" else f"potion {a.get('role', '')}".strip()
    if k == "buff":
        return "buff " + a.get("role", "").partition(":")[2]
    if k in CASTS:
        return f"{k.replace('_', ' ')} {side}" + (" moving" if a.get("moving") else "")
    return str(k).replace("_", " ")


def split(line: str) -> tuple:
    """A log line -> (its time's text or "", the rest)."""
    m = LINE_T.match(line)
    return (m.group(1), m.group(2)) if m else ("", line.strip())


def fmt(v, nd: int = 2) -> str:
    return "-" if v is None else f"{v:.{nd}f}"


class View:
    def __init__(self, reader, mode: str = "window", keep_keys: bool = False):
        self.r, self.mode = reader, mode
        self.keys_seen = [] if keep_keys else None   # every key event taken (the test hook's)
        self.bot, self.about_d, self.snap = None, {}, None
        self.snap_t = 0.0                         # when the bot wrote it, perf_counter s
        self.lines = deque(maxlen=LINES)          # (number, time text, text)
        self.notes = 0                            # the dashboard's own lines among them (`note`)
        self.key_rows = deque(maxlen=KEY_ROWS)    # [key, t down, held s or None]
        self.lit = set()                          # keys lit on this snapshot: down now + every key pressed since
        self.ticks = deque(maxlen=HISTORY)        # (gap, perceive, brain) ms
        self.drawn = None                         # {name, target, t}
        self.shot = None                          # {name, target, t}
        self.hunt = None
        self.frame = None                         # (tick, time, picture) of the last new frame
        self.hole = ""                            # what the hole's picture lacks, said on the Status (app.py sets it)
        self.snaps = 0                            # snapshots taken
        self.attached = False

    # ---- reading
    def poll(self, frames: bool = False) -> set:
        """Everything new in the blocks. -> what changed: {"bot", "about", "snap", "lines", "frame"}."""
        if not self.r.attach():
            if self.attached is not False or self.bot is not None:
                self.bot = None
                return {"bot"}
            return set()
        self.attached = True
        out = {"bot"}
        b = self.r.bot()
        if b != self.bot:
            self.bot = b
        a = self.r.about()
        if a is not None and a != self.about_d:
            self.about_d = a
            out.add("about")
        s = self.r.state()
        if s is not None:
            self.snap_t = s[1] / 1e9
            self.take(json.loads(s[2]))
            out.add("snap")
        new = self.r.lines()
        self.lines.extend((k, *split(text)) for k, text in new)
        if new:
            out.add("lines")
        if frames:
            f = self.r.frame()
            if f is not None:
                self.frame = f
                out.add("frame")
        return out

    def note(self, text: str) -> None:
        """A line of the dashboard's own in the log (what became of the bot program it started: app.py)."""
        self.notes += 1
        self.lines.append((f"dash {self.notes}", *split(text)))

    def take(self, s: dict) -> None:
        """One snapshot."""
        self.snaps += 1
        hunt = s.get("hunt")
        if hunt != self.hunt or (self.snap and s.get("tick", 0) < self.snap.get("tick", 0)):
            self.hunt = hunt
            self.ticks.clear()
            self.drawn = self.shot = None
        self.lit = set(s.get("down") or ())
        for t, key, down in s.get("keys") or ():
            if self.keys_seen is not None:
                self.keys_seen.append([t, key, down])
            if down:
                self.lit.add(key)
                self.key_rows.append([key, t, None])
            else:
                row = next((r for r in reversed(self.key_rows) if r[0] == key and r[2] is None), None)
                if row is not None:
                    row[2] = round(t - row[1], 4)
        if not s.get("end"):
            ms = s.get("ms") or {}
            self.ticks.append((ms.get("gap"), ms.get("perceive"), ms.get("brain")))
        u = s.get("u") or {}
        ch = next((c for c in u.get("choices") or () if c.get("goal") == "combat"), None)
        if ch is not None:
            self.drawn = {"name": ch.get("chosen"), "target": ch.get("target"), "t": s.get("t"),
                          "context": ch.get("context")}
            row = next((o for o in u.get("options") or () if o.get("name") == ch.get("chosen")), None)
            if row is not None and "turn" in row and any(a.get("act") in CASTS for a in u.get("acts") or ()):
                self.shot = {"name": ch.get("chosen"), "target": ch.get("target"), "t": s.get("t")}
        self.snap = s

    def frame_t(self) -> float:
        """When the frame of the last snapshot's look arrived, perf_counter s (0: the bot does not say)."""
        s = self.snap or {}
        at = s.get("arrival") if s.get("arrival") is not None else s.get("t")
        return s["t0"] + at if s.get("t0") and at is not None else 0.0

    # ---- the models: exactly what each widget paints
    def status(self) -> dict:
        s, b, a = self.snap or {}, self.bot, self.about_d or {}
        live = b is not None and b.get("program") not in ("none",) and b.get("phase") not in ("gone", "none")
        if not live:
            pulse = ("no bot", "grey")
        elif b["age_ms"] < OK_MS:
            pulse = ("bot ok", "green")
        elif b["phase"] in BUSY:
            pulse = (f"bot busy: {b['phase']}", "accent")
        else:
            pulse = (f"bot not answering {b['age_ms'] / 1000:.0f} s", "red")
        u = s.get("u") or {}
        ms = s.get("ms") or {}
        tick_ms = ms.get("total")
        late = s.get("L")
        return {"map": s.get("map_name") or "-", "character": s.get("character") or a.get("character") or "-",
                "phase": (b or {}).get("phase", "none") if live else "no bot", "program": (b or {}).get("program"),
                "mode": self.mode, "pulse": pulse[0], "pulse_colour": pulse[1],
                "run": f"run {s['t']:.1f} s" if s.get("t") is not None else "run -",
                "tick": f"tick {tick_ms:.0f} ms" if tick_ms is not None else "tick -",
                "brain": f"brain {u['ms']:.2f} ms" if u.get("ms") is not None else "brain -",
                "mobs": f"mobs tracked {s['mobs']}" if s.get("mobs") is not None else "mobs tracked -",
                "late": f"L {late * 1000:.0f} ms" if isinstance(late, (int, float)) else "", "hole": self.hole}

    def no_brain(self) -> str:
        """No brain runs now - a card program that only observes or records (D6), or the user has the keys (the phase
        "control"): Combat's and EXP's words then; "" otherwise (a card hunt is shown as the host's)."""
        b, a = self.bot, self.about_d or {}
        if b and b.get("phase") == "control":
            return "control: the user plays"
        if not b or not a.get("card") or b.get("phase") in ("gone", "none"):
            return ""
        if a.get("hunts") and b.get("phase") in ("hunt starting", "hunting", "paused", "hunt ending"):
            return ""
        return {"serve": "observing: no brain", "record": "recording: no brain"}.get(b.get("program"), "")

    def exp(self) -> dict:
        e = (self.snap or {}).get("exp") or {}
        f = lambda v: "-" if v is None else f"{v:,.0f}"        # noqa: E731
        return {"hour": f(e.get("hour")), "last5": f(e.get("last5")), "total": f(e.get("total")),
                "note": self.no_brain()}

    def tick(self) -> dict:
        s = self.snap or {}
        ms, parts = s.get("ms") or {}, s.get("parts") or {}
        used = {k for _, ks, _ in GROUPS if isinstance(ks, tuple) for k in ks}
        groups = []
        for label, ks, col in GROUPS:
            if ks == "brain":
                v = ms.get("brain")
            elif ks is None:
                v = sum(v for k, v in parts.items() if k not in used and isinstance(v, (int, float)))
            else:
                v = sum(parts.get(k, 0) or 0 for k in ks)
            groups.append((label, round(v or 0.0, 1), col))
        work = None if ms.get("perceive") is None else ms["perceive"] + (ms.get("brain") or 0)
        hist = [(g, p, b) for g, p, b in self.ticks]
        late = [g for g, _, _ in hist if g is not None and g > LATE_MS]
        return {"groups": groups, "work": "-" if work is None else f"{work:.1f} of {PERIOD_MS:.1f} ms",
                "history": hist, "late": len(late),
                "line": (f"last {len(hist) / 30:.0f} s: {len(late)} late, longest "
                         f"{max((g for g, _, _ in hist if g is not None), default=0):.0f} ms")}

    def keys(self) -> dict:
        rows = [(k, "down" if held is None else f"{held * 1000:.0f} ms") for k, _, held in self.key_rows]
        return {"lit": sorted(self.lit), "rows": rows}

    def combat(self) -> dict:
        words = self.no_brain()
        if words:
            return {"head": [words], "rows": [], "decided": False, "if_now": False, "drawn": None, "now": [],
                    "last_shot": "", "has_u": False}
        s = self.snap or {}
        u = s.get("u") or {}
        cg = (u.get("goals") or {}).get("combat") or {}
        terms = cg.get("terms") or {}
        opts = u.get("options") or []
        choice = next((c for c in u.get("choices") or () if c.get("goal") == "combat"), None)
        decided = choice is not None
        best_v = max(opts, key=lambda o: o["V"])["name"] if opts and all(o.get("V") is not None for o in opts) else None
        top_u = max(opts, key=lambda o: o["u"])["name"] if opts and all(o.get("u") is not None for o in opts) else None
        dn = self.drawn
        rows = []
        for o in opts:
            marks = [m for m, on in (("best V", o["name"] == best_v), ("top u", o["name"] == top_u),
                                     ("drawn", dn is not None and o["name"] == dn["name"])) if on]
            rows.append({"name": o["name"], "target": "-" if o.get("target") is None else str(o["target"]),
                         "gain": fmt(o.get("gain")), "secs": fmt(o.get("secs")), "V": fmt(o.get("V")),
                         "habit": fmt(o.get("habit"), 3), "u": fmt(o.get("u")), "p": fmt(o.get("p"), 3),
                         "p_value": o.get("p") or 0.0, "u_value": o.get("u"), "marks": marks})
        acts = [a for a in u.get("acts") or () if a.get("goal", "combat") == "combat"]
        played = ", ".join(act_text(a) for a in acts) or "nothing"
        drawn_row = next((o for o in opts if choice and o["name"] == choice.get("chosen")), None)
        not_played = bool(decided and drawn_row is not None and "turn" in drawn_row
                          and not any(a.get("act") in CASTS for a in acts))
        state = terms.get("state") or "-"
        head = [f"Combat: {state}", f"played: {played}"]
        if not_played:
            head.append("the drawn shot was not played")
        age = None if dn is None or s.get("t") is None or dn.get("t") is None else s["t"] - dn["t"]
        turned = terms.get("turned") or []
        box = terms.get("box")
        appr = terms.get("approach")
        now = [("state", state), ("G (its score)", fmt(cg.get("G"))),
               ("facing", SIDE.get(terms.get("facing"), "-")),
               ("turn mark", ", ".join(map(str, turned)) if turned else "none"),
               ("box [left, right]", "-" if box is None else f"[{box[0]}, {box[1]}]"),
               ("free at", "-" if terms.get("free_at") is None else f"{terms['free_at']:.3f} s"),
               ("walk / hold", f"{terms.get('walk', '-')} / {terms.get('hold', '-')}"),
               ("approach", "-" if appr is None else str(appr)),
               ("dry / no MP", f"{terms.get('dry', '-')} / {terms.get('no_mp', '-')}"),
               ("context", (choice or {}).get("context") or (dn or {}).get("context") or "-"),
               ("rho", fmt(u.get("rho"), 3)), ("acts sent", played)]
        sh = self.shot
        last = ("last shot: none yet" if sh is None else
                f"last shot: {sh['name']} at {'-' if sh['target'] is None else sh['target']}, "
                f"{(s.get('t') or sh['t']) - sh['t']:.1f} s ago")
        return {"head": head, "rows": rows, "decided": decided, "if_now": bool(opts) and not decided,
                "drawn": None if dn is None else {"name": dn["name"], "target": dn["target"],
                                                  "age": None if age is None else round(age, 2), "now": decided},
                "now": now, "last_shot": last, "has_u": bool(u)}

    def log(self) -> list:
        return list(self.lines)

    def dump(self) -> dict:
        """The test hook: what every data widget shows now."""
        return {"tick": (self.snap or {}).get("tick"), "status": self.status(), "combat": self.combat(),
                "exp": self.exp(), "tick_w": {k: v for k, v in self.tick().items() if k != "history"},
                "keys": self.keys()}
