"""Demo film opening (2 Nov; v2 after Steve's yes to the 20 s test): rows 1-2 of draft 7 in Steve's own voice.
0-13.6 s the site's logo intro, then the live map flies to Hawkins and the card shows his memory; 13.6-19.6 s
Goad's 1899 plan drifts to "Waukerz Boot Fac." and a gold highlight draws under it; 19.6-25 s his photo, whole.
Music is the app's own tour music; app sounds are laid where the page played them (map/demo.json).

Run (one render at a time; check `pgrep -lf "chrome-headless-shell|ffmpeg|[Bb]lender"` first):
  node tools/map_check/hawkins_open.mjs out/meta-video-2nov/test-opening/map2   (then make map.mp4, see README there)
  .venv/bin/python tools/demo_test_opening_2nov.py
"""
import json, subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out/meta-video-2nov/test-opening"
RAW = ROOT / "out/meta-video-2nov/raw/narration"
PLAN = ROOT / "map/img/overstone-dunster-1899-plan.jpg"
PHOTO = ROOT.parent / "contributions/steve-hodges/hawkins-sunset-pigeons-from-linen-and-thread.jpg"
W, H, FPS, DUR = 1920, 1080, 30, 25.0
MAP_IN, MAP_LEN = 0.4, 13.6       # start of the map clip used (the site's own logo intro), and how long it runs
PLAN_AT, PHOTO_AT, XF = 13.6, 19.6, 0.5
FONT = ImageFont.truetype("/System/Library/Fonts/Avenir Next.ttc", 30, index=2)  # Demi Bold

ease = lambda k: 0.0 if k <= 0 else 1.0 if k >= 1 else k * k * (3 - 2 * k)


def view(img, scale, cx, cy):
    """Img scaled by `scale` around source point (cx, cy) into the frame, clamped so no edge ever shows."""
    iw, ih = img.size
    vw, vh = W / scale, H / scale
    cx = min(max(cx, vw / 2), iw - vw / 2)
    cy = min(max(cy, vh / 2), ih - vh / 2)
    x0, y0 = cx - vw / 2, cy - vh / 2
    return img.transform((W, H), Image.AFFINE, (1 / scale, 0, x0, 0, 1 / scale, y0), resample=Image.BICUBIC)


def label(frame, text, alpha):
    """A small white label bottom left, like the app's own buttons."""
    if alpha <= 0:
        return frame
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    tw = d.textlength(text, font=FONT)
    x, y, pw, ph = 56, H - 112, tw + 44, 58
    d.rounded_rectangle((x, y, x + pw, y + ph), 10, fill=(255, 255, 255, int(240 * alpha)))
    d.text((x + 22, y + 11), text, font=FONT, fill=(31, 42, 40, int(255 * alpha)))
    return Image.alpha_composite(frame.convert("RGBA"), layer).convert("RGB")


def fade_label(t, start, end):
    return min(ease((t - start) / 0.4), ease((end - t) / 0.4))


def map_frames():
    cmd = ["ffmpeg", "-loglevel", "error", "-ss", str(MAP_IN), "-t", str(MAP_LEN + XF), "-i", str(OUT / "map2/map.mp4"),
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    while chunk := p.stdout.read(W * H * 3):
        yield Image.frombytes("RGB", (W, H), chunk)


def map_frame(img, t):
    # A slow push towards the building and the card once it has risen (screen recording, so no edges to show).
    k = ease((t - 9.0) / 4.6)
    return label(view(img, 1 + 0.16 * k, W / 2 + 330 * k, H / 2 + 20 * k), "Told Here · built for Meta's hackathon",
                 fade_label(t, 7.2, 11.6))


PLAN_IMG = Image.open(PLAN).convert("RGB")
# "WAUKERZ BOOT FAC." in the plan's pixels (measured on the file): left end and right end of the line of letters.
WK = ((622, 490), (948, 534))


def plan_frame(t):
    k = ease((t - PLAN_AT) / 5.4)
    img = PLAN_IMG.copy()
    hk = ease((t - (PLAN_AT + 2.6)) / 1.6)  # the highlight draws left to right once the drift has slowed
    if hk > 0:
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        (x0, y0), (x1, y1) = WK
        xe, ye = x0 + (x1 - x0) * hk, y0 + (y1 - y0) * hk
        ImageDraw.Draw(layer).line((x0, y0, xe, ye), fill=(226, 172, 52, 105), width=34)
        img = Image.alpha_composite(img.convert("RGBA"), layer.filter(ImageFilter.GaussianBlur(2))).convert("RGB")
    frame = view(img, 1.2 + 1.0 * k, 800 - 15 * k, 500 + 3 * k)
    return label(frame, "Goad's fire-insurance plan, 1899", fade_label(t, PLAN_AT + 0.6, PHOTO_AT - 0.2))


PHOTO_IMG = Image.open(PHOTO).convert("RGB")
BACK = view(PHOTO_IMG.filter(ImageFilter.GaussianBlur(40)), W / PHOTO_IMG.width, PHOTO_IMG.width / 2, PHOTO_IMG.height / 2)
BACK = Image.blend(BACK, Image.new("RGB", (W, H), (18, 14, 12)), 0.62)


def photo_frame(t):
    # His photo whole, at its own shape, on a dark blur of itself; it grows very slightly, edges always in frame.
    k = ease((t - PHOTO_AT) / (DUR - PHOTO_AT))
    s = (H - 96) / PHOTO_IMG.height * (1 + 0.035 * k)
    pw, ph = int(PHOTO_IMG.width * s), int(PHOTO_IMG.height * s)
    frame = BACK.copy()
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rectangle(((W - pw) // 2, (H - ph) // 2 + 10, (W + pw) // 2, (H + ph) // 2 + 10), fill=(0, 0, 0, 150))
    frame = Image.alpha_composite(frame.convert("RGBA"), shadow.filter(ImageFilter.GaussianBlur(18))).convert("RGB")
    frame.paste(PHOTO_IMG.resize((pw, ph), Image.LANCZOS), ((W - pw) // 2, (H - ph) // 2))
    return label(frame, "Hawkins from my window, 2015", fade_label(t, PHOTO_AT + 0.6, DUR + 1))


def render_video(path):
    enc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(path)],
                           stdin=subprocess.PIPE)
    maps = map_frames()
    last_map = None
    for n in range(int(DUR * FPS)):
        t = n / FPS
        if t < PLAN_AT + XF:
            last_map = map_frame(next(maps, None) or last_map, t)
        if t < PLAN_AT:
            f = last_map
        elif t < PLAN_AT + XF:
            f = Image.blend(last_map, plan_frame(t), ease((t - PLAN_AT) / XF))
        elif t < PHOTO_AT:
            f = plan_frame(t)
        elif t < PHOTO_AT + XF:
            f = Image.blend(plan_frame(t), photo_frame(t), ease((t - PHOTO_AT) / XF))
        else:
            f = photo_frame(t)
        enc.stdin.write(f.tobytes())
    enc.stdin.close()
    enc.wait()


def render_audio(path):
    """Voice first; the app's tour music low under it, rising at the end; app sounds where the page played them."""
    demo = json.loads((OUT / "map2/demo.json").read_text())
    fx = {"tap": 0.35, "card-open": 0.35, "rise": 0.45}
    sounds = [(s["name"], s["at"] - MAP_IN) for s in demo["sounds"] if s["name"] in fx and 0 <= s["at"] - MAP_IN < MAP_LEN]
    inputs = ["-i", str(RAW / "row-01-take-1.m4a"), "-i", str(RAW / "row-02-take-1.m4a"), "-i", str(ROOT / "map/sounds/tour-music.mp3")]
    for name, _ in sounds:
        inputs += ["-i", str(ROOT / f"map/sounds/{name}.mp3")]
    f = ["[0]adelay=6600:all=1,volume=2.0[v1]", "[1]adelay=14000:all=1,volume=2.0[v2]",
         f"[2]atrim=0:{DUR},volume='0.16+0.2*between(t,21.2,40)*min(1,(t-21.2)/1.5)':eval=frame,"
         f"afade=t=in:d=1.2,afade=t=out:st={DUR - 1.6}:d=1.6[m]"]
    mix = "[v1][v2][m]"
    for i, (name, at) in enumerate(sounds):
        f.append(f"[{i + 3}]adelay={int(at * 1000)}:all=1,volume={fx[name]}[s{i}]")
        mix += f"[s{i}]"
    f.append(f"{mix}amix=inputs={3 + len(sounds)}:normalize=0,atrim=0:{DUR},volume=1.45,"
             "alimiter=limit=0.84:level=disabled[a]")  # about -16 LUFS online, peaks under -1.5 dB
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", ";".join(f), "-map", "[a]",
                    "-c:a", "pcm_s16le", "-ar", "48000", str(path)], check=True)


if __name__ == "__main__":
    render_audio(OUT / "audio.wav")
    render_video(OUT / "video.mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(OUT / "video.mp4"), "-i", str(OUT / "audio.wav"),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    str(OUT / "told-here-opening-test-v2.mp4")], check=True)
    print(OUT / "told-here-opening-test-v2.mp4")
