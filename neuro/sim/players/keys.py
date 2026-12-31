"""THE USER'S KEYS: what a key of his means for the character he plays, from the character's own profile (profiles/<name>.toml), as the Motor has it (motor/gestures.py `roles_of`;
that one cannot be loaded here, it stands beside what presses keys)."""

# Windows' virtual key codes -> the names the profiles use
NAMES = {0x10: "shift", 0x11: "ctrl", 0x12: "alt", 0x20: "space", 0x0D: "enter", 0x1B: "esc", 0x09: "tab", 0x08: "backspace", 0x2D: "insert", 0x2E: "delete", 0x24: "home", 0x23: "end",
         0x21: "pageup", 0x22: "pagedown", 0x25: "left", 0x26: "up", 0x27: "right", 0x28: "down", 0xC0: "`", 0xBD: "-", 0xBB: "=", 0xDB: "[", 0xDD: "]", 0xBA: ";", 0xDE: "'", 0xDC: "\\",
         0xBC: ",", 0xBE: ".", 0xBF: "/", **{c: chr(c).lower() for c in (*range(0x30, 0x3A), *range(0x41, 0x5B))}, **{0x70 + i: f"f{i + 1}" for i in range(12)}}
CODES = {name: code for code, name in NAMES.items()}
ARROWS = ("left", "right", "up", "down")


def roles(prof) -> dict:
    """key name -> role (world.py `key`), and the ones the world has no answer to yet: `basic` the plain throw, `hide`, `loot`."""
    out = {k: k for k in ARROWS}                                                # role -> key, as the profile lists them
    for s in prof.skills:
        if s.key:
            role = f"buff:{s.name}" if s.use == "buff" else "hide" if s.use == "hide" else "attack" if s.use == "single" and "attack" not in out else f"skill:{s.name}"
            out[role] = s.key
    for b in prof.basic_actions:
        out["basic" if b.name == "attack" else b.name] = b.key
    for i in prof.items:
        role, n = i.use, 2
        while role in out:
            role, n = f"{i.use}:{n}", n + 1
        out[role] = i.key
    return {key: role for role, key in out.items()}
