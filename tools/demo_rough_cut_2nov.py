"""Told Here demo film, rough cut (2 Nov evening): the whole of draft 7 in Steve's own voice, built on the approved
opening (tools/demo_test_opening_2nov.py: same music, labels, app sounds and picture treatment).

Shots, in order: the opening (1 s plain white before the pin drops, then v2 as approved); the montage (Facebook, Messenger
from Ireland and Canada, the call with his aunty, placeholders for the archives and the antiques shop); Church's rising;
Ask on the live site; his WhatsApp voice note; the editor (Transcribe, Spark's tidy, the code's refusal, Wonder's flag,
his yes); the Hawkins card; "their turn" (placeholder, then Church's empty memories); the end (placeholder, drift, logo).
v2 (after the first account's notes, ROUGH-CUT-V1-NOTES.md): Hawkins v7 re-recorded live for the opening and the card shot
(with the corrected names), Ask punched in on the answer and the agent's steps, Wonder's flag alone sharp, WhatsApp moving
sooner.

Privacy: every name, profile photo and other people's message text in the Facebook and Messenger clips is blurred here,
in code, frame by frame (the Facebook comments follow the scroll). This footage holds family names: the film and its
frames stay in out/ (git-ignored). Never copy them into the repo.

Run (one render at a time; check `pgrep -lf "chrome-headless-shell|ffmpeg|[Bb]lender"` first):
  node tools/map_check/demo_shots_2nov.mjs rise out/meta-video-2nov/rough-cut/rise   (and `ask`, `hawkins`), then their map.mp4
  .venv/bin/python tools/demo_rough_cut_2nov.py            the film
  .venv/bin/python tools/demo_rough_cut_2nov.py sheet T..  still frames at film times T (seconds) for checking
"""
import json, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import demo_test_opening_2nov as op  # noqa: E402  (the approved opening: view, label, map/plan/photo frames)

ROOT = op.ROOT
OUT = ROOT / "out/meta-video-2nov/rough-cut"
RAW = ROOT / "out/meta-video-2nov/raw"
VO = RAW / "narration"
SND = ROOT / "map/sounds"
W, H, FPS, SR = op.W, op.H, op.FPS, 48000
view, label, ease = op.view, op.label, op.ease
PAPER = (241, 236, 227)
INK = (31, 42, 40)
AVENIR = "/System/Library/Fonts/Avenir Next.ttc"


def fade_label(t, a, b):
    return op.fade_label(t, a, b)


class Stream:
    """Frames of a video at 30 fps from `start`, read forwards only. at(src_t) returns the frame nearest src_t."""

    def __init__(self, path, start=0.0, on_frame=None):
        self.path, self.start, self.on_frame = str(path), start, on_frame
        w, h = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                               "-of", "csv=p=0", self.path], capture_output=True, text=True).stdout.strip().split(",")[:2]
        self.size = (int(w), int(h))
        self.p, self.idx, self.cur = None, -1, None

    def at(self, src_t):
        if self.p is None:
            self.p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", str(self.start), "-i", self.path, "-vf", "fps=30",
                                       "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        want = max(0, round((src_t - self.start) * 30))
        n = self.size[0] * self.size[1] * 3
        while self.idx < want:
            chunk = self.p.stdout.read(n)
            if len(chunk) < n:
                break
            self.cur = Image.frombytes("RGB", self.size, chunk)
            self.idx += 1
            if self.on_frame:
                self.on_frame(self.cur)
        return self.cur

    def close(self):
        if self.p:
            self.p.kill()
            self.p = None


def backdrop(img):
    """A dark blur of the picture itself, filling the frame (the opening's treatment for his photo)."""
    s = max(W / img.width, H / img.height)
    back = view(img.filter(ImageFilter.GaussianBlur(40)), s, img.width / 2, img.height / 2)
    return Image.blend(back, Image.new("RGB", (W, H), (18, 14, 12)), 0.62)


def framed(img, back, maxw=W - 220, maxh=H - 110, grow=1.0):
    """The picture whole, at its own shape, centred on `back` with a soft shadow."""
    s = min(maxw / img.width, maxh / img.height) * grow
    pw, ph = int(img.width * s), int(img.height * s)
    x, y = (W - pw) // 2, (H - ph) // 2
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rectangle((x, y + 10, x + pw, y + ph + 10), fill=(0, 0, 0, 150))
    frame = Image.alpha_composite(back.convert("RGBA"), shadow.filter(ImageFilter.GaussianBlur(18))).convert("RGB")
    frame.paste(img.resize((pw, ph), Image.LANCZOS), (x, y))
    return frame


def placeholder(title, lines):
    """A plain card saying what goes here (Steve films these)."""
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    small = ImageFont.truetype(AVENIR, 28, index=2)
    big = ImageFont.truetype(AVENIR, 54, index=2)
    body = ImageFont.truetype(AVENIR, 34, index=0)
    y = 330
    d.text((W / 2, y), "PLACEHOLDER", font=small, fill=(150, 112, 40), anchor="mm")
    d.text((W / 2, y + 80), title, font=big, fill=INK, anchor="mm")
    for i, line in enumerate(lines):
        d.text((W / 2, y + 170 + i * 52), line, font=body, fill=(80, 88, 84), anchor="mm")
    return img


def highlight(img, p0, p1, k, width=30):
    """The opening's gold highlight, drawn left to right under a line of text (k: 0 to 1)."""
    if k <= 0:
        return img
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    (x0, y0), (x1, y1) = p0, p1
    ImageDraw.Draw(layer).line((x0, y0, x0 + (x1 - x0) * k, y0 + (y1 - y0) * k), fill=(226, 172, 52, 105), width=width)
    return Image.alpha_composite(img.convert("RGBA"), layer.filter(ImageFilter.GaussianBlur(2))).convert("RGB")


# ---------- privacy blurs (Facebook, Messenger, the call card) ----------
FB_MODAL = (500, 33, 1200, 1168)       # the post's window in the 1708x1196 Facebook recordings
FB_BODY = (505, 96, 1185, 1105)         # where posts and comments scroll


def fb_private(img, boundary=None):
    """Everything outside the post window blurred (his friends' photos, contacts). With `boundary`, the comments below
    that line (names, photos, their words, his replies naming them) are blurred too; his own post above stays sharp."""
    out = img.filter(ImageFilter.GaussianBlur(16))
    out.paste(img.crop(FB_MODAL), FB_MODAL[:2])
    if boundary is not None:
        top = int(max(FB_BODY[1], boundary))
        if top < FB_BODY[3]:
            box = (FB_BODY[0], top, FB_BODY[2], FB_BODY[3])
            out.paste(img.crop((box[0] - 20, box[1] - 20, box[2] + 20, box[3] + 20)).filter(ImageFilter.GaussianBlur(9))
                      .crop((20, 20, 20 + box[2] - box[0], 20 + box[3] - box[1])), box[:2])
    return out


class ScrollTracker:
    """Follows how far the Facebook post window has scrolled, so the blur line moves with the comments."""

    def __init__(self, boundary):
        self.boundary, self.prev = boundary, None

    def __call__(self, img):
        g = np.asarray(img.crop(FB_BODY).convert("L").resize(((FB_BODY[2] - FB_BODY[0]) // 2, (FB_BODY[3] - FB_BODY[1]) // 2)),
                       dtype=np.float32)
        if self.prev is not None:
            L = g.shape[0]
            best, err = 0, None
            for s in range(-20, 200):  # half-pixels: content moves up by s when scrolling down
                a, b = (g[0:L - s], self.prev[s:L]) if s >= 0 else (g[-s:L], self.prev[0:L + s])
                e = float(np.mean(np.abs(a - b))) + 0.002 * abs(s)
                if err is None or e < err:
                    best, err = s, e
            self.boundary -= 2 * best
        self.prev = g


def messenger_private(img):
    """Messenger window (338x456): the name and photo in the header and every message blurred; the icons stay."""
    out = img.filter(ImageFilter.GaussianBlur(6))
    out.paste(img.crop((205, 0, 338, 46)), (205, 0))   # call, video, minimise, close
    out.paste(img.crop((0, 410, 338, 456)), (0, 410))   # the message box
    return out


CALL = Image.open(RAW / "screen/call-aunty-32min.png").convert("RGB")


def call_private(img):
    out = img.copy()
    for box in ((26, 22, 200, 76), (294, 218, 330, 252), (26, 364, 70, 410)):  # her name and photo, both small photos
        out.paste(img.crop(box).filter(ImageFilter.GaussianBlur(10)), box[:2])
    return out


# ---------- the timeline ----------
VOICE = {}  # row -> film time the line starts
SOUNDS = []  # (file, film time, gain, src start, length)


class Shot:
    def __init__(self, start, end, fn, streams=()):
        self.start, self.end, self.fn, self.streams = start, end, fn, list(streams)


SHOTS = []


def shot(start, end, streams=()):
    def deco(fn):
        SHOTS.append(Shot(start, end, fn, streams))
        return fn
    return deco


# 1. The opening, as approved (v2), after 1 s of plain white (Steve's fix). Rows 1-2.
O = 1.0
# The v7 re-recording taps Hawkins 0.21 s sooner than the approved take (7.81 s): start the clip that much sooner too.
MAP2_DEMO = json.loads((op.OUT / "map2/demo.json").read_text())
MAP_IN = op.MAP_IN + MAP2_DEMO["tapAt"] - 7.813
MAP2 = Stream(op.OUT / "map2/map.mp4", MAP_IN)
VOICE[1], VOICE[2] = O + 6.6, O + 14.0
for s in MAP2_DEMO["sounds"]:
    if s["name"] in ("tap", "card-open", "rise") and 0 <= s["at"] - MAP_IN < op.MAP_LEN:
        SOUNDS.append((s["name"], O + s["at"] - MAP_IN, {"tap": 0.35, "card-open": 0.35, "rise": 0.45}[s["name"]], 0, None))
_last_map = [None]


@shot(0, O)
def white(t):
    return Image.new("RGB", (W, H), (255, 255, 255))


@shot(O, O + op.DUR, [MAP2])
def opening(t):
    u = t - O
    if u < op.PLAN_AT + op.XF:
        img = MAP2.at(MAP_IN + u)
        _last_map[0] = op.map_frame(img, u)
    if u < op.PLAN_AT:
        return _last_map[0]
    if u < op.PLAN_AT + op.XF:
        return Image.blend(_last_map[0], op.plan_frame(u), ease((u - op.PLAN_AT) / op.XF))
    if u < op.PHOTO_AT:
        return op.plan_frame(u)
    if u < op.PHOTO_AT + op.XF:
        return Image.blend(op.plan_frame(u), op.photo_frame(u), ease((u - op.PHOTO_AT) / op.XF))
    return op.photo_frame(u)


# 2. The montage. Row 3: "So I asked the town ... on the buildings themselves." (17.8 s)
M0 = O + op.DUR            # 26.0
V3 = M0 + 0.4
VOICE[3] = V3
FB1 = Stream(RAW / "screen/fb-post-1-told-here.mov", 0.0)
TRACK = ScrollTracker(boundary=350)
FB2 = Stream(RAW / "screen/fb-post-2-huttons-barkers.mov", 0.0, on_frame=TRACK)
IRE = Stream(RAW / "screen/messenger-ireland-short.mov", 2.0)
CAN = Stream(RAW / "screen/messenger-canada.mov", 4.0)
_back = {}


def back_of(key, img):
    if key not in _back:
        _back[key] = backdrop(img)
    return _back[key]


A_END, B_END, C_END, D_END, E_END, F_END, G_END = V3 + 1.8, V3 + 3.9, V3 + 4.6, V3 + 6.2, V3 + 8.2, V3 + 10.4, V3 + 13.2


@shot(M0, A_END, [FB1])
def fb_post(t):
    u = t - M0
    img = fb_private(FB1.at(min(u, 2.3)))
    f = framed(img, back_of("fb1", img), grow=1 + 0.03 * ease(u / 2.5))
    return label(f, "Facebook", fade_label(t, M0 + 0.3, B_END + 1))


@shot(A_END, B_END, [FB2])
def fb_comments(t):
    u = t - A_END
    img = FB2.at(0.9 + u * 1.7)
    img = fb_private(img, TRACK.boundary - 14)
    f = framed(img, back_of("fb2", img))
    return label(f, "Facebook", fade_label(t, M0 + 0.3, B_END - 0.05))


@shot(B_END, C_END, [IRE])
def msg_ireland(t):
    img = messenger_private(IRE.at(2.0 + (t - B_END) * 2))
    return label(framed(img, back_of("ire", img), maxh=H - 130), "Messenger · Ireland", fade_label(t, B_END + 0.05, C_END + 1))


@shot(C_END, D_END, [CAN])
def msg_canada(t):
    img = messenger_private(CAN.at(4.0 + (t - C_END) * 2))
    return label(framed(img, back_of("can", img), maxh=H - 130), "Messenger · Canada", fade_label(t, C_END - 1, D_END - 0.05))


CALL_SAFE = call_private(CALL)


@shot(D_END, E_END)
def call(t):
    u = (t - D_END) / (E_END - D_END)
    return label(framed(CALL_SAFE, back_of("call", CALL_SAFE), maxh=H - 130, grow=1 + 0.04 * ease(u)),
                 "Messenger · a call with my aunty", fade_label(t, D_END + 0.05, E_END - 0.05))


ARCHIVES = placeholder("County archives", ["Steve films it on Tuesday: a finger on the Hawkins outline on an old plan,",
                                            "then a cut to the 3D Hawkins (only with the staff's yes)."])
SHOP = placeholder("The antiques shop", ["Steve films it on Wednesday morning:", "an old factory map unrolled until it fills the frame."])


@shot(E_END, F_END)
def archives(t):
    return label(ARCHIVES, "County archives", fade_label(t, E_END + 0.1, F_END - 0.05))


@shot(F_END, G_END)
def shop(t):
    return label(SHOP, "Antiques shop", fade_label(t, F_END + 0.1, G_END - 0.05))


# 3. Church's rises. Row 4: "So I built Told Here ... links back to its source." The town waits under the end of row 3.
RISE_DIR = OUT / "rise"
RISE = Stream(RISE_DIR / "map.mp4", 0.0)
R_PLAY = G_END + 2.0                     # the recording starts; Church's is tapped 3.25 s in
VOICE[4] = R_PLAY + 3.25 - 0.1
for s in json.loads((RISE_DIR / "demo.json").read_text())["sounds"]:
    if s["name"] in ("tap", "card-open", "rise"):
        SOUNDS.append((s["name"], R_PLAY + s["at"], {"tap": 0.35, "card-open": 0.35, "rise": 0.45}[s["name"]], 0, None))
R_END = VOICE[4] + 6.0 + 1.2


@shot(G_END, R_END, [RISE])
def rise(t):
    img = RISE.at(max(0.0, t - R_PLAY))
    k0 = ease((t - G_END) / (R_PLAY + 3.2 - G_END))             # a slow push over the town while it waits
    k1 = ease((t - (VOICE[4] + 4.2)) / 2.4)                     # then into the card's sourced fact and its [1]
    if t < R_PLAY + 3.2:
        f = view(img, 1 + 0.05 * k0, W / 2, H / 2)
    else:
        f = view(img, 1 + 0.6 * k1, W / 2 + (1690 - W / 2) * k1, H / 2 + (250 - H / 2) * k1)
    return label(f, "13 factories in 3D · every fact sourced", fade_label(t, VOICE[4] + 0.6, R_END - 0.1))


# 4. Ask, on the live site. Row 5. The recording's search wait is played 3x; the steps list is held at the end.
ASK_DIR = OUT / "ask"
ASK = Stream(ASK_DIR / "map.mp4", 0.0)
A0 = R_END


def ask_src(s):
    if s < 6.2:
        return 1.2 + s
    if s < 7.4:
        return 7.4 + (s - 6.2) * 3
    if s < 15.4:
        return 11.0 + (s - 7.4)
    return min(24.35 + (s - 15.4), 24.8)


def ask_film(c):
    """Film time for a moment of the Ask recording (for its sounds)."""
    if c < 7.4:
        return A0 + c - 1.2
    if c < 11.0:
        return A0 + 6.2 + (c - 7.4) / 3
    if c < 19.0:
        return A0 + 7.4 + (c - 11.0)
    return None


for s in json.loads((ASK_DIR / "demo.json").read_text())["sounds"]:
    ft = ask_film(s["at"]) if s["at"] > 1.2 else None
    if ft and s["name"] in ("tap", "card-open", "rise"):
        SOUNDS.append((s["name"], ft, {"tap": 0.35, "card-open": 0.35, "rise": 0.45}[s["name"]], 0, None))
VOICE[5] = A0 + 3.2
ASK_END = A0 + 21.0


@shot(A0, ASK_END, [ASK])
def ask(t):
    # Wide while the map flies; once the card opens, in on the answer and its source link (readable at player size),
    # then down to the agent's steps as they open, with a gold line under "Our code checked every number and link".
    s = t - A0
    img = ASK.at(ask_src(s))
    if s >= 15.4:
        img = highlight(img, (1536, 687), (1838, 687), ease((s - 17.0) / 1.2), width=20)
    k = ease((s - 11.2) / 1.2)
    k2 = ease((s - 15.5) / 1.2)
    k3 = ease((s - 16.7) / 4.3)  # a slow push while the steps are read, so the frame never sits dead
    f = view(img, 1 + 1.2 * k + 0.1 * k3, W / 2 + (1692 - W / 2) * k, H / 2 + (480 - H / 2) * k + 160 * k2 + 20 * k3)
    f = label(f, "Muse Spark Open · an agent on Baseten", fade_label(t, A0 + 3.0, A0 + 12.0))
    return label(f, "Its tools: search · fly · open card · show picture", fade_label(t, A0 + 12.4, ASK_END - 0.1))


# 5. The voice note on WhatsApp. Row 6, then two seconds of the real voice note ("Hi, so my name's Steve...").
P0 = ASK_END
PHONE = Stream(RAW / "phone-whatsapp-voice-note.mp4", 0.0)
PHONE2 = Stream(RAW / "phone-whatsapp-voice-note.mp4", 660.0)  # 11:00, his caption on the Hawkins photo (far from 10:05)
VOICE[6] = P0 + 0.4
SOUNDS.append(("phone", P0 + 6.0, 2.5, 1.5, 5.9))
PHONE_CUT, P_END = P0 + 12.0, P0 + 15.0


@shot(P0, PHONE_CUT, [PHONE])
def phone(t):
    s = t - P0
    img = PHONE.at(min(max(0.0, (s - 0.6) * 0.8), 9.0))  # recording starts under the narration (it is cancelled at 9.5)
    f = framed(img, back_of("phone", img), maxh=H - 80, grow=1 + 0.03 * ease(s / 12))
    return label(f, "From WhatsApp to Told Here", fade_label(t, P0 + 0.6, P_END + 1))


@shot(PHONE_CUT, P_END, [PHONE2])
def phone_photo(t):
    img = PHONE2.at(660.0 + (t - PHONE_CUT) * 5.3)
    f = framed(img, back_of("phone", img), maxh=H - 80, grow=1.03)
    return label(f, "From WhatsApp to Told Here", fade_label(t, P0 + 0.6, P_END - 0.1))


# 6. The editor on this Mac. Row 7. Stills from the recording, pushed in so the words can be read.
E0 = P_END
ED = RAW / "mac-editor-take2.mov"


def still(path, t):
    return Image.open(__import__("io").BytesIO(subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", str(path), "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
        capture_output=True, check=True).stdout)).convert("RGB")


def focus(img, box):
    """Everything but `box` blurred and washed towards the page colour, so only that part reads."""
    out = Image.blend(img.filter(ImageFilter.GaussianBlur(9)), Image.new("RGB", img.size, (250, 248, 240)), 0.35)
    out.paste(img.crop(box), box[:2])
    return out


ED_WORDS, ED_CARD, ED_MODELS = still(ED, 8.0), still(ED, 48.0), still(ED, 45.0)
ED_WONDER = focus(still(ED, 135.0), (322, 760, 1378, 964))  # only the flagged memory line (his own words) stays sharp
YES = Image.open(RAW / "screen/private-link-said-yes.png").convert("RGB")
VOICE[7] = E0 + 0.5
E1, E2, E3, E4, E_END = E0 + 3.6, E0 + 6.9, E0 + 11.1, E0 + 13.4, E0 + 17.6


@shot(E0, E1)
def ed_words(t):
    k = ease((t - E0) / (E1 - E0))
    return label(view(ED_WORDS, 1.55 + 0.1 * k, 620, 470 + 60 * k), "Muse Voice Transcribe", fade_label(t, E0 + 0.3, E1 - 0.05))


@shot(E1, E2)
def ed_card(t):
    k = ease((t - E1) / (E2 - E1))
    return label(view(ED_CARD, 1.6 + 0.1 * k, 860, 760), "Muse Spark 1.3 · the tidy and the place", fade_label(t, E1 + 0.1, E2 - 0.05))


@shot(E2, E3)
def ed_refused(t):
    k = ease((t - E2) / (E3 - E2))
    img = highlight(ED_MODELS, (334, 240), (1076, 240), ease((t - (E2 + 0.5)) / 1.3), width=26)
    return label(view(img, 1.85 + 0.25 * k, 760 - 40 * k, 250), "Code check: refused", fade_label(t, E2 + 0.1, E3 - 0.05))


@shot(E3, E4)
def ed_wonder(t):
    k = ease((t - E3) / (E4 - E3))
    img = highlight(ED_WONDER, (380, 892), (975, 892), ease((t - (E3 + 0.3)) / 1.0), width=26)
    return label(view(img, 1.5 + 0.08 * k, 850, 862), "Muse Wonder", fade_label(t, E3 + 0.1, E4 - 0.05))


YES_BACK = Image.new("RGB", (W, H), (243, 239, 232))


@shot(E4, E_END)
def yes(t):
    k = ease((t - E4) / (E_END - E4))
    f = framed(YES, YES_BACK, maxw=W - 360, maxh=H - 300, grow=1 + 0.04 * k)
    return label(f, "Their yes, on their own private link", fade_label(t, E4 + 0.1, E_END - 0.05))


# 7. The Hawkins card on the live map (v7 model, corrected names), "Read the whole memory" opened. Row 8.
H0 = E_END
HAWK = Stream(OUT / "hawkins/map.mp4", 10.4)
VOICE[8] = H0 + 0.2
H_END = H0 + 5.0


@shot(H0, H_END, [HAWK])
def hawkins(t):
    u = t - H0
    k = ease((u - 1.8) / 1.6)  # the building and its card, then in on the memory as it opens ("Tebbutt", "Linen Thread")
    img = HAWK.at(10.4 + u)
    return label(view(img, 1.06 + 0.84 * k, W / 2 + (1690 - W / 2) * k, H / 2 + (640 - H / 2) * k), "Shared memory",
                 fade_label(t, H0 + 0.4, H_END - 0.1))


# 8. Their turn. Row 9. Steve's phone at Hawkins (3 Nov), then Church's card with no memories yet and its "Share a memory"
# button. His phone recorded upside down, so every frame turns 180 degrees. The 3D Hawkins on his screen (64.0-66.2 s of
# the original), then a cut to the tilt up the real front to its gable (70.0-74.6 s, at 2.2x); the pavement between is cut.
N0 = H_END
VOICE[9] = N0 + 0.3
STEVE_PHONE = RAW / "steve-4nov/hawkins-phone-demo-3nov-original.mp4"
UP_SCREEN = Stream(STEVE_PHONE, 64.0)
UP_STREET = Stream(STEVE_PHONE, 70.0)
N_CUT = N0 + 2.2
N1 = N_CUT + 2.1
N_END = N1 + 3.0
CHURCH_END = None


@shot(N0, N_CUT, [UP_SCREEN])
def phone_up(t):
    u = t - N0
    img = UP_SCREEN.at(64.0 + u).rotate(180)
    # 1.5 fills the frame from 1280 x 720; view() clamps, so no edge of his picture ever shows
    return label(view(img, 1.62 + 0.10 * ease(u / 2.2), 700, 330), "G. T. Hawkins, on his phone", fade_label(t, N0 + 0.2, N_CUT))


@shot(N_CUT, N1, [UP_STREET])
def phone_street(t):
    u = t - N_CUT
    img = UP_STREET.at(70.0 + u * 2.2).rotate(180)
    return label(view(img, 1.55, 640, 360), "...and on the street, 3 November", fade_label(t, N_CUT + 0.1, N1 - 0.05))


@shot(N1, N_END, [])
def their_turn(t):
    global CHURCH_END
    if CHURCH_END is None:
        CHURCH_END = still(RISE_DIR / "map.mp4", 8.0)
    k = ease((t - N1) / (N_END - N1))
    return label(view(CHURCH_END, 1.7 + 0.15 * k, 1690, 450), "Next: their memories, with their yes", fade_label(t, N1 + 0.1, N_END - 0.05))


# 9. The end. Row 10. Placeholder, a slow drift over the factories, the logo.
F0 = N_END
F1, F2 = F0 + 2.5, F0 + 8.6
VOICE[10] = F0 + 2.8
END = F2 + 2.6
TOWN, LOGO = None, None
STEVE_OUT = placeholder("Steve outside Hawkins", ["Steve films it: phone at his mouth, sending a real short voice note,",
                                                 "the factory behind him."])


@shot(F0, F1)
def steve_out(t):
    return STEVE_OUT


@shot(F1, F2)
def drift(t):
    global TOWN
    if TOWN is None:
        TOWN = still(RISE_DIR / "map.mp4", 0.5)
    k = ease((t - F1) / (F2 - F1 + 1.5))
    f = view(TOWN, 1.08 + 0.12 * k, W / 2 + 60 * k, H / 2 + 30 * k)
    return label(f, "Told Here · every place has a voice · told-here.vercel.app", fade_label(t, F1 + 1.4, END + 1))


@shot(F2, END)
def logo(t):
    global LOGO
    if LOGO is None:
        LOGO = still(op.OUT / "map2/map.mp4", 4.6)
    k = ease((t - F2) / 0.6)
    f = view(LOGO, 1.25, 944, 540)
    if t < F2 + 0.6:
        f = Image.blend(drift(F2 - 0.01), f, k)
    return label(f, "Told Here · every place has a voice · told-here.vercel.app", fade_label(t, F1 + 1.4, END + 1))


def frame_at(t):
    for sh in SHOTS:
        if sh.start <= t < sh.end:
            return sh
    return SHOTS[-1]


def render_video(path):
    enc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(path)],
                           stdin=subprocess.PIPE)
    current = None
    for n in range(int(round(END * FPS))):
        t = n / FPS
        sh = frame_at(t)
        if sh is not current:
            for s in current.streams if current else []:
                s.close()  # each recording is used by one shot only
            current = sh
            print(f"{t:6.2f} {sh.fn.__name__}", flush=True)
        enc.stdin.write(sh.fn(t).tobytes())
    enc.stdin.close()
    enc.wait()


# ---------- sound ----------
def load(path, start=0.0, length=None):
    cmd = ["ffmpeg", "-loglevel", "error", "-ss", str(start)] + (["-t", str(length)] if length else []) + \
          ["-i", str(path), "-vn", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.float32).reshape(-1, 2)


def place(bus, clip, at, gain):
    i = int(round(at * SR))
    j = min(len(bus), i + len(clip))
    if j > i:
        bus[i:j] += clip[: j - i] * gain


def render_audio(path):
    """Voice first; the app's tour music under it, up in the gaps, out at the end; app sounds where the page played them."""
    n = int(END * SR) + SR
    voice, fx = np.zeros((n, 2), np.float32), np.zeros((n, 2), np.float32)
    takes = {1: "row-01-take-1", 2: "row-02-take-1", 3: "row-03-take-1", 4: "row-04-take-1", 5: "row-05-take-2",
             6: "row-06-take-1", 7: "row-07-take-4", 8: "row-08-take-1", 9: "row-09-take-1", 10: "row-10-take-1"}
    for row, at in VOICE.items():
        place(voice, load(VO / f"{takes[row]}.m4a"), at, 2.0)
    for name, at, gain, src, length in SOUNDS:
        f = RAW / "phone-whatsapp-voice-note.mp4" if name == "phone" else SND / f"{name}.mp3"
        clip = load(f, src, length)
        if name == "phone":  # soft edges on the cut-out of the real voice note
            r = np.ones(len(clip), np.float32)
            m = int(0.08 * SR)
            r[:m], r[-m:] = np.linspace(0, 1, m), np.linspace(1, 0, m)
            clip = clip * r[:, None]
            place(voice, clip, at, gain)
        else:
            place(fx, clip, at, gain)
    # Music: 0.16 under speech, 0.30 in gaps longer than about a second, faded in at the start and out at the end.
    music = load(SND / "tour-music.mp3", 0, END + 1)[:n]
    music = np.pad(music, ((0, n - len(music)), (0, 0)))
    hop = SR // 20
    env = np.abs(np.pad(voice[:, 0], (0, -n % hop))).reshape(-1, hop).max(axis=1)
    speaking = env > 0.02
    near = np.convolve(speaking.astype(float), np.ones(25), "same") > 0  # within about 0.6 s of speech
    gain = np.where(near, 0.16, 0.30)
    k = np.ones(9) / 9
    for _ in range(3):
        gain = np.convolve(np.pad(gain, 4, mode="edge"), k, "valid")  # about a 0.4 s ramp
    g = np.repeat(gain, hop)[:n]
    tt = np.arange(n) / SR
    g = g * np.clip(tt / 1.2, 0, 1) * np.clip((END - 0.2 - tt) / 2.6, 0, 1)
    g = np.where(tt > END - 4.5, np.maximum(g, 0.30 * np.clip((END - 0.2 - tt) / 2.6, 0, 1)), g)  # the end swells, then out
    mix = voice + fx + music * g[:, None]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-",
                    "-af", "volume=1.15,alimiter=limit=0.8:level=disabled", "-t", str(END), "-c:a", "pcm_s16le", str(path)],
                   input=mix.astype(np.float32).tobytes(), check=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[1] == "sheet":
        # still frames at the given film times, for checking (times must go forwards)
        for a in sys.argv[2:]:
            t = float(a)
            frame_at(t).fn(t).save(OUT / f"check-{t:07.2f}.jpg", quality=90)
        sys.exit()
    print(f"film length {END:.1f} s; voice rows at", {k: round(v, 2) for k, v in VOICE.items()})
    render_audio(OUT / "audio.wav")
    render_video(OUT / "video.mp4")
    final = OUT / "told-here-rough-cut-v3.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(OUT / "video.mp4"), "-i", str(OUT / "audio.wav"),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(final)], check=True)
    print(final)
