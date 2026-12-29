"""Key output through an Arduino Leonardo: the board is a real USB keyboard for the PC its USB plug is in.

`--arduino PORT` (run / serve / goto) puts a `Leonardo` behind `keyboard._send`: every key the bot sends leaves
through the board instead of SendInput; nothing else changes. The firmware is `firmware/leonardo_hid` (branch
`second-pc`, PLAN-second-pc.md); its protocol:

    command, 6 bytes:  0xA5  op  a  b  seq  xor        answer, 8 bytes:  0x5A  seq  status  micros (4)  xor
    'D' / 'U' a = key code   'R' release everything   'H' heartbeat   'T' a = 0 at once / 1 on a tick of b x 0.5 ms

What differs from SendInput, and why:
- a key-down for a key that is already down is not sent: the KeyDriver repeats a held key itself, a real
  keyboard is repeated by Windows (its own delay and rate);
- the firmware lets go of everything when no command came for 1 s (its dead-man), so a heartbeat is sent while
  the bot is quiet (by this module's own thread; while the Motor has keys to send, `own_beat` is False and the
  heartbeat is `beat()`, called from the hunt loop's `motor.tick` - PLAN-motor E2: a loop that hangs must not
  keep the board fed); when the dead-man fires all the same, what we believed down is forgotten;
- the board must answer: at start-up `R` and `T` must be answered within `start_s` or the constructor raises (a
  wrong port, the TX / RX wires, the Leonardo's own USB plug out - the adapter takes the bytes all the same);
- a link that fails never raises into the key thread: `ok` turns False when a write fails (the adapter's cable
  out) or when no answer at all came for `answer_s` after a command (the board unplugged, reset or silent), and
  `Keyboard.focused` then says "not focused", which pauses the hunt and releases everything, as a lost window
  does; the forwarder lets every key through again (forward.py). It does not come back: restart serve;
- IT IS ASKED AGAIN FIRST (`_doubt`; PLAN-utility step 5b: one hunt ended by 322 ms of silence, its answers came
  217-401 ms late): no answer for `answer_s` = `unsure`. Everything is let go of - `R`, written again every
  `AGAIN_S`, and nobody is believed to hold a key (`on_doubt`, `doubts`) - and no key-down goes out until one of
  these `R` is answered: whatever was written before it has then been done, and after it every key is up. No answer
  to them for `retry_s` (config Motor `link_retry_s`): the link is lost, as above. A port that fails is lost at once;
- a lost link says what kind of loss it was: the commands left open and their age, and then the board is asked
  once more, past the lost flag, with `R` (`_probe`: a board that still hears lets go of every key at once). An
  answer whose clock ran on = the board was there (busy, or an answer lost on the wire; a late answer to an open
  command = busy); a clock that started again = the board was reset or lost its power; nothing = off, or a wire;
- a key command the firmware refuses (a seventh key down, its queue full) is taken back: the owner's set forgets
  it and `on_drop` tells the forwarder its key will not come back.

Two owners of keys: the bot (`send`, by name, `down`) and the user's own keyboard forwarded through the board
(`send_code`, by code, `user`; forward.py). Neither releases a key the other holds, and the bot's `release_all`
leaves the user's keys down. Three threads change who holds what (the bot's key thread, the forwarder's hook, the
reader on a dead-man): each change, with its `on_key` and its write, is one step under `keys`, the lock the
forwarder decides under too - so the hook never sees a key that left `down` but is not yet announced.

Every command written is told to `on_write(op, a, by)` (card/hands.py: board.jsonl), `by` = who made it: `bot`
(`send`, `release_all`), `user` (`send_code`), the caller's word for `all_up`, `beat`, `start`, `close`.
"""
from __future__ import annotations

import threading
import time

from .config import Motor as MotorCfg

SOF_CMD, SOF_ANS, DEADMAN = 0xA5, 0x5A, 0xDD
AGAIN_S = 0.1                           # an unsure board is told `R` this often

# the bot's key names (keyboard.SCAN / EXTENDED) -> the Arduino Keyboard library's codes
CODES = {"shift": 0x81, "ctrl": 0x80, "alt": 0x82, "space": 0x20, "enter": 0xB0, "esc": 0xB1,
         "left": 0xD8, "right": 0xD7, "up": 0xDA, "down": 0xD9, "home": 0xD2, "end": 0xD5,
         "pageup": 0xD3, "pagedown": 0xD6, "insert": 0xD1, "delete": 0xD4}
CODES.update({c: ord(c) for c in "1234567890qwertyuiopasdfghjklzxcvbnm"})
CODES.update({f"f{i + 1}": 0xC2 + i for i in range(10)})


def frame(op: str, a: int = 0, b: int = 0, seq: int = 0) -> bytes:
    f = bytes([SOF_CMD, ord(op), a & 0xFF, b & 0xFF, seq & 0xFF])
    x = 0
    for v in f:
        x ^= v
    return f + bytes([x])


class Leonardo:
    def __init__(self, port: str, tick_ms: float = 0.0, baud: int = 115200, serial_port=None, threads: bool = True,
                 heartbeat_s: float = 0.25, answer_s: float = 0.3, start_s: float = 1.0, clock=time.perf_counter,
                 say=print, probe_s: float = 1.0, retry_s: float | None = None):
        """`tick_ms` 0 = the firmware sends each key at once; else on its own clock of that period (7.5 = the
        user's keyboard). `answer_s`: no answer for this long after a command = the board is asked again (an answer takes
        ~2 ms, ~10 on the 7.5 ms tick: docs/arduino.md), for `retry_s` (None: the config's; 0: not at all), then
        the link is lost. `probe_s`: how long a lost link waits for the board's
        answer when it asks once more (`_probe`). `serial_port` / `threads=False` / `clock`: tests (without
        the reader thread, answers are read when `ok` is asked)."""
        if serial_port is None:
            import serial
            serial_port = serial.Serial(port, baud, timeout=0.1, write_timeout=0.5)
        self.ser, self.port, self.say, self.tick_ms = serial_port, port, say, tick_ms
        self.clock, self.answer_s = clock, answer_s
        self.lock = threading.Lock()           # the serial line: one frame at a time
        self.keys = threading.RLock()          # who holds which key (`down`, `user`); taken before `lock`, never after
        self.down: set = set()                 # the bot's keys, by name
        self.user: set = set()                 # the user's own keys, by code (forward.py)
        self.on_key = None                     # called (code, up) for every key event the board is told to make
        self.on_drop = None                    # called (code, up) for one of them the firmware refused
        self.on_reset = None                   # called () when the firmware's dead-man let go of everything
        self.on_doubt = None                   # called () when every key is let go of and the board asked again
        self.on_write = None                   # called (op, a, by) for every command written (under `lock`)
        self.retry_s = MotorCfg().link_retry_s if retry_s is None else retry_s
        self.doubts = 0                        # times the board was asked again: every key was let go of
        self._doubt_t = self._asked_t = self._quiet_t = None   # unsure since; `R` written last; silent since
        self._asked: set = set()               # ... and the seqs of these `R`
        self.seq = 0
        self._ok, self.error = True, ""
        self.sent = self.answered = self.refused = self.deadman = 0
        self.last_write = 0.0
        self._unanswered = None                # when the first command since the last answer was written
        self._keyseq: dict = {}                # seq -> (code, up) of a key command not answered yet
        self._open: dict = {}                  # seq -> (op, a, when written) of every command not answered yet
        self.last_answer, self.last_micros = clock(), None     # the last answer: when, and the board's clock in it
        self.after = ""                        # a lost link: what the board said when asked once more (`_probe`)
        self.probe_s, self._probing, self._probed = probe_s, threading.Lock(), False
        self._port_dead = False                # the port itself failed: nothing to ask
        self._lost_at, self._late = 0.0, []    # when the link was lost; the ages of answers that came after
        self._probe_seq, self._probe_answer, self._probe_got = None, None, threading.Event()
        self._buf = b""
        self.heartbeat_s = heartbeat_s
        self.own_beat = True                   # False: the heartbeat comes from `beat()` (motor.tick), not this thread
        self._stop = threading.Event()
        self._threads = []
        if threads:
            self._spawn(self._read_loop)
        self._write("R", by="start")
        self._write("T", 1 if tick_ms else 0, round(tick_ms * 2) if tick_ms else 15, by="start")
        end = time.perf_counter() + start_s
        while self.answered + self.refused < 2 and self._ok and time.perf_counter() < end:
            if threads:
                time.sleep(0.005)
            else:
                self._read_once()
        if self.answered + self.refused < 2:
            why = self.error or (f"no answer from the board within {start_s:g} s (its USB plug, the TX / RX wires: "
                                 f"TX to pin 0 is no answer, or not the adapter's port)")
            self._stop.set()
            for t in self._threads:
                t.join(0.5)
            try:
                self.ser.close()
            except Exception:
                pass
            raise ConnectionError(why)
        if threads:
            self._spawn(self._beat_loop)

    def _spawn(self, fn) -> None:
        t = threading.Thread(target=fn, name=f"leonardo-{fn.__name__}", daemon=True)
        t.start()
        self._threads.append(t)

    # ---- the link ----------------------------------------------------------------------------------------
    @property
    def ok(self) -> bool:
        """False once a write failed or the board stopped answering, asked again or not; it stays False. (While the
        board is asked again it is True: `unsure`.)"""
        if not self._threads:
            while self._read_once():
                pass
        since, now = self._unanswered, self.clock()
        if self._ok and (self._doubt_t is not None or since is not None and now - since > self.answer_s):
            if self.retry_s > 0:
                self._doubt(since, now)
            else:
                self._lose(f"no answer from the board for {(now - since) * 1000:.0f} ms")
        return self._ok

    @property
    def unsure(self) -> bool:
        """The board is being asked again (the module's text): no key-down goes out."""
        return self._ok and self._doubt_t is not None

    def _doubt(self, since: float | None, now: float) -> None:
        """No answer for `answer_s`: every key is let go of, and the board asked again, until `_sure` or lost. (Under
        `keys`, as `_sure` and every key: an `R` of these never follows a key pressed after the answer.)"""
        line = None
        with self.keys:
            if not self._ok:
                return
            if self._doubt_t is None:
                if since is None or self._unanswered != since or now - since <= self.answer_s:     # (an answer came
                    return                             # meanwhile, on the reader's thread)
                self._doubt_t, self._quiet_t = now, since
                self.doubts += 1
                self.down.clear()
                self.user.clear()
                if self.on_doubt is not None:
                    self.on_doubt()
                line = (f"arduino: no answer from the board for {(now - since) * 1000:.0f} ms -> every key let go of, "
                        f"asked again for {self.retry_s:g} s")
            elif now - self._doubt_t > self.retry_s:
                self._lose(f"no answer from the board for {(now - self._quiet_t) * 1000:.0f} ms, asked again for "
                           f"{(now - self._doubt_t) * 1000:.0f} of them")
                return
            elif now - self._asked_t < AGAIN_S:
                return
            self._asked_t = now
            self._write("R", by="again")
        if line is not None:
            self.say(line)

    def _sure(self, seq: int) -> None:
        """An `R` of these was answered: the board has done all that was written before it, and every key is up."""
        with self.keys:
            if not self.unsure or seq not in self._asked:
                return
            secs, self._doubt_t = self.clock() - self._doubt_t, None
            self._asked.clear()
        self.say(f"arduino: the board answers again after {secs * 1000:.0f} ms; every key is up")

    def _lose(self, why: str) -> None:
        if self._ok:
            self._ok, self.error = False, why
            now = self._lost_at = self.clock()
            self.say(f"arduino: the link on {self.port} is lost ({why}) - no keys are sent; restart to use it again")
            waiting = sorted(list(self._open.values()), key=lambda c: c[2])[-6:]
            if waiting:
                names = ", ".join(f"{op}{f' {a:#04x}' if op in 'DU' else ''} {(now - t) * 1000:.0f} ms ago"
                                  for op, a, t in waiting)
                self.say(f"arduino: not answered: {names}; the last answer came "
                         f"{(now - self.last_answer) * 1000:.0f} ms before")

    def _probe(self) -> None:
        """Once, after the link was lost: `R` again, past the lost flag, and what comes back -> `after`. Up to
        `probe_s` long: never on the hook's thread (the heartbeat's thread, or `close`)."""
        with self._probing:
            if self._ok or self._probed or self._port_dead:
                return
            self._probed = True
            asked = self.clock()
            with self.lock:
                self.seq = self.seq % 255 + 1
                self._probe_seq = self.seq
                self._open[self.seq] = ("R", 0, asked)
                try:
                    self.ser.write(frame("R", 0, 0, self.seq))
                except Exception as e:
                    self.after = f"asked again: the port cannot be written ({type(e).__name__}: {e})"
                    self.say(f"arduino: {self.after}")
                    return
                self.sent += 1
            end = time.perf_counter() + self.probe_s
            while self._probe_answer is None and time.perf_counter() < end:
                if self._threads:
                    self._probe_got.wait(0.01)
                else:
                    try:
                        self._read_once()
                    except Exception:
                        break
            late = self._late[:]
            parts = []
            if late:
                ages = ", ".join(f"{v * 1000:.0f}" for v in late)
                parts.append(f"{len(late)} late answer{'s' if len(late) > 1 else ''} ({ages} ms after "
                             f"{'their commands' if len(late) > 1 else 'its command'}: the board was busy)")
            head = f"asked again {(asked - self._lost_at) * 1000:.0f} ms after the loss"
            if self._probe_answer is None:
                parts.append(f"{head}: no answer in {self.probe_s:g} s (the board is off or in reset, or a wire "
                             f"is open)")
            else:
                took, note = self._probe_answer
                parts.append(f"{head}: answered in {took * 1000:.0f} ms{note}")
            self.after = "; ".join(parts)
            self.say(f"arduino: {self.after}")

    @staticmethod
    def _clock_note(micros, gap_s: float, before) -> str:
        """The board's clock in an answer against its clock in the answer `gap_s` earlier."""
        if micros is None or before is None:
            return ""
        off = ((micros - before - round(gap_s * 1e6) + 2 ** 31) % 2 ** 32) - 2 ** 31       # us, signed
        if abs(off) <= 50_000 + gap_s * 20_000:
            return ", the board's clock ran on (it was not reset)"
        if micros <= gap_s * 1e6 + 50_000:
            return f", the board started again {micros / 1e6:.2f} s before this answer (a reset, or its power)"
        return f", the board's clock is {off / 1000:+.0f} ms off its own last answer"

    # ---- out ---------------------------------------------------------------------------------------------
    def _write(self, op: str, a: int = 0, b: int = 0, by: str = "") -> None:
        with self.lock:
            if not self._ok:
                return
            self.seq = self.seq % 255 + 1
            now = self.clock()
            if op in "DU":
                self._keyseq[self.seq] = (a, op == "U")
            if by == "again":                          # (before the write, as below)
                self._asked.add(self.seq)
            self._open[self.seq] = (op, a, now)
            if self._unanswered is None:               # before the write: the reader thread may have this command's
                self._unanswered = now                 # answer before the next line here runs, and it clears this
            try:
                self.ser.write(frame(op, a, b, self.seq))
            except Exception as e:                     # the port is gone: no key can leave any more
                self._port_dead = True
                self._lose(f"{type(e).__name__}: {e}")
                return
            self.sent += 1
            self.last_write = self.clock()
            if self.on_write is not None:
                self.on_write(op, a, by)

    def send(self, key: str, up: bool) -> None:
        """The bot's key. A key the user holds through the forwarder (`user`) is left as it is."""
        code = CODES[key]
        with self.keys:
            if up:
                if key not in self.down:
                    return
                self.down.discard(key)
            else:
                if key in self.down or self.unsure:
                    return
                self.down.add(key)
            if code not in self.user:
                self._key(code, up, "bot")

    def send_code(self, code: int, up: bool) -> None:
        """The user's own key, by the firmware's key code (forward.py). A key the bot holds is left as it is."""
        with self.keys:
            if up:
                if code not in self.user:
                    return
                self.user.discard(code)
            else:
                if code in self.user or self.unsure:
                    return
                self.user.add(code)
            if code not in self._bot_codes():
                self._key(code, up, "user")

    def _bot_codes(self) -> set:
        return {CODES[k] for k in tuple(self.down)}

    def held(self) -> set:
        """The key codes the board holds down now, as commanded: the bot's and the user's."""
        with self.keys:
            return self._bot_codes() | set(self.user)

    def _key(self, code: int, up: bool, by: str) -> None:
        if self.on_key is not None:
            self.on_key(code, up)                      # before the write: the key comes back within milliseconds
        self._write("U" if up else "D", code, by=by)

    def release_all(self, by: str = "bot") -> None:
        """The bot lets go of everything. While the user holds keys through the forwarder only the bot's own
        keys go up, one by one; else the firmware's release-everything."""
        with self.keys:
            mine = self._bot_codes() - self.user
            self.down.clear()
            if self.user:
                for code in sorted(mine):
                    self._key(code, True, by)
                return
            if self.on_key is not None:
                for code in sorted(mine):
                    self.on_key(code, True)
            self._write("R", by=by)

    def all_up(self, by: str) -> None:
        """Every key up, the bot's and the user's: the firmware's release-everything (card/hands.py's switch of
        the keys' owner)."""
        with self.keys:
            self.user.clear()
            self.release_all(by)

    def close(self) -> None:
        if not self._ok:
            self._probe()                              # (done already, or waited for, when the heartbeat asked)
        self._stop.set()
        self.all_up("close")
        self._write("T", 0, 15, by="close")
        for t in self._threads:
            t.join(0.5)
        try:
            self.ser.close()
        except Exception:
            pass

    # ---- in ----------------------------------------------------------------------------------------------
    def on_answer(self, seq: int, status: int, micros: int | None = None) -> None:
        self._unanswered = None                        # the board is there
        now = self.clock()
        asked = self._open.pop(seq, None) if seq else None
        if not self._ok and asked is not None:         # after the loss: a late answer, or the one `_probe` waits for
            if seq == self._probe_seq:
                self._probe_answer = (now - asked[2],
                                      self._clock_note(micros, now - self.last_answer, self.last_micros))
                self._probe_got.set()
            else:
                self._late.append(now - asked[2])
        if micros is not None:
            self.last_answer, self.last_micros = now, micros
        key = self._keyseq.pop(seq, None) if seq else None
        if status == DEADMAN:
            self.deadman += 1
            with self.keys:
                self.down.clear()
                self.user.clear()
                if self.on_reset is not None:
                    self.on_reset()
            self.say("arduino: its dead-man released every key (no command for 1 s)")
        elif status:
            self.refused += 1
            if key is not None:                        # the board did not make this key event: nobody holds it
                code, up = key
                with self.keys:
                    if not up:
                        self.user.discard(code)
                        self.down -= {k for k in self.down if CODES[k] == code}
                    if self.on_drop is not None:
                        self.on_drop(code, up)
        else:
            self.answered += 1
            if seq and seq in self._asked:
                self._sure(seq)

    def _read_once(self) -> bool:
        """Read once from the line and act on every whole answer in it; False = nothing came."""
        buf = self._buf
        got = self.ser.read(8 - len(buf) if len(buf) < 8 else 8)
        buf += got
        while len(buf) >= 8:
            i = buf.find(bytes([SOF_ANS]))
            if i < 0:
                buf = b""
                break
            if i:
                buf = buf[i:]
                continue
            x = 0
            for v in buf[:7]:
                x ^= v
            if x != buf[7]:
                buf = buf[1:]
                continue
            self.on_answer(buf[1], buf[2], int.from_bytes(buf[3:7], "little"))
            buf = buf[8:]
        self._buf = buf
        return bool(got)

    def _read_loop(self) -> None:
        while not self._stop.is_set():
            try:
                self._read_once()
            except Exception as e:                     # the port is gone: say so, not "a silent board"
                if not self._stop.is_set():
                    self._port_dead = True
                    self._lose(f"reading the port failed: {type(e).__name__}: {e}")
                return

    def _beat_loop(self) -> None:
        while not self._stop.wait(self.heartbeat_s / 2):
            self._beat_once()

    def _beat_once(self) -> None:
        if not self.ok:                                # (asking also finds a board that went silent)
            self._probe()
        elif self.own_beat and self.clock() - self.last_write >= self.heartbeat_s:
            self._write("H", by="beat")

    def beat(self) -> None:
        """One heartbeat now, from the caller (PLAN-motor E2: `motor.tick`, while `own_beat` is False - a hunt
        loop that hangs stops calling, and the firmware's dead-man lets go 1 s later)."""
        self._write("H", by="beat")

    def mark(self) -> tuple:
        """The counters now: `stats(mark)` then counts from here (one hunt of a serve that stays loaded)."""
        return self.sent, self.answered, self.refused, self.deadman

    def stats(self, since: tuple | None = None) -> str:
        """Commands count the heartbeats too; an answer still on the wire is not counted yet."""
        ok = self.ok
        s, a, r, d = since or (0, 0, 0, 0)
        mode = f", {self.tick_ms:g} ms tick" if self.tick_ms else ""
        return (f"arduino {self.port}{mode}: {self.sent - s} commands, {self.answered - a} answered, "
                f"{self.refused - r} refused, dead-man {self.deadman - d}"
                + (f", asked again {self.doubts} time{'s' if self.doubts > 1 else ''}" if self.doubts else "")
                + ("" if ok else f", LINK LOST ({self.error}{'; ' + self.after if self.after else ''})"))
