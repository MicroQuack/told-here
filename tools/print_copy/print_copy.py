#!/usr/bin/env python3
"""Conservative, local perspective copies of prints photographed on dark cloth."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import math
from pathlib import Path
import sys

import cv2
import numpy as np


class NotFound(ValueError):
    """The evidence is insufficient to make a copy."""


@dataclass
class Detection:
    corners: np.ndarray  # top left, top right, bottom right, bottom left
    straightened: float


def ordered(points: np.ndarray) -> np.ndarray:
    points = np.asarray(points, dtype=np.float32).reshape(4, 2)
    center = points.mean(axis=0)
    angles = np.arctan2(points[:, 1] - center[1], points[:, 0] - center[0])
    points = points[np.argsort(angles)]
    return np.roll(points, -int(np.argmin(points.sum(axis=1))), axis=0)


def plausible_quad(q: np.ndarray, shape: tuple[int, int]) -> bool:
    h, w = shape
    if not cv2.isContourConvex(q):
        return False
    area = cv2.contourArea(q)
    if not 0.08 * h * w <= area <= 0.94 * h * w:
        return False
    if (q.min(axis=0) < 4).any() or (q.max(axis=0) > [w - 5, h - 5]).any():
        return False  # all four edges must be inside the photograph
    edges = np.roll(q, -1, axis=0) - q
    lengths = np.linalg.norm(edges, axis=1)
    if lengths.min() < 80:
        return False
    if max(lengths[0], lengths[2]) / min(lengths[0], lengths[2]) > 1.35:
        return False
    if max(lengths[1], lengths[3]) / min(lengths[1], lengths[3]) > 1.35:
        return False
    if not 0.28 < lengths[0] / lengths[1] < 3.6:
        return False
    cosines = np.sum(edges * np.roll(edges, 1, axis=0), axis=1)
    cosines /= lengths * np.roll(lengths, 1)
    return bool(np.max(np.abs(cosines)) < 0.42)


def fit_edges(contour: np.ndarray, q: np.ndarray) -> np.ndarray:
    """Fit observed edge pixels; never invent a quad from a bounding box."""
    points = contour.reshape(-1, 2).astype(np.float32)
    lines = []
    tolerance = max(2.0, math.sqrt(cv2.contourArea(q)) * 0.003)
    for a, b in zip(q, np.roll(q, -1, axis=0)):
        vector = b - a
        length = np.linalg.norm(vector)
        delta = points - a
        along = delta @ vector / length**2
        distance = np.abs(delta[:, 0] * vector[1] - delta[:, 1] * vector[0]) / length
        edge_points = points[(along > 0.03) & (along < 0.97) & (distance < tolerance)]
        if len(edge_points) < length * 0.6:
            raise NotFound("one or more print edges are not straight and continuous")
        vx, vy, x, y = cv2.fitLine(edge_points, cv2.DIST_HUBER, 0, 0.01, 0.01).ravel()
        lines.append((np.array([x, y]), np.array([vx, vy])))
    corners = []
    for i in range(4):
        p, v = lines[i - 1]
        r, u = lines[i]
        t = np.linalg.solve(np.column_stack((v, -u)), r - p)[0]
        corners.append(p + t * v)
    return np.array(corners, dtype=np.float32)


def supported_edges(gray: np.ndarray, q: np.ndarray, background: float) -> bool:
    """Require a light-to-dark step along each actual edge, including its ends."""
    center = q.mean(axis=0)
    for a, b in zip(q, np.roll(q, -1, axis=0)):
        vector = b - a
        normal = np.array([-vector[1], vector[0]]) / np.linalg.norm(vector)
        if np.dot(center - a, normal) < 0:
            normal *= -1
        points = a + np.linspace(0.04, 0.96, 160)[:, None] * vector
        offset = max(3.0, np.linalg.norm(vector) * 0.004)
        inside = np.rint(points + normal * offset).astype(int)
        outside = np.rint(points - normal * offset).astype(int)
        h, w = gray.shape
        if (outside < 0).any() or (outside >= [w, h]).any():
            return False
        light = gray[inside[:, 1], inside[:, 0]].astype(float)
        dark = gray[outside[:, 1], outside[:, 0]].astype(float)
        supported = (light - dark >= 18) & (dark <= background + 28)
        if supported.mean() < 0.90:
            return False
    return True


def detect_print(image: np.ndarray) -> Detection:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    if min(h, w) < 120:
        raise NotFound("photo is too small to identify four reliable edges")
    rim = max(2, min(h, w) // 100)
    perimeter = np.concatenate((gray[:rim].ravel(), gray[-rim:].ravel(),
                                gray[:, :rim].ravel(), gray[:, -rim:].ravel()))
    background = float(np.percentile(perimeter, 95))
    if background > 100:
        raise NotFound("need visible dark cloth around all four sides of one print")

    candidates = []
    for level in (background + 14, background + 26, background + 42, background + 62):
        mask = cv2.threshold(gray, level, 255, cv2.THRESH_BINARY)[1]
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < 0.08 * h * w:
                continue
            poly = cv2.approxPolyDP(contour, 0.008 * cv2.arcLength(contour, True), True)
            if len(poly) != 4:
                continue
            q = ordered(poly)
            if not plausible_quad(q, gray.shape):
                continue
            if abs(area / cv2.contourArea(q) - 1) > 0.025:
                continue
            try:
                refined = fit_edges(contour, q)
            except (NotFound, np.linalg.LinAlgError):
                continue
            if plausible_quad(refined, gray.shape) and supported_edges(gray, refined, background):
                candidates.append((level, refined))

    if not candidates:
        raise NotFound("four clear print corners not found; retake with every edge visible")
    # A threshold-independent outline is stronger evidence than one plausible box.
    groups: list[list[tuple[float, np.ndarray]]] = []
    for candidate in candidates:
        for group in groups:
            tolerance = max(3.0, math.sqrt(cv2.contourArea(group[0][1])) * 0.006)
            if np.linalg.norm(candidate[1] - group[0][1], axis=1).max() <= tolerance:
                group.append(candidate)
                break
        else:
            groups.append([candidate])
    if len(groups) != 1:
        raise NotFound("multiple possible prints or conflicting outlines; photograph one print")
    group = groups[0]
    if len({item[0] for item in group}) < 3:
        raise NotFound("print outline is not stable enough to crop confidently")
    q = group[0][1]
    top, bottom = q[1] - q[0], q[2] - q[3]
    angle = math.degrees((math.atan2(top[1], top[0]) + math.atan2(bottom[1], bottom[0])) / 2)
    return Detection(q, -angle)


def flatten(image: np.ndarray, corners: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    sides = np.linalg.norm(np.roll(corners, -1, axis=0) - corners, axis=1)
    width = int(math.ceil(max(sides[0], sides[2]))) + 1
    height = int(math.ceil(max(sides[1], sides[3]))) + 1
    destination = np.float32([[0, 0], [width - 1, 0],
                              [width - 1, height - 1], [0, height - 1]])
    transform = cv2.getPerspectiveTransform(corners, destination)
    warped = cv2.warpPerspective(image, transform, (width, height), flags=cv2.INTER_LINEAR)
    # Discard the mixed cloth/paper boundary pixels created by capture and sampling.
    return warped[2:-2, 2:-2], transform


def trim_border(image: np.ndarray) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    """Trim only a continuous pale margin with four well-supported inner edges."""
    h, w = image.shape[:2]
    # Each view starts at an outer edge and proceeds inward; omit its corner regions.
    views = [image[:, w // 5:4 * w // 5], image[::-1, w // 5:4 * w // 5],
             image[h // 5:4 * h // 5].transpose(1, 0, 2),
             image[h // 5:4 * h // 5, ::-1].transpose(1, 0, 2)]
    colors = [np.median(v[:2].reshape(-1, 3), axis=0) for v in views]
    pale = [c.min() >= 175 and c.max() - c.min() <= 55 and
            np.percentile(np.abs(v[:2].astype(float) - c), 95) < 18
            for c, v in zip(colors, views)]
    if not any(pale):
        return image, (0, 0, w, h)
    if not all(pale) or np.max(np.ptp(colors, axis=0)) > 25:
        raise NotFound("white border is ambiguous; inspect check image or use --keep-border")

    widths = []
    for view, color in zip(views, colors):
        depth = max(8, int(view.shape[0] * 0.20))
        paper = np.max(np.abs(view[:depth].astype(float) - color), axis=2) <= 18
        # Locate the same margin/picture transition independently across seven lanes.
        boundaries = []
        for lane in np.array_split(paper, 7, axis=1):
            coverage = lane.mean(axis=1)
            hits = [i for i in range(2, len(coverage) - 3)
                    if np.all(coverage[i:i + 3] < 0.70) and np.mean(coverage[:i]) > 0.96]
            if not hits:
                raise NotFound("inner border edge is unclear; inspect check image or use --keep-border")
            boundaries.append(hits[0])
        if max(boundaries) - min(boundaries) > max(3, view.shape[0] * 0.004):
            raise NotFound("inner border is not straight enough to trim confidently; use --keep-border")
        # The first non-paper row can still mix white paper and picture pixels.
        widths.append(max(boundaries) + 1)
    top, bottom, left, right = widths
    box = (left, top, w - right, h - bottom)
    return image[top:h - bottom, left:w - right], box


def icc_segments(path: Path) -> bytes:
    """Retain JPEG ICC tags unchanged, so tagged phone colours retain their meaning."""
    data = path.read_bytes()
    if not data.startswith(b'\xff\xd8'):
        raise NotFound("input is not a JPEG; export the phone photo as JPEG first")
    chunks = []
    i = 2
    while i + 4 <= len(data) and data[i] == 0xFF:
        marker = data[i + 1]
        if marker in (0xDA, 0xD9):
            break
        size = int.from_bytes(data[i + 2:i + 4], 'big')
        if size < 2 or i + size + 2 > len(data):
            raise NotFound("damaged JPEG metadata")
        if marker == 0xE2 and data[i + 4:i + 16] == b'ICC_PROFILE\x00':
            chunks.append(data[i:i + size + 2])
        i += size + 2
    return b''.join(chunks)


def save_jpeg(path: Path, image: np.ndarray, profile: bytes = b'') -> None:
    params = [cv2.IMWRITE_JPEG_QUALITY, 95,
              cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]
    success, encoded = cv2.imencode('.jpg', image, params)
    if not success:
        raise OSError(f"could not encode {path.name}")
    data = encoded.tobytes()
    # Exclusive creation protects originals and earlier copies, including symlinks.
    with path.open('xb') as stream:
        stream.write(data[:2] + profile + data[2:])


def check_image(image: np.ndarray, detection: Detection | None,
                reason: str, inner: np.ndarray | None = None) -> np.ndarray:
    scale = min(1.0, 1200 / max(image.shape[:2]))
    small = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    if detection is not None:
        q = np.rint(detection.corners * scale).astype(int)
        color = (40, 220, 40) if reason == 'ok' else (0, 180, 255)
        cv2.polylines(small, [q], True, color, 2, cv2.LINE_AA)
        for n, point in enumerate(q, 1):
            cv2.circle(small, tuple(point), 5, color, -1)
            cv2.putText(small, str(n), tuple(point + [8, -8]),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2, cv2.LINE_AA)
    if inner is not None:
        cv2.polylines(small, [np.rint(inner * scale).astype(int)], True, (255, 220, 0), 2)
    # Put the diagnostic outside the photograph so it cannot hide a corner.
    small = cv2.copyMakeBorder(small, 42, 0, 0, 0, cv2.BORDER_CONSTANT, value=(24, 24, 24))
    text = 'OK: green = print; cyan = picture crop' if reason == 'ok' else 'NOT FOUND: ' + reason
    font_scale = min(0.55, (small.shape[1] - 12) / max(1, len(text) * 10))
    cv2.putText(small, text, (6, 27), cv2.FONT_HERSHEY_SIMPLEX,
                font_scale, (240, 240, 240), 1, cv2.LINE_AA)
    return small


def process(path: Path, out: Path, keep_border: bool) -> bool:
    detection = None
    image = None
    inner = None
    profile = b''
    reason = 'ok'
    result = None
    try:
        profile = icc_segments(path)
        # IMREAD_COLOR honours EXIF rotations and reflections; no reduced-size flag.
        image = cv2.imread(str(path), cv2.IMREAD_COLOR)
        if image is None:
            raise NotFound("cannot decode this JPEG")
        detection = detect_print(image)
        result, transform = flatten(image, detection.corners)
        if not keep_border:
            result, box = trim_border(result)
            left, top, right, bottom = box
            crop = np.float32([[[left + 2, top + 2], [right + 1, top + 2],
                                [right + 1, bottom + 1], [left + 2, bottom + 1]]])
            inner = cv2.perspectiveTransform(crop, np.linalg.inv(transform))[0]
    except (NotFound, OSError, cv2.error) as exc:
        reason = str(exc)
    if image is None:
        image = np.full((480, 720, 3), 40, dtype=np.uint8)
        reason = 'unreadable input: ' + reason
    check = check_image(image, detection, reason, inner)
    save_jpeg(out / f'{path.stem}-check.jpg', check)
    if reason != 'ok':
        print(f'{path.name}: not found | size n/a | straightened n/a | {reason}')
        return False
    save_jpeg(out / f'{path.stem}-copy.jpg', result, profile)
    h, w = result.shape[:2]
    print(f'{path.name}: ok | {w}x{h} | straightened {detection.straightened:+.2f} deg')
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', metavar='IN.jpg', type=Path, nargs='+')
    parser.add_argument('--out', type=Path, required=True, help='directory for copies and check images')
    parser.add_argument('--keep-border', action='store_true', help="keep the print's paper border")
    args = parser.parse_args(argv)
    destinations = [args.out / f'{p.stem}-{kind}.jpg' for p in args.inputs for kind in ('copy', 'check')]
    normalized = [str(p.resolve()).casefold() for p in destinations]
    sources = {str(p.resolve()).casefold() for p in args.inputs}
    if len(set(normalized)) != len(normalized) or sources.intersection(normalized):
        parser.error('output names collide with each other or an input; use separate output directories')
    if any(p.exists() or p.is_symlink() for p in destinations):
        parser.error('an output already exists; choose a new --out directory (nothing overwritten)')
    try:
        args.out.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        parser.error(str(exc))
    success = True
    for path in args.inputs:
        try:
            success = process(path, args.out, args.keep_border) and success
        except (OSError, cv2.error) as exc:
            print(f'{path.name}: not found | size n/a | straightened n/a | output error: {exc}')
            success = False
    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
