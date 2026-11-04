"""Ask SAM 3.1 for an object in a photo and save a full-size black-and-white mask PNG per match.

Usage: python sam_mask.py <image> "<noun phrase>" <out_prefix>
Writes <out_prefix>-<id>.png (white = object) and <out_prefix>.json (boxes, sizes, raw answer).
"""
import base64, json, os, re, sys, zlib, struct
from openai import OpenAI

sys.path.insert(0, os.path.dirname(__file__))
from meta_sam_codec import decode_mask_to_raster
from meta_sam_codec._types import SegmentationMask


def png(path, width, height, rows):
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    img, prompt, out = sys.argv[1:4]
    mime = "image/png" if img.lower().endswith(".png") else "image/jpeg"
    b64 = base64.b64encode(open(img, "rb").read()).decode()
    client = OpenAI(base_url="https://api.meta.ai/v1", api_key=os.environ["META_API_KEY"])
    text = []
    with client.responses.stream(model="sam-3.1", metadata={"include_confidence": "true"}, input=[{"type": "message", "role": "user", "content": [
            {"type": "input_text", "text": prompt},
            {"type": "input_image", "image_url": f"data:{mime};base64,{b64}"}]}]) as s:
        for e in s:
            if e.type == "response.output_text.delta":
                text.append(e.delta)
    text = "".join(text)
    found = []
    for m in re.finditer(r"(\d+)<\|box;([^|]*)\|><\|mask;([^|]*)\|>", text):
        oid = m.group(1)
        box = dict(kv.split("=", 1) for kv in m.group(2).split(";") if "=" in kv)
        mask = dict(kv.split("=", 1) for kv in m.group(3).split(";") if "=" in kv)
        mh, mw, payload = mask["data"].split(",", 2)
        mh, mw = int(mh), int(mw)
        enc = "lossless" if payload.startswith("~") else "one_bit"
        raster = decode_mask_to_raster(SegmentationMask(enc, mw, mh, payload))
        W, H = int(box["w"]), int(box["h"])
        x1, y1 = int(box["x1"]), int(box["y1"])
        rows = [bytearray(W) for _ in range(H)]
        for y in range(mh):
            row = rows[y1 + y]
            for x in range(mw):
                if raster[y * mw + x]:
                    row[x1 + x] = 255
        png(f"{out}-{oid}.png", W, H, rows)
        found.append({"id": oid, "box": [x1, y1, int(box["x2"]), int(box["y2"])], "w": W, "h": H,
                      "confidence": box.get("c"), "mask_png": f"{out}-{oid}.png"})
    json.dump({"image": img, "prompt": prompt, "found": found, "raw": text[:300]}, open(f"{out}.json", "w"), indent=2)
    print(json.dumps(found, indent=1) if found else "no match: " + text[:200])


if __name__ == "__main__":
    main()
