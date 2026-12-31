"""Which cv2 open variant gives 1920x1080 MJPG at ~60/s from the card (5 s each). Reads only."""
import time, cv2, sys
W, H, MJPG = 1920, 1080, cv2.VideoWriter_fourcc(*"MJPG")
def fcc(c):
    v = int(c.get(cv2.CAP_PROP_FOURCC)); return "".join(chr((v >> 8*i) & 255) for i in range(4))
def go(name, api, how, idx=0):
    if how == "params":
        c = cv2.VideoCapture(idx, api, [cv2.CAP_PROP_FOURCC, MJPG, cv2.CAP_PROP_FRAME_WIDTH, W, cv2.CAP_PROP_FRAME_HEIGHT, H, cv2.CAP_PROP_FPS, 60])
    else:
        c = cv2.VideoCapture(idx, api)
        order = [(cv2.CAP_PROP_FRAME_WIDTH, W), (cv2.CAP_PROP_FRAME_HEIGHT, H), (cv2.CAP_PROP_FOURCC, MJPG), (cv2.CAP_PROP_FPS, 60)]
        if how == "fourcc_first": order = [order[2]] + order[:2] + [order[3]]
        for k, v in order: c.set(k, v)
    if not c.isOpened():
        print(name, how, idx, "NOT OPENED"); return
    for _ in range(10): c.read()
    t0 = time.perf_counter(); n = 0
    while time.perf_counter() - t0 < 5:
        ok, f = c.read(); n += ok
    print(name, how, idx, fcc(c), c.get(3), c.get(4), "fps %.1f" % (n / (time.perf_counter() - t0)), None if f is None else f.shape, flush=True)
    c.release(); time.sleep(1)
go("dshow", cv2.CAP_DSHOW, "params")
go("dshow", cv2.CAP_DSHOW, "wh_first")
for i in (0, 1):
    go("msmf", cv2.CAP_MSMF, "params", i)
go("msmf", cv2.CAP_MSMF, "wh_first")
