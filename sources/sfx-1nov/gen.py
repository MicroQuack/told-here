# ElevenLabs sound effects for Told Here (1 Nov). Two takes each; raw files kept here, picks go to map/sounds/.
import json, os, sys, urllib.request
key = os.environ["ELEVENLABS_API_KEY"]
SFX = {
  "rise": ("Soft deep low rumble of heavy brickwork settling into the ground, gentle and distant, slowly settles to silence, no crash, no impact", 2.0),
  "rise2": ("A smooth deep continuous low rumble, like heavy stone sliding slowly upward and then settling, soft and distant, swells gently and fades out, no knocks, no thuds, no crash", 2.2),
  "card-open": ("A single soft quiet swish of a thick paper page being turned, close, gentle, short", 0.8),
  "card-close": ("A soft quiet swish of a leather-bound book cover closing gently, muted, short", 0.7),
  "tap": ("A tiny soft muted click, like a small leather press closing, dull and warm, very short, no ring", 0.5),
  "chime": ("A gentle warm single chime, soft felt piano note with a faint small bell, calm and kind, fades out smoothly", 1.6),
  "intro": ("A soft single tap of a pin landing on paper, followed by a faint airy shimmer that fades away, gentle and quiet", 1.8),
}
for name, (text, dur) in SFX.items():
    if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
    for take in (1, 2):
        out = f"{name}-{take}.mp3"
        if os.path.exists(out): continue
        req = urllib.request.Request("https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128",
            data=json.dumps({"text": text, "duration_seconds": dur, "prompt_influence": 0.5, "model_id": "eleven_text_to_sound_v2"}).encode(),
            headers={"xi-api-key": key, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r: open(out, "wb").write(r.read())
        print("made", out, os.path.getsize(out))
