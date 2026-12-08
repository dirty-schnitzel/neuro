"""The execution layer (PLAN-motor.md): `clock.py` the key clock, `motor.py` the Motor - the brain's one door to
the keys. `--motor new` (run / serve / goto) puts the Motor where the KeyDriver (runtime/keys.py) is; the default
stays the KeyDriver until PLAN-utility's switch."""


def make_driver(cfg, kb, hz, t0: float = 0.0, out=None):
    """The hunt's key driver, started: the Motor (`cfg.motor.use` = "new"; its keys -> `out`/keys.jsonl on the
    clock that starts at `t0`) or today's KeyDriver."""
    if cfg.motor.use == "new":
        from .. import keyboard
        from .motor import Motor
        return Motor(kb.send, kb.focused, hz, cfg.humanize, link=keyboard.sender(), mcfg=cfg.motor, t0=t0,
                     log_path=None if out is None else out / "keys.jsonl").start()
    from ..runtime.keys import KeyDriver
    return KeyDriver(kb.send, kb.focused, hz, cfg.humanize).start()
