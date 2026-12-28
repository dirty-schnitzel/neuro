"""Is a hunt or a recording on? (Asked by the gates' tools before they measure. What this file did besides, the old simulator's times on a quiet PC, is in git until 2026-12-28.)"""
import subprocess


def hunting() -> bool:
    out = subprocess.run(["wmic", "process", "where", "name like 'python%'", "get", "commandline"], capture_output=True, text=True).stdout if False else subprocess.run(
        ["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ForEach-Object CommandLine"], capture_output=True, text=True).stdout
    return any(f"-m neuro {w}" in out for w in ("play", "serve", "run", "record", "watch", "goto")) or "d_play.py" in out
