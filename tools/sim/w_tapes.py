"""W: the folder of the measurements before the engine was built, and a worker's idle priority. (The keys of the old simulator's runs were made here: git, until 2026-12-28.)"""
import ctypes
from pathlib import Path

OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\w")


def idle() -> None:
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)
