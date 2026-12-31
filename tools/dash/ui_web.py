"""Question 3a: the dashboard's game picture as a local web page in Edge (app window), stdlib server only.

Frames: 120 real 1366x768 game frames (unpacked from the reference capture 20261121_000219_2#0, frames
30000-30119, into ...\\ui\\frames) looped at 30 a second, a frame counter drawn on each so every frame differs.
The server thread encodes each frame ONCE with cv2.imencode (JPEG, --quality) and serves it as
  --mode mjpeg : multipart/x-mixed-replace into an <img>   (achieved rate = frames the server wrote to the socket)
  --mode pull  : the page long-polls /frame?after=N, decodes with createImageBitmap and draws on a <canvas>
                 (achieved rate = frames the page drew, posted back once a second)
Both pages also update 10 text widgets at 10 a second from /state (JSON), as the dashboard would.
Edge is launched with its own --user-data-dir (a new process tree of ours) and killed by its PID at the end.
CPU / memory: ui_monitor.py in the throwaway venv (psutil) on this process and Edge's tree.

    python tools\\dash\\ui_web.py --mode mjpeg --quality 70 --seconds 60
"""
import argparse
import json
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import cv2
import numpy as np

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\ui")
SCRATCH = Path(r"C:\Users\Yoav\AppData\Local\Temp\claude\s\877507156017\scratchpad")
UIPY = SCRATCH / "uivenv" / "Scripts" / "python.exe"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>dash test</title>
<style>body{margin:0;background:#111;color:#ddd;font:13px Consolas,monospace}
#pic{position:absolute;right:0;top:0;width:1366px;height:768px}
#w{position:absolute;left:0;top:0;width:540px}.v{padding:2px 6px}</style></head><body>
<div id="w"></div>%PIC%
<script>
const W=document.getElementById('w');const els=[];
for(let i=0;i<10;i++){const d=document.createElement('div');d.className='v';W.appendChild(d);els.push(d);}
async function st(){try{const r=await fetch('/state');const j=await r.json();
 j.rows.forEach((t,i)=>els[i].textContent=t);}catch(e){} setTimeout(st,100);} st();
fetch('/stats',{method:'POST',body:JSON.stringify({dpr:devicePixelRatio,iw:innerWidth,ih:innerHeight})});
%JS%
</script></body></html>"""

PIC_MJPEG = '<img id="pic" src="/stream">'
PIC_PULL = '<canvas id="pic" width="1366" height="768"></canvas>'
JS_PULL = """
const c=document.getElementById('pic').getContext('2d');let after=0,drawn=0;
async function loop(){for(;;){try{const r=await fetch('/frame?after='+after);
 after=parseInt(r.headers.get('X-Seq'));const b=await r.blob();const im=await createImageBitmap(b);
 c.drawImage(im,0,0);im.close();drawn++;}catch(e){await new Promise(r=>setTimeout(r,50));}}}
loop();
setInterval(()=>{fetch('/stats',{method:'POST',body:JSON.stringify({drawn:drawn,t:performance.now()})});},1000);
"""


class Hub:
    def __init__(self):
        self.cond = threading.Condition()
        self.seq = 0
        self.jpeg = b""
        self.sent = 0
        self.page_stats = []
        self.state_calls = 0


HUB = Hub()


class H(BaseHTTPRequestHandler):
    page = b""

    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            self._send(200, "text/html", self.page)
        elif u.path == "/state":
            HUB.state_calls += 1
            t = time.time()
            rows = [f"widget {i}: {t * (i + 1) % 1000:9.3f}  seq {HUB.seq}" for i in range(10)]
            self._send(200, "application/json", json.dumps({"rows": rows}).encode())
        elif u.path == "/frame":
            after = int(parse_qs(u.query).get("after", ["0"])[0])
            with HUB.cond:
                HUB.cond.wait_for(lambda: HUB.seq > after, timeout=2)
                seq, data = HUB.seq, HUB.jpeg
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Seq", str(seq))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        elif u.path == "/stream":
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=fr")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            last = 0
            try:
                while True:
                    with HUB.cond:
                        HUB.cond.wait_for(lambda: HUB.seq > last, timeout=2)
                        last, data = HUB.seq, HUB.jpeg
                    self.wfile.write(b"--fr\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(data))
                    self.wfile.write(data)
                    self.wfile.write(b"\r\n")
                    HUB.sent += 1
            except (ConnectionError, OSError):
                return
        else:
            self._send(404, "text/plain", b"")

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n)
        if self.path == "/stats":
            HUB.page_stats.append((time.time(), json.loads(body)))
        self._send(204, "text/plain", b"")

    def _send(self, code, ctype, data):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)


def kill_edge(tag):
    """Every msedge.exe whose command line names OUR profile folder (only ours: --user-data-dir=...tag)."""
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine -like "
                    f"'*{tag}*' }} | ForEach-Object {{ Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }}"],
                   capture_output=True, stdin=subprocess.DEVNULL, timeout=60)


def summary(xs):
    xs = np.asarray(xs, float)
    return {"n": int(len(xs)), "min": round(float(xs.min()), 3), "p50": round(float(np.median(xs)), 3),
            "p99": round(float(np.percentile(xs, 99)), 3), "max": round(float(xs.max()), 3),
            "mean": round(float(xs.mean()), 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["mjpeg", "pull"], default="mjpeg")
    ap.add_argument("--quality", type=int, default=85)
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--dpr1", action="store_true", help="--force-device-scale-factor=1")
    a = ap.parse_args()
    frames = [cv2.imread(str(p)) for p in sorted((OUT / "frames").glob("*.png"))]
    H.page = PAGE.replace("%PIC%", PIC_MJPEG if a.mode == "mjpeg" else PIC_PULL) \
                 .replace("%JS%", "" if a.mode == "mjpeg" else JS_PULL).encode()
    ThreadingHTTPServer.allow_reuse_address = False      # Windows SO_REUSEADDR lets a second server share the port
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    prof = SCRATCH / "edge-profile"                       # a throwaway profile, never the user's
    edge = subprocess.Popen([EDGE, f"--app=http://127.0.0.1:{a.port}/", f"--user-data-dir={prof}",
                             "--window-position=-1900,280", "--window-size=1900,1000", "--no-first-run",
                             "--no-default-browser-check", "--disable-sync"] + (["--force-device-scale-factor=1"] if a.dpr1 else []))
    tag = f"web_{a.mode}_q{a.quality}" + ("_dpr1" if a.dpr1 else "")
    mon = subprocess.Popen([str(UIPY), str(Path(__file__).with_name("ui_monitor.py")), str(OUT / f"{tag}_mon.json"),
                            str(a.seconds), f"server=@{__import__('os').getpid()}", f"edge=~{prof.name}"])
    enc_ms, sizes = [], []
    t0 = time.perf_counter()
    nxt = t0
    n, late = 0, 0
    sent0 = None
    while time.perf_counter() - t0 < a.seconds:
        nxt += 1 / 30
        f = frames[n % len(frames)].copy()
        cv2.putText(f, f"{n:06d}", (600, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
        e0 = time.perf_counter()
        ok, buf = cv2.imencode(".jpg", f, [cv2.IMWRITE_JPEG_QUALITY, a.quality])
        enc_ms.append((time.perf_counter() - e0) * 1000)
        sizes.append(len(buf))
        with HUB.cond:
            HUB.seq += 1
            HUB.jpeg = buf.tobytes()
            HUB.cond.notify_all()
        n += 1
        if sent0 is None and time.perf_counter() - t0 > 5:
            sent0 = (time.perf_counter(), HUB.sent, len(HUB.page_stats))
        d = nxt - time.perf_counter()
        if d > 0:
            time.sleep(d)
        else:
            late += 1
    t1 = time.perf_counter()
    try:
        mon.wait(timeout=30)
    except subprocess.TimeoutExpired:
        mon.kill()
    res = {"mode": a.mode, "quality": a.quality, "seconds": a.seconds, "frames_made": n, "late": late,
           "encode_ms": summary(enc_ms), "jpeg_kb": summary(np.array(sizes) / 1024),
           "state_calls_per_s": round(HUB.state_calls / a.seconds, 2),
           "page": [x[1] for x in HUB.page_stats if "dpr" in x[1]]}
    if a.mode == "mjpeg":
        res["achieved_fps_after_5s"] = round((HUB.sent - sent0[1]) / (t1 - sent0[0]), 2)
    else:
        ps = [x for x in HUB.page_stats if "drawn" in x[1]]
        rates = [(b[1]["drawn"] - a_[1]["drawn"]) / ((b[1]["t"] - a_[1]["t"]) / 1000) for a_, b in zip(ps, ps[1:])]
        res["page_drawn_fps_per_s"] = summary(rates[4:]) if len(rates) > 5 else rates
    kill_edge(prof.name)
    srv.shutdown()
    res["monitor"] = json.loads((OUT / f"{tag}_mon.json").read_text(encoding="utf-8"))["summary"]
    (OUT / f"{tag}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
