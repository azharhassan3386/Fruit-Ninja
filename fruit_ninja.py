"""
Fruit Ninja - Gesture Edition
Index finger = sword. Python + OpenCV + MediaPipe (Tasks API).

Install:  pip install mediapipe opencv-python
Run:      python fruit_ninja.py
Keys:     R = restart, Q = quit
"""
import math
import os
import random
import time
import urllib.request
from collections import deque

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

MODEL_FILE = "hand_landmarker.task"
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
             "hand_landmarker/float16/1/hand_landmarker.task")

# ---------------- Settings ----------------
W, H = 1280, 720
MIN_SWIPE_SPEED = 300         # pixels per second
COMBO_WINDOW = 1.0
HS_FILE = "highscore.txt"

# Recording settings
REC_FPS = 30        # video FPS (24 karo to file choti hogi)
REC_SCALE = 1.0     # 0.75 karo to video ka size kam hoga

# Spawn pattern
SINGLE_PHASE = 10   # shuru ke itne seconds tak sirf 1 fruit ek waqt mein
STAGGER = 0.45      # group ke fruits ke darmiyan gap (seconds)

# Difficulty modes (keys: 1 = EASY, 2 = NORMAL, 3 = HARD)
MODES = {
    "EASY":   dict(gravity=0.12, throw=(10.0, 12.0), interval=1.1, min_interval=0.7,
                   bomb=0.06, lives=7, bomb_lives=2, regen=15),
    "NORMAL": dict(gravity=0.15, throw=(11.0, 13.5), interval=0.9, min_interval=0.5,
                   bomb=0.10, lives=5, bomb_lives=0, regen=0),
    "HARD":   dict(gravity=0.22, throw=(13.0, 16.0), interval=0.8, min_interval=0.4,
                   bomb=0.15, lives=3, bomb_lives=0, regen=0),
}
state = {"mode": "EASY"}


def M():
    return MODES[state["mode"]]

FRUITS = ["apple", "orange", "watermelon", "banana", "pineapple"]
SKIN = {"apple": (50, 50, 220), "orange": (30, 140, 250), "watermelon": (70, 170, 60),
        "banana": (50, 225, 250), "pineapple": (40, 175, 235), "golden": (0, 200, 255)}
FLESH = {"apple": (210, 235, 245), "orange": (80, 190, 255), "watermelon": (90, 90, 235),
         "banana": (200, 240, 250), "pineapple": (120, 230, 250), "golden": (200, 245, 255)}
JUICE = {"apple": (200, 230, 245), "orange": (40, 160, 255), "watermelon": (80, 80, 230),
         "banana": (150, 230, 250), "pineapple": (60, 220, 250), "golden": (0, 215, 255)}


def ensure_model():
    """Download the hand model once (about 7 MB)."""
    if not os.path.exists(MODEL_FILE):
        print("Hand model download ho raha hai (sirf pehli baar)...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_FILE)
        print("Download complete.")


# ---------------- Helpers ----------------
def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def text(img, s, pos, scale=1.0, color=(255, 255, 255), thick=2, center=False):
    font = cv2.FONT_HERSHEY_DUPLEX
    (tw, th), _ = cv2.getTextSize(s, font, scale, thick)
    x, y = pos
    if center:
        x -= tw // 2
    cv2.putText(img, s, (x + 2, y + 2), font, scale, (0, 0, 0), thick + 2, cv2.LINE_AA)
    cv2.putText(img, s, (x, y), font, scale, color, thick, cv2.LINE_AA)


def load_highscore():
    try:
        with open(HS_FILE) as f:
            return int(f.read().strip())
    except Exception:
        return 0


def save_highscore(v):
    try:
        with open(HS_FILE, "w") as f:
            f.write(str(v))
    except Exception:
        pass


# ---------------- Fruit drawings ----------------
def draw_apple(img, c, r, body=(50, 50, 220)):
    x, y = c
    cv2.circle(img, (x - int(r * 0.28), y + int(r * 0.05)), int(r * 0.78), body, -1, cv2.LINE_AA)
    cv2.circle(img, (x + int(r * 0.28), y + int(r * 0.05)), int(r * 0.78), body, -1, cv2.LINE_AA)
    cv2.circle(img, (x, y + int(r * 0.1)), int(r * 0.85), body, -1, cv2.LINE_AA)
    cv2.line(img, (x, y - int(r * 0.55)), (x + int(r * 0.1), y - int(r * 1.0)), (30, 70, 110), 4)
    cv2.ellipse(img, (x + int(r * 0.4), y - int(r * 0.85)),
                (int(r * 0.35), int(r * 0.15)), -30, 0, 360, (60, 180, 70), -1, cv2.LINE_AA)
    cv2.ellipse(img, (x - int(r * 0.4), y - int(r * 0.1)),
                (int(r * 0.14), int(r * 0.28)), 20, 0, 360, (255, 255, 255), -1, cv2.LINE_AA)


def draw_orange(img, c, r):
    x, y = c
    cv2.circle(img, c, r, (30, 140, 250), -1, cv2.LINE_AA)
    cv2.circle(img, c, r, (20, 100, 210), 3, cv2.LINE_AA)
    for dx, dy in ((-.4, -.3), (.2, -.5), (.5, .1), (-.1, .2), (-.5, .4), (.3, .5), (0, -.1)):
        cv2.circle(img, (x + int(dx * r), y + int(dy * r)), 2, (20, 100, 200), -1)
    cv2.ellipse(img, (x + int(r * 0.15), y - int(r * 0.95)),
                (int(r * 0.3), int(r * 0.13)), -20, 0, 360, (60, 180, 70), -1, cv2.LINE_AA)
    cv2.ellipse(img, (x - int(r * 0.4), y - int(r * 0.3)),
                (int(r * 0.13), int(r * 0.25)), 25, 0, 360, (255, 255, 255), -1, cv2.LINE_AA)


def draw_watermelon(img, c, r):
    x, y = c
    w, h = int(r * 1.2), int(r * 0.95)
    cv2.ellipse(img, c, (w, h), 0, 0, 360, (70, 170, 60), -1, cv2.LINE_AA)
    for f in (0.35, 0.7):
        cv2.ellipse(img, c, (int(w * f), h), 0, 0, 360, (30, 110, 30), 3, cv2.LINE_AA)
    cv2.ellipse(img, c, (w, h), 0, 0, 360, (30, 100, 30), 3, cv2.LINE_AA)
    cv2.ellipse(img, (x - int(w * 0.5), y - int(h * 0.35)),
                (int(r * 0.12), int(r * 0.25)), 40, 0, 360, (200, 255, 200), -1, cv2.LINE_AA)


def draw_banana(img, c, r):
    x, y = c
    R = int(r * 1.15)
    cy = y - int(R * 0.6)
    th = max(8, int(r * 0.55))
    cv2.ellipse(img, (x, cy), (R, R), 0, 20, 160, (30, 150, 190), th + 6, cv2.LINE_AA)
    cv2.ellipse(img, (x, cy), (R, R), 0, 20, 160, (50, 225, 250), th, cv2.LINE_AA)
    for a in (20, 160):
        ex = x + int(R * math.cos(math.radians(a)))
        ey = cy + int(R * math.sin(math.radians(a)))
        cv2.circle(img, (ex, ey), 5, (30, 70, 100), -1)
    rr = R - int(th * 0.2)
    cv2.ellipse(img, (x, cy), (rr, rr), 0, 50, 110, (190, 245, 255), 3, cv2.LINE_AA)


def draw_pineapple(img, c, r):
    x, y = c
    w, h = int(r * 0.8), int(r * 1.05)
    for dx in (-0.5, -0.25, 0, 0.25, 0.5):
        cv2.line(img, (x, y - h + 8), (x + int(dx * r * 1.4), y - h - int(r * 0.6)),
                 (60, 170, 50), 6, cv2.LINE_AA)
    cv2.ellipse(img, c, (w, h), 0, 0, 360, (40, 175, 235), -1, cv2.LINE_AA)
    cv2.ellipse(img, c, (w, h), 0, 0, 360, (20, 110, 170), 3, cv2.LINE_AA)
    for i in range(-2, 3):
        for j in range(-3, 4):
            px = x + i * int(w * 0.38) + (j % 2) * int(w * 0.19)
            py = y + j * int(h * 0.28)
            if ((px - x) / w) ** 2 + ((py - y) / h) ** 2 < 0.65:
                cv2.line(img, (px - 4, py - 4), (px + 4, py + 4), (20, 110, 170), 2)
                cv2.line(img, (px - 4, py + 4), (px + 4, py - 4), (20, 110, 170), 2)


DRAWERS = {"apple": draw_apple, "orange": draw_orange, "watermelon": draw_watermelon,
           "banana": draw_banana, "pineapple": draw_pineapple}


# ---------------- Game objects ----------------
class Item:
    def __init__(self, kind):
        self.kind = kind  # "fruit", "golden", "bomb"
        self.fruit = random.choice(FRUITS) if kind == "fruit" else kind
        self.r = random.randint(38, 50)
        self.x = random.randint(150, W - 150)
        self.y = H + self.r
        self.vx = random.uniform(-2, 2) + (W / 2 - self.x) * 0.003
        self.vy = -random.uniform(*M()["throw"])
        self.age = 0

    def update(self, k):
        self.vy += M()["gravity"] * k
        self.x += self.vx * k
        self.y += self.vy * k
        self.age += k

    def draw(self, img):
        c = (int(self.x), int(self.y))
        r = self.r
        if self.kind == "bomb":
            cv2.circle(img, c, r, (35, 35, 35), -1, cv2.LINE_AA)
            cv2.circle(img, c, r, (110, 110, 110), 3, cv2.LINE_AA)
            cv2.circle(img, (c[0] - r // 3, c[1] - r // 3), r // 5, (120, 120, 120), -1)
            cv2.line(img, (c[0] + r // 2, c[1] - r // 2), (c[0] + r, c[1] - r - 12), (180, 200, 220), 3)
            spark = (0, 140, 255) if int(self.age // 4) % 2 else (0, 60, 255)
            cv2.circle(img, (c[0] + r, c[1] - r - 12), 6, spark, -1)
        elif self.kind == "golden":
            pulse = 3 + int(3 * math.sin(self.age * 0.15))
            cv2.circle(img, c, r + pulse + 6, (120, 230, 255), 2, cv2.LINE_AA)
            draw_apple(img, c, r, (0, 200, 255))
        else:
            DRAWERS[self.fruit](img, c, r)


class Particle:
    def __init__(self, x, y, color, big=False):
        ang = random.uniform(0, 2 * math.pi)
        sp = random.uniform(2, 8)
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(ang) * sp, math.sin(ang) * sp - 2
        self.life = random.randint(18, 34)
        self.color = color
        self.r = random.randint(5, 9) if big else random.randint(2, 5)

    def update(self, k):
        self.vy += 0.3 * k
        self.x += self.vx * k
        self.y += self.vy * k
        self.life -= k

    def draw(self, img):
        cv2.circle(img, (int(self.x), int(self.y)), max(1, self.r), self.color, -1)


class Half:
    """One half of a sliced fruit, spinning away."""
    def __init__(self, x, y, r, skin, flesh, direction):
        self.x, self.y, self.r = x, y, int(r * 0.9)
        self.skin, self.flesh, self.dir = skin, flesh, direction
        self.vx = direction * random.uniform(2, 4)
        self.vy = random.uniform(-4, -1)
        self.rot = random.uniform(0, 360)
        self.life = 45

    def update(self, k):
        self.vy += M()["gravity"] * k
        self.x += self.vx * k
        self.y += self.vy * k
        self.rot += self.dir * 6 * k
        self.life -= k

    def draw(self, img):
        c = (int(self.x), int(self.y))
        a0, a1 = (0, 180) if self.dir < 0 else (180, 360)
        cv2.ellipse(img, c, (self.r, self.r), self.rot, a0, a1, self.skin, -1, cv2.LINE_AA)
        inner = int(self.r * 0.8)
        cv2.ellipse(img, c, (inner, inner), self.rot, a0, a1, self.flesh, -1, cv2.LINE_AA)


# ---------------- Main ----------------
def main():
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, H)
    if not cap.isOpened():
        print("Webcam open nahi hua!")
        return

    ensure_model()
    options = vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=MODEL_FILE),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.6,
        min_tracking_confidence=0.5,
    )
    landmarker = vision.HandLandmarker.create_from_options(options)
    start_t = time.time()

    best = load_highscore()

    def reset():
        return dict(items=[], particles=[], halves=[], score=0, lives=M()["lives"], next_regen=(M()["regen"] or 10 ** 9),
                    combo=0, last_slice=0.0, next_spawn=0.0, play_start=None, queue=[], start=time.time(),
                    popups=[], flash=0, over=False)

    g = reset()
    trail = deque(maxlen=12)
    smooth = None
    prev = None
    last_t = time.time()
    writer = None
    rec_start = 0.0
    frames_written = 0
    rec_name = ""
    rec_size = (W, H)
    toast_msg = ""
    toast_until = 0.0

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        now = time.time()
        dt = max(1e-3, min(now - last_t, 0.05))
        last_t = now
        k = dt * 60.0   # 1.0 == one frame at 60 FPS

        frame = cv2.flip(frame, 1)
        frame = cv2.resize(frame, (W, H))
        frame = cv2.convertScaleAbs(frame, alpha=0.75, beta=0)

        # ---- hand tracking ----
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        ts_ms = int((time.time() - start_t) * 1000)
        res = landmarker.detect_for_video(mp_image, ts_ms)
        tip = None
        if res.hand_landmarks:
            lm = res.hand_landmarks[0][8]
            raw = (lm.x * W, lm.y * H)
            if smooth is None:
                smooth = raw
            else:
                smooth = (smooth[0] + 0.65 * (raw[0] - smooth[0]),
                          smooth[1] + 0.65 * (raw[1] - smooth[1]))
            tip = smooth
            trail.append(tip)
        else:
            smooth = None
            if trail:
                trail.popleft()

        # ---- game logic ----
        if not g["over"]:
            m = M()
            interval = max(m["min_interval"], m["interval"] - g["score"] * 0.003)
            if tip and now - g["start"] > 2.0 and now >= g["next_spawn"]:
                if g["play_start"] is None:
                    g["play_start"] = now
                n = 1 if now - g["play_start"] < SINGLE_PHASE else random.choice([2, 2, 3])
                for i in range(n):
                    roll = random.random()
                    kind = "bomb" if roll < m["bomb"] else "golden" if roll < m["bomb"] + 0.08 else "fruit"
                    g["queue"].append((now + i * STAGGER + random.uniform(0, 0.1), kind))
                g["next_spawn"] = now + (n - 1) * STAGGER + interval

            for entry in g["queue"][:]:
                if now >= entry[0]:
                    g["queue"].remove(entry)
                    g["items"].append(Item(entry[1]))

            for it in g["items"]:
                it.update(k)

            # slicing
            if tip and prev:
                speed = math.hypot(tip[0] - prev[0], tip[1] - prev[1]) / dt
                if speed >= MIN_SWIPE_SPEED:
                    for it in g["items"][:]:
                        d = seg_dist(it.x, it.y, prev[0], prev[1], tip[0], tip[1])
                        if d <= it.r * 1.25:
                            g["items"].remove(it)
                            if it.kind == "bomb":
                                g["flash"] = 12
                                if m["bomb_lives"] > 0:
                                    g["lives"] -= m["bomb_lives"]
                                    if g["lives"] <= 0:
                                        g["over"] = True
                                else:
                                    g["over"] = True
                                for _ in range(40):
                                    g["particles"].append(Particle(it.x, it.y, (0, 120, 255), True))
                            else:
                                if now - g["last_slice"] < COMBO_WINDOW:
                                    g["combo"] += 1
                                else:
                                    g["combo"] = 1
                                g["last_slice"] = now
                                base = 10 if it.kind == "golden" else 1
                                pts = base + (g["combo"] - 1)
                                g["score"] += pts
                                if m["regen"] and g["score"] >= g["next_regen"]:
                                    g["next_regen"] += m["regen"]
                                    if g["lives"] < m["lives"]:
                                        g["lives"] += 1
                                        g["popups"].append([it.x, it.y - 40, "+1 LIFE", 40])
                                f = it.fruit
                                for _ in range(24):
                                    g["particles"].append(Particle(it.x, it.y, JUICE[f]))
                                g["halves"].append(Half(it.x, it.y, it.r, SKIN[f], FLESH[f], -1))
                                g["halves"].append(Half(it.x, it.y, it.r, SKIN[f], FLESH[f], 1))
                                label = f"+{pts}"
                                if g["combo"] >= 3:
                                    label += f"  COMBO x{g['combo']}!"
                                g["popups"].append([it.x, it.y, label, 30])

            # missed fruits
            for it in g["items"][:]:
                if it.y > H + it.r + 10 and it.vy > 0:
                    g["items"].remove(it)
                    if it.kind == "fruit":
                        g["lives"] -= 1
                        if g["lives"] <= 0:
                            g["over"] = True

            if g["over"] and g["score"] > best:
                best = g["score"]
                save_highscore(best)

        for p in g["particles"]:
            p.update(k)
        for h in g["halves"]:
            h.update(k)
        g["particles"] = [p for p in g["particles"] if p.life > 0]
        g["halves"] = [h for h in g["halves"] if h.life > 0]

        prev = tip

        # ---- drawing ----
        for it in g["items"]:
            it.draw(frame)
        for h in g["halves"]:
            h.draw(frame)
        for p in g["particles"]:
            p.draw(frame)

        pts_list = list(trail)
        for i in range(1, len(pts_list)):
            th = int(2 + 10 * i / len(pts_list))
            a = (int(pts_list[i - 1][0]), int(pts_list[i - 1][1]))
            b = (int(pts_list[i][0]), int(pts_list[i][1]))
            cv2.line(frame, a, b, (255, 255, 120), th, cv2.LINE_AA)
            cv2.line(frame, a, b, (255, 255, 255), max(1, th // 3), cv2.LINE_AA)
        if tip:
            cv2.circle(frame, (int(tip[0]), int(tip[1])), 9, (255, 255, 255), -1)

        for pu in g["popups"]:
            text(frame, pu[2], (int(pu[0]), int(pu[1])), 0.9, (0, 255, 255), 2, center=True)
            pu[1] -= 1.5 * k
            pu[3] -= k
        g["popups"] = [pu for pu in g["popups"] if pu[3] > 0]

        if g["flash"] > 0:
            overlay = frame.copy()
            overlay[:] = (0, 0, 255)
            frame = cv2.addWeighted(overlay, 0.35, frame, 0.65, 0)
            g["flash"] -= 1

        text(frame, f"Score: {g['score']}", (30, 55), 1.3)
        text(frame, f"Best: {best}", (30, 100), 0.8, (200, 200, 200))
        text(frame, f"Mode: {state['mode']}", (30, 135), 0.7, (200, 200, 200))
        text(frame, f"LIVES: <3 x{max(0, g['lives'])}", (W - 330, 55), 1.0, (80, 80, 255))
        if g["combo"] >= 2 and now - g["last_slice"] < COMBO_WINDOW and not g["over"]:
            text(frame, f"Combo x{g['combo']}", (W // 2, 60), 1.2, (0, 255, 255), center=True)
        if now - g["start"] < 2.0 and not g["over"]:
            text(frame, "Get ready...", (W // 2, H // 2), 1.8, (0, 255, 255), 3, center=True)
        if not tip and not g["over"]:
            text(frame, "Haath camera ke samne karo!", (W // 2, H - 40), 0.9, (200, 200, 255), center=True)

        if g["over"]:
            text(frame, "GAME OVER", (W // 2, H // 2 - 40), 2.5, (60, 60, 255), 4, center=True)
            text(frame, f"Score: {g['score']}   Best: {best}", (W // 2, H // 2 + 30), 1.2, center=True)
            text(frame, "Press R to restart, Q to quit", (W // 2, H // 2 + 85), 0.9, (200, 200, 200), center=True)

        # ---- recording (HUD included, REC label / hints not included) ----
        if writer is not None:
            expected = int((now - rec_start) * REC_FPS) + 1
            out = frame if REC_SCALE == 1.0 else cv2.resize(frame, rec_size)
            n = 0
            while frames_written < expected and n < 5:
                writer.write(out)
                frames_written += 1
                n += 1
            if frames_written < expected - 5:
                frames_written = expected
            secs = int(now - rec_start)
            cv2.circle(frame, (W // 2 - 70, 28), 9, (0, 0, 255), -1)
            text(frame, f"REC {secs // 60:02d}:{secs % 60:02d}", (W // 2 - 50, 38), 0.8)
        text(frame, "V: record   1/2/3: Easy/Normal/Hard   R: restart   Q: quit",
             (30, H - 15), 0.5, (200, 200, 200), 1)
        if time.time() < toast_until:
            text(frame, toast_msg, (W // 2, H - 70), 1.0, (0, 255, 255), 2, center=True)

        cv2.imshow("Mohan's Fruit Ninja", frame)
        key = cv2.waitKey(1) & 0xFF
        if 65 <= key <= 90:
            key += 32
        if key in (ord("q"), 27):
            break
        if key == ord("r"):
            g = reset()
            trail.clear()
        if key in (ord("1"), ord("2"), ord("3")):
            state["mode"] = {ord("1"): "EASY", ord("2"): "NORMAL", ord("3"): "HARD"}[key]
            g = reset()
            trail.clear()
        if key == ord("v"):
            if writer is None:
                rec_size = (int(W * REC_SCALE), int(H * REC_SCALE))
                rec_name = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        time.strftime("fruit_ninja_%Y%m%d_%H%M%S.mp4"))
                writer = cv2.VideoWriter(rec_name, cv2.VideoWriter_fourcc(*"mp4v"), REC_FPS, rec_size)
                if writer.isOpened():
                    rec_start = time.time()
                    frames_written = 0
                    print("Recording shuru:", rec_name)
                    toast_msg, toast_until = "Recording shuru! (rokne ke liye V)", time.time() + 2.5
                else:
                    writer = None
                    print("Recording start nahi hui (codec issue).")
                    toast_msg, toast_until = "Recording start nahi hui!", time.time() + 3
            else:
                writer.release()
                writer = None
                print("Video save ho gayi:", os.path.abspath(rec_name))
                toast_msg, toast_until = "Video save ho gayi!", time.time() + 3

    if writer is not None:
        writer.release()
        print("Video save ho gayi:", os.path.abspath(rec_name))
    cap.release()
    landmarker.close()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()