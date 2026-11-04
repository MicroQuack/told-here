# Trim, fade and level the picked takes to -26 LUFS mono 64 kbps for map/sounds/ (1 Nov). One ffmpeg at a time.
import re, subprocess
PICKS = {"rise": "rise2-2", "card-open": "card-open-1", "card-close": "card-close-1", "tap": "tap-2", "chime": "chime-2"}
OUT = "../../map/sounds/"
# The rumble read as a hiss in the demo mix (Gemini, 1 Nov): keep only its low end.
EXTRA = {"rise": "lowpass=f=320:p=2,lowpass=f=320:p=2,highpass=f=35,"}
def run(a): return subprocess.run(a, capture_output=True, text=True).stderr
def lufs(path, af=""):
    e = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", (af + "," if af else "") + "ebur128=peak=true", "-f", "null", "-"])
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1])
def dur(path): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))
for name, src in PICKS.items():
    tmp = f"tmp-{name}.wav"
    run(["ffmpeg", "-y", "-i", f"{src}.mp3", "-af", "silenceremove=start_periods=1:start_threshold=-55dB," + EXTRA.get(name, "") + "anull", "-ac", "1", tmp])
    d = dur(tmp); i, p = lufs(tmp)
    # Short clicks have no loudness reading (under 0.4 s), so they are levelled by peak: -8 dBFS.
    g = min(-26 - i, -1.5 - p) if d > 1 else -8 - p
    fo = min(0.12, d * 0.3)
    af = f"afade=t=in:d=0.004,afade=t=out:st={d - fo:.3f}:d={fo:.3f},volume={g:.2f}dB"
    run(["ffmpeg", "-y", "-i", tmp, "-af", af, "-ar", "44100", "-ac", "1", "-b:a", "64k", OUT + name + ".mp3"])
    print(name, f"{d:.2f}s", "in", i, p, "out", lufs(OUT + name + ".mp3"))
# For the demo video only (browsers stay silent on a first visit): tap as the pin lands, the shimmer under it.
run(["ffmpeg", "-y", "-i", "tap-2.mp3", "-i", "intro-1.mp3", "-filter_complex",
     "[1]adelay=90|90,volume=0.8[s];[0][s]amix=inputs=2:normalize=0,afade=t=out:st=1.7:d=0.2", "-ac", "2", "-b:a", "128k", "intro-for-video.mp3"])
print("intro", lufs("intro-for-video.mp3"))
