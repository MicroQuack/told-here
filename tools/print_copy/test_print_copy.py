#!/usr/bin/env python3
"""Synthetic end-to-end checks; retained examples are under test-output/."""

from pathlib import Path
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

import cv2
import numpy as np

import print_copy as pc


ROOT = Path(__file__).resolve().parent


def synthetic(border=False, scale=1):
    width, height = 900 * scale, 600 * scale
    print_image = np.full((height, width, 3), 164, np.uint8)
    for x in (150, 300, 450, 600, 750):
        cv2.line(print_image, (x * scale, 70 * scale), (x * scale, 530 * scale), (65,) * 3, 3 * scale)
    for y in (100, 200, 300, 400, 500):
        cv2.line(print_image, (70 * scale, y * scale), (830 * scale, y * scale), (65,) * 3, 3 * scale)
    # Colour swatches, dust and a glare spot must survive without enhancement.
    cv2.rectangle(print_image, (80 * scale, 20 * scale), (130 * scale, 50 * scale), (50, 90, 140), -1)
    cv2.circle(print_image, (550 * scale, 250 * scale), 12 * scale, (250,) * 3, -1)
    cv2.circle(print_image, (350 * scale, 250 * scale), 2 * scale, (15,) * 3, -1)
    if border:
        b = 28 * scale
        print_image[:b] = print_image[-b:] = (236, 240, 242)
        print_image[:, :b] = print_image[:, -b:] = (236, 240, 242)
    # Independent known fixture: mildly trapezoidal, then clockwise rotation by 7 degrees.
    quad = np.float32([[-449.5, -299.5], [449.5, -299.5],
                       [437.5, 299.5], [-441.5, 299.5]])
    angle = math.radians(7)
    rotation = np.array([[math.cos(angle), -math.sin(angle)],
                         [math.sin(angle), math.cos(angle)]])
    quad = ((quad @ rotation.T + [650, 500]) * scale).astype(np.float32)
    source = np.float32([[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]])
    photo = cv2.warpPerspective(print_image, cv2.getPerspectiveTransform(source, quad),
                                (1300 * scale, 1000 * scale), borderValue=(9, 9, 9))
    return photo, quad


def exif_orientation(orientation):
    tiff = b'II' + struct.pack('<HIH', 42, 8, 1)
    tiff += struct.pack('<HHI', 0x0112, 3, 1) + struct.pack('<H', orientation) + b'\x00\x00'
    tiff += struct.pack('<I', 0)
    payload = b'Exif\x00\x00' + tiff
    return b'\xff\xe1' + struct.pack('>H', len(payload) + 2) + payload


class PrintCopyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='.test-', dir=ROOT)
        cls.work = Path(cls.temp.name)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def folder(self):
        p = self.work / self._testMethodName
        p.mkdir()
        return p

    def run_cli(self, source, out, *extra, expected=0):
        command = [sys.executable, str(ROOT / 'print_copy.py'), str(source), '--out', str(out), *extra]
        result = subprocess.run(command, text=True, capture_output=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def test_synthetic_size_and_straightness(self):
        folder = self.folder()
        photo, corners = synthetic()
        source = folder / 'synthetic.jpg'
        pc.save_jpeg(source, photo)
        output = self.run_cli(source, folder / 'copies')
        copy_path = folder / 'copies/synthetic-copy.jpg'
        copy = cv2.imread(str(copy_path))
        h, w = copy.shape[:2]
        self.assertLess(abs(w / 900 - 1), 0.02)
        self.assertLess(abs(h / 600 - 1), 0.02)
        self.assertIn('straightened -7.', output)
        found = pc.detect_print(cv2.imread(str(source)))
        self.assertLess(np.linalg.norm(found.corners - corners, axis=1).max(), 2)
        gray = cv2.cvtColor(copy, cv2.COLOR_BGR2GRAY)
        perimeter = np.concatenate((gray[:2].ravel(), gray[-2:].ravel(),
                                    gray[:, :2].ravel(), gray[:, -2:].ravel()))
        self.assertGreater(perimeter.min(), 130, 'dark cloth survived at an edge')
        # Measure the printed grid, not just the rectangular output canvas.
        edges = cv2.Canny(gray, 30, 100)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 3600, 90, minLineLength=250, maxLineGap=12)
        self.assertIsNotNone(lines)
        errors = []
        for x1, y1, x2, y2 in lines.reshape(-1, 4):
            angle = math.degrees(math.atan2(y2 - y1, x2 - x1))
            errors.append(abs((angle + 45) % 90 - 45))
        self.assertGreaterEqual(len(errors), 10)
        self.assertLess(max(errors), 0.25, errors)
        # Archive fidelity: original flat grey, colour swatch and small marks survive.
        self.assertLess(abs(float(np.median(copy)) - 164), 2)
        self.assertGreater(gray[220:280, 520:580].max(), 240)
        self.assertLess(gray[220:280, 320:380].min(), 35)
        self.assertLess(np.max(np.abs(np.median(copy[30:40, 90:120], axis=(0, 1)) - [50, 90, 140])), 4)
        check = cv2.imread(str(folder / 'copies/synthetic-check.jpg'))
        self.assertLessEqual(check.shape[1], 1200)
        self.assertTrue(np.any((check[:, :, 1] > 190) & (check[:, :, 2] < 80)))
        # Keep only the named, generated demo assets. Originals are never test inputs.
        demo = ROOT / 'test-output'
        demo.mkdir(exist_ok=True)
        for src in (source, copy_path, folder / 'copies/synthetic-check.jpg'):
            shutil.copyfile(src, demo / src.name)
        print(f'\n{output.strip()}\nMeasured grid error: {max(errors):.3f} deg; expected 900x600 (within 2%).')

    def test_keep_and_remove_border(self):
        folder = self.folder()
        source = folder / 'border.jpg'
        pc.save_jpeg(source, synthetic(border=True)[0])
        self.run_cli(source, folder / 'keep', '--keep-border')
        self.run_cli(source, folder / 'trim')
        kept = cv2.imread(str(folder / 'keep/border-copy.jpg'))
        trimmed = cv2.imread(str(folder / 'trim/border-copy.jpg'))
        self.assertGreater(kept[0].min(), 220)
        h, w = trimmed.shape[:2]
        self.assertLess(abs(w / 844 - 1), 0.02)
        self.assertLess(abs(h / 544 - 1), 0.02)
        rim = np.concatenate((trimmed[0], trimmed[-1], trimmed[:, 0], trimmed[:, -1]))
        self.assertLess(np.percentile(rim, 95), 190, 'white paper margin survived')

    def test_refuse_blank_irregular_partial_and_multiple(self):
        folder = self.folder()
        fixtures = {'blank': np.full((1000, 1300, 3), 9, np.uint8)}
        ellipse = fixtures['blank'].copy()
        cv2.ellipse(ellipse, (650, 500), (400, 250), 7, 0, 360, (190,) * 3, -1)
        fixtures['ellipse'] = ellipse
        partial = fixtures['blank'].copy()
        cv2.rectangle(partial, (0, 100), (800, 800), (190,) * 3, -1)
        fixtures['partial'] = partial
        multiple = fixtures['blank'].copy()
        cv2.rectangle(multiple, (80, 180), (570, 780), (190,) * 3, -1)
        cv2.rectangle(multiple, (710, 180), (1200, 780), (190,) * 3, -1)
        fixtures['multiple'] = multiple
        for name, photo in fixtures.items():
            with self.subTest(name=name):
                source = folder / f'{name}.jpg'
                pc.save_jpeg(source, photo)
                out = folder / name
                message = self.run_cli(source, out, expected=1)
                self.assertIn('not found | size n/a | straightened n/a', message)
                self.assertEqual([p.name for p in out.iterdir()], [f'{name}-check.jpg'])

    def test_ambiguous_inner_border_does_not_guess(self):
        image = np.full((600, 900, 3), 240, np.uint8)
        cv2.ellipse(image, (450, 300), (350, 200), 0, 0, 360, (100,) * 3, -1)
        with self.assertRaises(pc.NotFound):
            pc.trim_border(image)

    def test_full_resolution(self):
        photo, _ = synthetic(scale=3)
        found = pc.detect_print(photo)
        result, _ = pc.flatten(photo, found.corners)
        h, w = result.shape[:2]
        self.assertLess(abs(w / 2700 - 1), 0.02)
        self.assertLess(abs(h / 1800 - 1), 0.02)

    def test_exif_all_eight_orientations(self):
        folder = self.folder()
        photo = synthetic()[0]
        base = folder / 'base.jpg'
        pc.save_jpeg(base, photo)
        decoded = cv2.imread(str(base))
        transforms = {
            1: lambda a: a, 2: lambda a: cv2.flip(a, 1),
            3: lambda a: cv2.rotate(a, cv2.ROTATE_180), 4: lambda a: cv2.flip(a, 0),
            5: lambda a: cv2.transpose(a),
            6: lambda a: cv2.rotate(a, cv2.ROTATE_90_CLOCKWISE),
            7: lambda a: cv2.flip(cv2.transpose(a), -1),
            8: lambda a: cv2.rotate(a, cv2.ROTATE_90_COUNTERCLOCKWISE),
        }
        data = base.read_bytes()
        for number, transform in transforms.items():
            tagged = folder / f'exif-{number}.jpg'
            tagged.write_bytes(data[:2] + exif_orientation(number) + data[2:])
            actual = cv2.imread(str(tagged), cv2.IMREAD_COLOR)
            np.testing.assert_array_equal(actual, transform(decoded))
        self.run_cli(folder / 'exif-6.jpg', folder / 'portrait')
        result = cv2.imread(str(folder / 'portrait/exif-6-copy.jpg'))
        self.assertGreater(result.shape[0], result.shape[1])

    def test_icc_metadata_is_retained(self):
        folder = self.folder()
        source = folder / 'tagged.jpg'
        pc.save_jpeg(source, synthetic()[0])
        # Opaque marker verifies byte-for-byte transport (no colour engine is invoked).
        payload = b'ICC_PROFILE\x00\x01\x01test-profile-transport'
        segment = b'\xff\xe2' + struct.pack('>H', len(payload) + 2) + payload
        data = source.read_bytes()
        source.write_bytes(data[:2] + segment + data[2:])
        self.run_cli(source, folder / 'out')
        self.assertEqual(pc.icc_segments(folder / 'out/tagged-copy.jpg'), segment)

    def test_no_overwrite_and_no_input_collision(self):
        folder = self.folder()
        source = folder / 'original.jpg'
        pc.save_jpeg(source, synthetic()[0])
        before = source.read_bytes()
        self.run_cli(source, folder / 'out')
        copy = folder / 'out/original-copy.jpg'
        saved = copy.read_bytes()
        self.run_cli(source, folder / 'out', expected=2)
        self.assertEqual(saved, copy.read_bytes())
        self.assertEqual(before, source.read_bytes())
        collision = folder / 'original-copy.jpg'
        pc.save_jpeg(collision, synthetic()[0])
        result = subprocess.run([sys.executable, str(ROOT / 'print_copy.py'), str(source),
                                 str(collision), '--out', str(folder)], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(before, source.read_bytes())

    def test_batch_continues_after_unreadable_input(self):
        folder = self.folder()
        good = folder / 'good.jpg'
        bad = folder / 'bad.jpg'
        pc.save_jpeg(good, synthetic()[0])
        bad.write_text('not a JPEG')
        result = subprocess.run([sys.executable, str(ROOT / 'print_copy.py'), str(bad), str(good),
                                 '--out', str(folder / 'out')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(len(result.stdout.splitlines()), 2)
        self.assertTrue((folder / 'out/good-copy.jpg').exists())
        self.assertTrue((folder / 'out/bad-check.jpg').exists())
        self.assertFalse((folder / 'out/bad-copy.jpg').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
