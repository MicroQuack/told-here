"""Steadies a hand-held clip (Steve, 4 Nov: "my wobbly phone footage"): the slow move he meant stays, the shake goes.

Tracks corners on the brickwork from frame to frame (OpenCV), takes the camera's path as moves, turns and zooms
(a similarity transform), smooths that path over about a second, and moves each frame by the difference. A small zoom
hides the edges the correction would show; the script prints the largest correction so the zoom can be checked.
Writes a new clip next to nothing of his: the original stays as it is.

  .venv/bin/python tools/steady_clip_4nov.py IN.mp4 START LENGTH OUT.mp4 [SMOOTH_FRAMES: 0 one smooth curve, -1 with perspective] [ZOOM]
"""
import subprocess, sys

import cv2
import numpy as np


def read(path, start, length):
    w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                    "stream=width,height", "-of", "csv=p=0", path], capture_output=True,
                                   text=True).stdout.strip().split(",")[:2])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(length), "-i", path, "-f", "rawvideo",
                          "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def path_of(frames):
    """Per frame: dx, dy, turn and log-zoom from the frame before."""
    moves = [np.zeros(4)]
    prev = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
    for f in frames[1:]:
        cur = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        pts = cv2.goodFeaturesToTrack(prev, maxCorners=500, qualityLevel=0.01, minDistance=16, blockSize=7)
        nxt, ok, _ = cv2.calcOpticalFlowPyrLK(prev, cur, pts, None)
        good = ok.ravel() == 1
        m, _ = cv2.estimateAffinePartial2D(pts[good], nxt[good], method=cv2.RANSAC, ransacReprojThreshold=2.0)
        if m is None:
            moves.append(np.zeros(4))
        else:
            s = np.hypot(m[0, 0], m[1, 0])
            moves.append(np.array([m[0, 2], m[1, 2], np.arctan2(m[1, 0], m[0, 0]), np.log(s)]))
        prev = cur
    return np.cumsum(np.array(moves), axis=0)


def smooth(path, n):
    """The path averaged over n frames; n = 0 fits one smooth curve (a cubic) to the whole move instead."""
    if n == 0:
        t = np.linspace(-1, 1, len(path))
        return np.stack([np.polyval(np.polyfit(t, path[:, i], 3), t) for i in range(path.shape[1])], axis=1)
    k = np.ones(n) / n
    pad = np.pad(path, ((n // 2, n - 1 - n // 2), (0, 0)), mode="edge")
    return np.stack([np.convolve(pad[:, i], k, "valid") for i in range(path.shape[1])], axis=1)


def steady_perspective(frames, zoom):
    """As main(), with the building's perspective as well: the frame's four corners are followed through each
    frame-to-frame homography, each corner's path gets one smooth curve, and every frame is warped from where its
    corners are to where they should be. Better for a tilt up a flat front (the keystone changes as the phone tips)."""
    h, w = frames.shape[1:3]
    box = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    cum, seen = np.eye(3), [box]
    prev = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
    for f in frames[1:]:
        cur = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        pts = cv2.goodFeaturesToTrack(prev, maxCorners=600, qualityLevel=0.01, minDistance=14, blockSize=7)
        nxt, ok, _ = cv2.calcOpticalFlowPyrLK(prev, cur, pts, None)
        good = ok.ravel() == 1
        hm, _ = cv2.findHomography(pts[good], nxt[good], cv2.RANSAC, 2.0)
        cum = (hm if hm is not None else np.eye(3)) @ cum
        seen.append(cv2.perspectiveTransform(box[None], cum)[0])
        prev = cur
    seen = np.array(seen).reshape(len(frames), 8)
    want = smooth(seen, 0)
    c = np.array([[zoom, 0, w / 2 * (1 - zoom)], [0, zoom, h / 2 * (1 - zoom)], [0, 0, 1]])
    out = []
    for f, a, b in zip(frames, seen.reshape(-1, 4, 2), want.reshape(-1, 4, 2)):
        m = c @ cv2.getPerspectiveTransform(np.float32(a), np.float32(b))
        out.append(cv2.warpPerspective(f, m, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT))
    print(f"{len(frames)} frames; largest corner correction {np.abs(want - seen).max():.1f} px; zoom {zoom}")
    return out


def main():
    src, start, length, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    n = int(sys.argv[5]) if len(sys.argv) > 5 else 31
    zoom = float(sys.argv[6]) if len(sys.argv) > 6 else 1.08
    frames = read(src, start, length)
    h, w = frames.shape[1:3]
    if n < 0:   # -1: the perspective version
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                                "-r", "30000/1001", "-i", "-", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", out],
                               stdin=subprocess.PIPE)
        for f in steady_perspective(frames, zoom):
            enc.stdin.write(f.tobytes())
        enc.stdin.close()
        enc.wait()
        return
    raw = path_of(frames)
    fix = smooth(raw, n) - raw
    print(f"{len(frames)} frames; largest correction: {np.abs(fix[:, 0]).max():.1f} px across, "
          f"{np.abs(fix[:, 1]).max():.1f} px down, {np.degrees(np.abs(fix[:, 2]).max()):.2f} deg; zoom {zoom}")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                            "-r", "30000/1001", "-i", "-", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", out],
                           stdin=subprocess.PIPE)
    c = np.array([w / 2, h / 2])
    for f, (dx, dy, da, ds) in zip(frames, fix):
        s = np.exp(ds) * zoom
        # getRotationMatrix2D turns the other way from estimateAffinePartial2D's angle, hence the minus
        m = cv2.getRotationMatrix2D((float(c[0]), float(c[1])), float(-np.degrees(da)), float(s))
        m[:, 2] += (dx, dy)
        enc.stdin.write(cv2.warpAffine(f, m, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).tobytes())
    enc.stdin.close()
    enc.wait()


if __name__ == "__main__":
    main()
