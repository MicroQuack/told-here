# Lays the map's own sound files under the sound_demo.mjs frames at the logged times and app levels (1 Nov).
# Run: python3 tools/map_check/sound_demo_mix.py out/sound-demo-1nov  -> out/sound-demo-1nov/told-here-sounds-demo.mp4
import json, subprocess, sys
OUT = sys.argv[1]
GAIN = {"hum": 0.32, "tap": 0.3, "card-open": 0.22, "card-close": 0.26, "rise": 0.35, "clock-in": 0.5, "press": 0.3, "skiving": 0.3}
FADE = {"hum": 2.5, "rise": 0.3, "press": 0.4, "skiving": 0.4}
d = json.load(open(f"{OUT}/demo.json"))
start = min(s["at"] for s in d["sounds"]) - 1.5
frames = [f for f in d["frames"] if f["at"] >= start - 1]
end = frames[-1]["at"]
with open(f"{OUT}/frames/frames.txt", "w") as fh:
    for a, b in zip(frames, frames[1:] + [None]):
        fh.write(f"file '{a['file'].split('/')[-1]}'\nduration {max(0.001, (b['at'] if b else end + 0.5) - max(a['at'], start)):.4f}\n")
    fh.write(f"file '{frames[-1]['file'].split('/')[-1]}'\n")
ins, parts = [], []
for i, s in enumerate(d["sounds"]):
    ins += ["-i", f"map/sounds/{s['name']}.mp3"]
    delay = int((s["at"] - start) * 1000)
    f = FADE.get(s["name"], 0.05)
    loop = ",aloop=loop=-1:size=2e9" if s["name"] == "hum" else ""
    parts.append(f"[{i + 1}]aformat=channel_layouts=mono{loop},atrim=0:{end - start + 1:.2f},afade=t=in:d={f},volume={GAIN[s['name']]},adelay={delay}|{delay}[a{i}]")
n = len(d["sounds"])
# The app plays at these levels relative to each other; the whole mix is raised by 10 dB (limited) so it can be heard on a laptop.
fc = ";".join(parts) + ";" + "".join(f"[a{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0:duration=longest,volume=10dB,alimiter=limit=0.8:level=false,atrim=0:{end - start + 0.5:.2f},afade=t=out:st={end - start - 0.5:.2f}:d=1[mix]"
cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{OUT}/frames/frames.txt"] + ins + [
    "-filter_complex", fc, "-map", "0:v", "-map", "[mix]", "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "20",
    "-c:a", "aac", "-b:a", "160k", "-shortest", f"{OUT}/told-here-sounds-demo.mp4"]
subprocess.run(cmd, check=True)
print("start", round(start, 2), "length", round(end - start, 2))
