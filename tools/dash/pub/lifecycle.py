"""The Windows facts of the dashboard link (tools/dash/pub/publisher.py, reader.py), settled by test. CPU only,
nothing pressed, no game. Uses its own block names (prefix "neuro.dash.test.<pid>"), never the real ones.

    C:\\Users\\Yoav\\dev\\neuro\\.venv\\Scripts\\python.exe tools\\dash\\pub\\lifecycle.py

  A  the dashboard starts BEFORE the bot: how long until it attaches once the bot appears (retry 0.5 s)
  B  the bot is KILLED (TerminateProcess) while the reader is attached: does the block stay readable, does the
     heartbeat go stale, does the name stay, does a NEW bot get the name (create -> reuse), does the reader see
     the restart and the log numbering go on
  C  the reader closes after the bot died: is the name gone (nothing holds it)
  D  the dashboard (cmd writer) is killed: does the bot keep running, does a new dashboard reuse the cmd block the
     bot kept alive, are its commands acted on (and none from before the bot attached)
  E  integrity levels: a High (elevated) creator and a Medium reader / writer, and the reverse. The Medium side is
     started with a copy of explorer.exe's token (CreateProcessWithTokenW: Medium, Administrators deny-only - a
     normal non-elevated process; no UAC prompt). Skipped (said so) when this process is not High.
  F  clicks made while no bot runs: 3 s before it starts (skipped) and 0.3 s before (acted on)
Output: F:\\dev\\maple-corpus\\work\\dashboard-plan\\pub\\lifecycle.json
"""
import ctypes
import ctypes.wintypes as wt
import json
import mmap
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\pub")
PY = sys.executable


def integrity():
    """This process's integrity level RID (0x3000 High, 0x2000 Medium)."""
    adv = ctypes.WinDLL("advapi32", use_last_error=True)
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetCurrentProcess.restype = wt.HANDLE
    adv.OpenProcessToken.argtypes = [wt.HANDLE, wt.DWORD, ctypes.POINTER(wt.HANDLE)]
    adv.GetTokenInformation.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD)]
    adv.GetSidSubAuthorityCount.argtypes = [ctypes.c_void_p]
    adv.GetSidSubAuthority.argtypes = [ctypes.c_void_p, wt.DWORD]
    tok = wt.HANDLE()
    adv.OpenProcessToken(k32.GetCurrentProcess(), 0x0008, ctypes.byref(tok))
    n = wt.DWORD()
    adv.GetTokenInformation(tok, 25, None, 0, ctypes.byref(n))
    buf = ctypes.create_string_buffer(n.value)
    adv.GetTokenInformation(tok, 25, buf, n, ctypes.byref(n))
    sid = ctypes.cast(buf, ctypes.POINTER(ctypes.c_void_p))[0]
    adv.GetSidSubAuthorityCount.restype = ctypes.POINTER(ctypes.c_ubyte)
    adv.GetSidSubAuthority.restype = ctypes.POINTER(wt.DWORD)
    cnt = adv.GetSidSubAuthorityCount(ctypes.c_void_p(sid))[0]
    return adv.GetSidSubAuthority(ctypes.c_void_p(sid), cnt - 1)[0]


# ------------------------------------------------------------------ child roles
def role_bot(prefix, seconds, tag):
    from publisher import Publisher
    p = Publisher(prefix, always_frame=True)
    import numpy as np
    img = np.zeros((768, 1366, 3), np.uint8)
    created = {k: b.created for k, b in p.b.items()}
    print(json.dumps({"bot": tag, "pid": os.getpid(), "created": created, "log_start": p.line_n}), flush=True)
    p.log(f"bot {tag} up")
    t_end = time.perf_counter() + seconds
    tick = 0
    acted = []
    while time.perf_counter() < t_end:
        tick += 1
        img[0, 0, 0] = tick % 256
        p.frame(img, tick)
        p.state(json.dumps({"tick": tick, "bot": tag}).encode(), tick)
        for n, kind, arg, t_ns in p.poll(tick):
            acted.append([n, kind, arg])
            p.log(f"bot {tag} acted on {n} {kind} {arg}")
            p.ack(n)
        if tick % 30 == 0:
            p.log(f"bot {tag} tick {tick}")
        time.sleep(1 / 30)
    print(json.dumps({"bot": tag, "acted": acted, "ticks": tick}), flush=True)


def role_dash(prefix, seconds, sends):
    from reader import Dashboard
    d = Dashboard(prefix)
    start_n = d.n
    print(json.dumps({"dash": os.getpid(), "created": d.blk.created, "start_n": start_n}), flush=True)
    t_end = time.perf_counter() + seconds
    sent = []
    nxt = time.perf_counter() + 0.5
    while time.perf_counter() < t_end:
        d.beat(True)
        if sends and time.perf_counter() >= nxt:
            sent.append(d.send("mark", f"from dash {os.getpid()}"))
            nxt += 0.5
            sends -= 1
        time.sleep(1 / 60)
    print(json.dumps({"dash": os.getpid(), "sent": sent}), flush=True)


def role_probe(name, mode, out):
    """Open `name` (mode r / w) or create it (c), write the result JSON to `out`, then (c) hold it 6 s."""
    from publisher import Block
    res = {"name": name, "mode": mode, "integrity": hex(integrity()), "pid": os.getpid()}
    try:
        if mode == "c":
            b = Block(name, 4096, create=True)
            b.buf[100:105] = b"MEDIU"
            res["ok"] = True
            res["created"] = b.created
        else:
            b = Block(name, 4096, readonly=(mode == "r"))
            res["read"] = bytes(b.buf[100:105]).decode("latin1")
            if mode == "w":
                b.buf[200:205] = b"WROTE"
            res["ok"] = True
    except Exception as e:                     # noqa: BLE001 - the result is the error
        res["ok"] = False
        res["error"] = f"{type(e).__name__}: {e}"
    Path(out).write_text(json.dumps(res), encoding="utf-8")
    if mode == "c" and res["ok"]:
        time.sleep(6)


# ------------------------------------------------------------------ the orchestration
def spawn(*args):
    return subprocess.Popen([PY, str(HERE / "lifecycle.py"), *map(str, args)], stdout=subprocess.PIPE, text=True)


def exists(name):
    import _winapi
    try:
        _winapi.CloseHandle(_winapi.OpenFileMapping(_winapi.FILE_MAP_READ, False, name))
        return True
    except FileNotFoundError:
        return False


def first_line(p):
    return json.loads(p.stdout.readline())


def test_abc(prefix):
    from reader import Reader
    r = Reader(prefix, retry_s=0.5)
    res = {}
    t0 = time.perf_counter()
    attached_before = r.attach()
    bot1 = spawn("bot", prefix, 30, "one")
    t_spawn = time.perf_counter()
    info1 = first_line(bot1)
    t_up = time.perf_counter()
    while not r.attach():
        time.sleep(0.01)
    t_att = time.perf_counter()
    res["A"] = {"attached_before_bot": attached_before, "bot_created_blocks": info1["created"],
                "spawn_to_bot_up_s": round(t_up - t_spawn, 3), "bot_up_to_reader_attached_s": round(t_att - t_up, 3),
                "retry_s": 0.5}
    lines = []
    time.sleep(2.0)
    st = r.state()
    lines += r.lines()
    alive1 = r.bot()
    bot1.kill()                                          # TerminateProcess: no close, no unlink
    bot1.wait()
    t_kill = time.perf_counter()
    time.sleep(1.5)
    alive_after = r.bot()
    st_after = r.state()                                 # no new snapshot: None; the old one still readable?
    import struct as _s
    last_json = bytes(r.b["state"].buf[64:64 + _s.unpack_from("<I", r.b["state"].buf, 40)[0]]).decode()
    res["B"] = {"before_kill": {"alive": alive1[0], "hb_age_ms": round(alive1[3], 1), "state": st[2].decode() if st else None},
                "1.5s_after_kill": {"alive": alive_after[0], "hb_age_ms": round(alive_after[3], 1),
                                    "new_snapshot": st_after is not None, "last_snapshot_still_readable": last_json,
                                    "names_exist": {k: exists(f"{prefix}.{k}") for k in ("frame", "state", "log", "cmd")}}}
    bot2 = spawn("bot", prefix, 4, "two")
    info2 = first_line(bot2)
    time.sleep(1.5)
    st2 = r.state()
    lines += r.lines()
    res["B"]["new_bot"] = {"created_blocks": info2["created"], "log_numbering_starts_after": info2["log_start"],
                           "reader_saw_restart": r.restarts, "state_after_restart": st2[2].decode() if st2 else None,
                           "alive": r.bot()[0]}
    bot2.wait()
    nums = [n for n, _, _ in lines + r.lines()]
    res["B"]["log_lines_read"] = len(nums)
    res["B"]["log_numbers_contiguous"] = nums == list(range(nums[0], nums[0] + len(nums))) if nums else None
    res["B"]["log_lost"] = r.lost_lines
    res["B"]["log_first_last"] = [nums[0], nums[-1]] if nums else None
    time.sleep(0.2)
    res["C"] = {"bot_gone_reader_holding_names_exist": {k: exists(f"{prefix}.{k}") for k in ("frame", "state", "log")}}
    r.close()
    res["C"]["reader_closed_names_exist"] = {k: exists(f"{prefix}.{k}") for k in ("frame", "state", "log")}
    return res


def test_d(prefix):
    bot = spawn("bot", prefix, 9, "D")
    first_line(bot)
    d1 = spawn("dash", prefix, 2.2, 3)
    i1 = first_line(d1)
    time.sleep(1.2)
    d1.kill()                                            # killed mid-way: maybe fewer than 3 sent
    d1.wait()
    time.sleep(0.5)
    cmd_exists = exists(f"{prefix}.cmd")
    d2 = spawn("dash", prefix, 3, 3)
    i2 = first_line(d2)
    s2 = json.loads(d2.stdout.readline())
    d2.wait()
    b_end = json.loads(bot.stdout.readline())
    bot.wait()
    return {"dash1": i1, "after_dash1_killed_cmd_exists (bot holds it)": cmd_exists, "dash2": i2, "dash2_sent": s2["sent"],
            "bot_acted": b_end["acted"], "bot_ticks": b_end["ticks"], "bot_survived": bot.returncode == 0}


def explorer_token():
    """A primary token copied from the user's explorer.exe (Medium, the normal non-elevated token: Administrators
    deny-only) - what a dashboard started from the desktop gets. Needs SeImpersonatePrivilege (an elevated admin
    has it); no UAC prompt."""
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq explorer.exe", "/FO", "CSV", "/NH"], capture_output=True,
                         text=True).stdout.strip().splitlines()
    pid = int(out[0].split('","')[1])
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    adv = ctypes.WinDLL("advapi32", use_last_error=True)
    k32.OpenProcess.restype = wt.HANDLE
    k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
    adv.OpenProcessToken.argtypes = [wt.HANDLE, wt.DWORD, ctypes.POINTER(wt.HANDLE)]
    adv.DuplicateTokenEx.argtypes = [wt.HANDLE, wt.DWORD, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                     ctypes.POINTER(wt.HANDLE)]
    hp = k32.OpenProcess(0x1000, False, pid)
    tok, dup = wt.HANDLE(), wt.HANDLE()
    if not hp or not adv.OpenProcessToken(hp, 0x000B, ctypes.byref(tok)):
        raise OSError(ctypes.get_last_error(), "OpenProcess / OpenProcessToken on explorer.exe")
    if not adv.DuplicateTokenEx(tok, 0x02000000, None, 2, 1, ctypes.byref(dup)):
        raise OSError(ctypes.get_last_error(), "DuplicateTokenEx")
    return dup, pid


class STARTUPINFO(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("lpReserved", wt.LPWSTR), ("lpDesktop", wt.LPWSTR), ("lpTitle", wt.LPWSTR),
                ("dwX", wt.DWORD), ("dwY", wt.DWORD), ("dwXSize", wt.DWORD), ("dwYSize", wt.DWORD),
                ("dwXCountChars", wt.DWORD), ("dwYCountChars", wt.DWORD), ("dwFillAttribute", wt.DWORD),
                ("dwFlags", wt.DWORD), ("wShowWindow", wt.WORD), ("cbReserved2", wt.WORD),
                ("lpReserved2", ctypes.c_void_p), ("hStdInput", wt.HANDLE), ("hStdOutput", wt.HANDLE),
                ("hStdError", wt.HANDLE)]


class PROCINFO(ctypes.Structure):
    _fields_ = [("hProcess", wt.HANDLE), ("hThread", wt.HANDLE), ("dwProcessId", wt.DWORD), ("dwThreadId", wt.DWORD)]


def run_medium(args, out, wait_s=10.0):
    """Run this script with `args` under explorer's token; its answer is the JSON it writes to `out`."""
    dup, epid = explorer_token()
    adv = ctypes.WinDLL("advapi32", use_last_error=True)
    adv.CreateProcessWithTokenW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPCWSTR, wt.LPWSTR, wt.DWORD, ctypes.c_void_p,
                                            wt.LPCWSTR, ctypes.POINTER(STARTUPINFO), ctypes.POINTER(PROCINFO)]
    cmd = f'"{PY}" "{HERE / "lifecycle.py"}" ' + " ".join(f'"{a}"' for a in args)
    si, pi = STARTUPINFO(), PROCINFO()
    si.cb = ctypes.sizeof(si)
    buf = ctypes.create_unicode_buffer(cmd)
    if not adv.CreateProcessWithTokenW(dup, 0, None, buf, 0x08000000, None, str(HERE), ctypes.byref(si),
                                       ctypes.byref(pi)):
        return {"ok": None, "error": f"CreateProcessWithTokenW failed: {ctypes.get_last_error()}"}
    t_end = time.time() + wait_s
    while time.time() < t_end:
        if Path(out).exists():
            time.sleep(0.2)
            return json.loads(Path(out).read_text(encoding="utf-8"))
        time.sleep(0.1)
    return {"ok": None, "error": "no answer from the Medium child in time"}


def test_e(prefix):
    il = integrity()
    res = {"this_process_integrity": hex(il)}
    if il < 0x3000:
        res["skipped"] = "this process is not High: the High -> Medium case is UNTESTED"
        return res
    from publisher import Block
    tmp = OUT / "probe"
    tmp.mkdir(parents=True, exist_ok=True)
    hi = Block(f"{prefix}.hi", 4096, create=True)        # High creates; Medium opens read-only, then read-write
    hi.buf[100:105] = b"HIGH!"
    for mode in ("r", "w"):
        out = tmp / f"med_open_{mode}.json"
        out.unlink(missing_ok=True)
        res[f"medium_opens_high_block_{mode}"] = run_medium(["probe", f"{prefix}.hi", mode, out], out)
    res["high_block_after"] = bytes(hi.buf[200:205]).decode("latin1")
    out = tmp / "med_create.json"
    out.unlink(missing_ok=True)
    res["medium_creates"] = run_medium(["probe", f"{prefix}.med", "c", out], out)
    for mode in ("r", "w"):                               # High opens the Medium's block (held 6 s by the child)
        try:
            b = Block(f"{prefix}.med", 4096, readonly=(mode == "r"))
            got = bytes(b.buf[100:105]).decode("latin1")
            if mode == "w":
                b.buf[300:305] = b"HIWRT"
            res[f"high_opens_medium_block_{mode}"] = {"ok": True, "read": got}
            b.close()
        except Exception as e:                          # noqa: BLE001
            res[f"high_opens_medium_block_{mode}"] = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    hi.close()
    return res


def test_f(prefix):
    """Clicks made while no bot runs: one 3.0 s before the bot starts (stale: must NOT be acted on), one 0.3 s before
    (must be acted on - the bot looks for the cmd block once a second and finds it after it was clicked)."""
    from reader import Dashboard, Reader
    d = Dashboard(prefix)
    old = d.send("hunt", "3 s before the bot")
    t_end = time.perf_counter() + 2.7
    while time.perf_counter() < t_end:
        d.beat(False)
        time.sleep(0.02)
    new = d.send("stop", "0.3 s before the bot")
    time.sleep(0.3)
    bot = spawn("bot", prefix, 3, "F")
    first_line(bot)
    t_end = time.perf_counter() + 3.3
    while time.perf_counter() < t_end:
        d.beat(False)
        time.sleep(0.02)
    acted = json.loads(bot.stdout.readline())["acted"]
    bot.wait()
    d.close()
    return {"sent_stale": old, "sent_fresh": new, "bot_acted": acted}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "bot":
        return role_bot(sys.argv[2], float(sys.argv[3]), sys.argv[4])
    if len(sys.argv) > 1 and sys.argv[1] == "dash":
        return role_dash(sys.argv[2], float(sys.argv[3]), int(sys.argv[4]))
    if len(sys.argv) > 1 and sys.argv[1] == "probe":
        return role_probe(sys.argv[2], sys.argv[3], sys.argv[4])
    OUT.mkdir(parents=True, exist_ok=True)
    prefix = f"neuro.dash.test.{os.getpid()}"
    res = {"python": sys.version.split()[0], "prefix": prefix}
    res.update(test_abc(prefix + ".abc"))
    res["D"] = test_d(prefix + ".d")
    res["E"] = test_e(prefix + ".e")
    res["F"] = test_f(prefix + ".f")
    (OUT / "lifecycle.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
