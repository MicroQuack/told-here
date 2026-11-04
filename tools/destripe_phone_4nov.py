"""Takes the rolling dark bands out of a phone screen filmed in daylight (the screen's PWM flicker against the camera's
rolling shutter), for Steve's 3 Nov Hawkins clip in the film's opening (4 Nov).

Each frame: the screen is the column band between the phone's bezels; on every row, the 95th percentile of the bright
screen pixels is the map's light background (the app's map is near-uniform there), so its departure from a smooth
trend down the screen is the band. Rows are divided by that factor (the thumb and the dark bezel are left alone), then
the screen gets a little contrast back. Used by tools/demo_v10_4nov.py through `clean(frame)`.
"""
import numpy as np
from PIL import Image, ImageFilter

X0, X1 = 500, 1062        # the screen's columns in the 1280x720 upright clip (25-28 s), inside the bezels
GLOW = 0.10               # how much contrast comes back after the bands are gone


def _smooth(v, sigma):
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(v, r, mode="edge"), k, "valid")


def clean(img):
    a = np.asarray(img, dtype=np.float32)
    scr = a[:, X0:X1]
    lum = scr.mean(axis=2)
    bright = lum > 120                                  # the map and the UI, not the bezel or a dark roof
    p95 = np.array([np.percentile(row[m], 95) if m.sum() > 40 else np.nan for row, m in zip(lum, bright)])
    ok = ~np.isnan(p95)
    if ok.sum() < 50:
        return img
    p95 = np.interp(np.arange(len(p95)), np.where(ok)[0], p95[ok])
    trend = _smooth(p95, 70)
    factor = np.clip(p95 / trend, 0.75, 1.25)
    factor = _smooth(factor, 3)
    out = a.copy()
    fixed = scr / factor[:, None, None]
    mean = fixed.mean(axis=(0, 1), keepdims=True)
    fixed = mean + (fixed - mean) * (1 + GLOW)
    out[:, X0:X1] = fixed
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


if __name__ == "__main__":
    import sys
    for src, dst in zip(sys.argv[1::2], sys.argv[2::2]):
        clean(Image.open(src).convert("RGB")).save(dst)
