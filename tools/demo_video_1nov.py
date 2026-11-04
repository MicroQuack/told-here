"""Cut Steve's 1 Nov screen recording into the Told Here first look, with the sound rebuilt from the app's files.

Usage: python3 tools/demo_video_1nov.py      (writes out/demo-video-1nov/told-here-first-look-v2b.mp4)
Cut list and sound plan: NEXT-DEMO-VIDEO-1NOV.md, section "Plan (1 Nov)". Times are seconds in the recording.
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "out/demo-video-1nov/raw/steve-screen-recording-1nov.mov"
SND = ROOT / "map/sounds"
OUT = ROOT / "out/demo-video-1nov/told-here-first-look-v2b.mp4"

# (start, end) in the recording, in film order. v2 (Steve's notes on v1): the whole tour in his order, every line.
SEGS = [(5.2, 11.3),     # intro: starts once the pin is solid (fades in from white), then the typed card
        (13.9, 244.0)]   # Start the tour to the end over town; her end line, then the music fades out
# v1 cut list (88.6 s, end line moved last): NEXT-DEMO-VIDEO-1NOV.md, "Plan (1 Nov)".


def at(src):
    """Film time of a recording time (the segment that holds it)."""
    t = 0.0
    for a, b in SEGS:
        if a <= src <= b:
            return t + src - a
        t += b - a
    raise ValueError(src)


LENGTH = sum(b - a for a, b in SEGS)
# Eleanor's lines. Stop names in the tour box change as each flight starts (measured on the recording); her line
# starts on arrival, 3 s later (FLY_MS). Intro: 1 s after sound wakes at the click (14.7); end: as the last flight starts.
FLIGHTS = {"st-james-works": 28.8, "churchs": 51.8, "barratt": 71.9, "express-boot": 89.0, "speedwell-works": 110.5,
           "manfield": 127.0, "true-form": 146.7, "crockett-jones": 163.6, "trickers": 179.9,
           "globe-leather-works": 194.7, "hawkins": 209.2}
VOICE = [("intro", 15.92)] + [(k, t + 3.1) for k, t in FLIGHTS.items()] + [("end", 228.2)]
VDUR = {"intro": 12.88, "st-james-works": 18.56, "churchs": 15.6, "barratt": 12.4, "express-boot": 17.04,
        "speedwell-works": 13.2, "manfield": 16.48, "true-form": 12.56, "crockett-jones": 12.88, "trickers": 10.48,
        "globe-leather-works": 11.28, "hawkins": 14.56, "end": 12.96}
# Effects at the app's SOUNDS levels: (file, recording time, level). Each building rises just after the camera arrives.
FX = [("whistle", 14.8, 0.3)] + [(f, t + 3.3, lv) for t in FLIGHTS.values() for f, lv in (("rise", 0.7), ("clock-in", 0.8))]
HUM_FROM = at(14.7)  # sound turns on with the tour
FADE_OUT = 2.5

voice_spans = [(at(s), at(s) + VDUR[f]) for f, s in VOICE]


def duck(t):
    return any(a <= t <= b for a, b in voice_spans)


def music_expr():
    # 0.4, down to 0.17 over 0.5 s when she starts, back over 0.9 s when she stops (map/index.html), fade at the end.
    e = "0.4"
    for a, b in voice_spans:
        e = (f"if(between(t,{a:.2f},{b:.2f}),0.4-0.23*min(1,(t-{a:.2f})/0.5),"
             f"if(between(t,{b:.2f},{b + 0.9:.2f}),0.17+0.23*(t-{b:.2f})/0.9,{e}))")
    return f"({e})*min(1,t/1.0)*min(1,max(0,({LENGTH:.2f}-t)/{FADE_OUT}))"


def fxgain_expr():
    # every effect and the hum go to 0.35 while she speaks (audio.out gain)
    e = "1"
    for a, b in voice_spans:
        e = f"if(between(t,{a:.2f},{b + 0.6:.2f}),0.35,{e})"
    return e


def main():
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for a, b in SEGS:
        cmd += ["-ss", f"{a}", "-t", f"{b - a}", "-i", str(RAW)]
    n = len(SEGS)
    cmd += ["-i", str(SND / "tour-music.mp3"), "-stream_loop", "-1", "-i", str(SND / "hum.mp3")]
    for f, _ in VOICE:
        cmd += ["-i", str(SND / f"tour/{f}.mp3")]
    for f, _, _ in FX:
        cmd += ["-i", str(SND / f"{f}.mp3")]
    g = []
    # picture: 30 fps, pad 36 px of white on top (the app's header is white) to make 1920x1080 without cropping
    for i in range(n):
        fade = ",fade=t=in:st=0:d=0.6:color=white" if i == 0 else ""  # white to the solid pin, no grey frame
        g.append(f"[{i}:v]fps=30,setpts=PTS-STARTPTS,setsar=1{fade}[v{i}]")
    g.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[vout]")
    mi, hi = n, n + 1
    g.append(f"[{mi}:a]atrim=0:{LENGTH:.2f},asetpts=PTS-STARTPTS,volume='{music_expr()}':eval=frame[mus]")
    g.append(f"[{hi}:a]atrim=0:{LENGTH - HUM_FROM:.2f},asetpts=PTS-STARTPTS,afade=t=in:d=2.5,volume=0.32,"
             f"adelay={HUM_FROM * 1000:.0f}:all=1[hum0]")
    mixin = ["[mus]"]
    k = hi + 1
    for j, (f, s) in enumerate(VOICE):
        g.append(f"[{k}:a]adelay={at(s) * 1000:.0f}:all=1[vo{j}]")
        mixin.append(f"[vo{j}]")
        k += 1
    fxin = ["[hum0]"]
    for j, (f, s, lv) in enumerate(FX):
        g.append(f"[{k}:a]volume={lv},adelay={at(s) * 1000:.0f}:all=1[fx{j}]")
        fxin.append(f"[fx{j}]")
        k += 1
    g.append("".join(fxin) + f"amix=inputs={len(fxin)}:normalize=0:duration=longest,"
             f"volume='{fxgain_expr()}*min(1,max(0,({LENGTH:.2f}-t)/{FADE_OUT}))':eval=frame[fxbus]")
    mixin.append("[fxbus]")
    g.append("".join(mixin) + f"amix=inputs={len(mixin)}:normalize=0:duration=first,"
             f"atrim=0:{LENGTH:.2f},loudnorm=I=-16:TP=-1.5:LRA=11[aout]")
    cmd += ["-filter_complex", ";".join(g), "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-t", f"{LENGTH:.2f}", str(OUT)]
    print(f"length {LENGTH:.1f} s; voice at", [round(a, 1) for a, _ in voice_spans])
    subprocess.run(cmd, check=True)
    print(OUT)


if __name__ == "__main__":
    main()
