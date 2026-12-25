"""Numerical, rejection and photo regression tests. No hardware needed."""
from itertools import product
import unittest
from unittest.mock import patch

import numpy as np

from geometry import check_angles
from keyboard import locate
from kinematics import fk, ik
from replay import FRAMES, KEYS, displacement, read_setup, replay
from vision import layout_units


class KinematicsTests(unittest.TestCase):
    def test_round_trip_36_positions_both_elbows(self):
        points = product((110, 125, 140, 155), (0, 20, 40), (-50, -35, -20), ("up", "down"))
        for x, y, z, branch in points:
            with self.subTest(target=(x, y, z), elbow=branch):
                q = ik(x, y, z, w=-1, elbow=branch)
                tip, _ = fk(q)
                np.testing.assert_allclose(tip[:3, 3], (x, y, z), atol=1e-9, rtol=0)
                self.assertAlmostEqual(tip[2, 0], -1, places=10)

    def test_reject_invalid_geometry(self):
        with self.assertRaisesRegex(ValueError, "out of reach"):
            ik(460, 0, 0, w=-1)
        with self.assertRaisesRegex(ValueError, "w must"):
            ik(150, 0, -20, w=1.1)
        with self.assertRaisesRegex(ValueError, "workspace"):
            check_angles([0, 0, -141, 0])


class ReplayTests(unittest.TestCase):
    def test_reject_bad_calibration_inputs(self):
        setup = read_setup()
        with self.assertRaisesRegex(ValueError, "resolution"):
            locate(np.zeros((240, 320, 3), dtype=np.uint8), setup["home"], setup)
        with self.assertRaisesRegex(ValueError, "outside"):
            locate(np.zeros((480, 640, 3), dtype=np.uint8), [0] * 4, setup)

    def test_fit_translated_and_rotated_boards_with_false_detection(self):
        # Project known desktop points through the calibrated camera. Only
        # the OCR stage is stubbed, so the real robust metric fit runs below.
        setup = read_setup()
        home = setup["home"]
        camera = fk(home)[1]
        projection = np.array(setup["views"][0]["projection"]) @ np.linalg.inv(camera)[:3]
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        for x, y, yaw in [(112, -37, -9), (123, -25, 0), (132, -28, 11), (117, -26, 6)]:
            with self.subTest(h_position=(x, y), yaw_deg=yaw):
                angle = np.deg2rad(yaw)
                right = np.array([np.sin(angle), -np.cos(angle)]) * setup["column_pitch"]
                down = np.array([-np.cos(angle), -np.sin(angle)]) * setup["row_pitch"]
                expected, detections = {}, {}
                for key, (u, v) in layout_units().items():
                    point = np.array([x, y]) + (u - 5.26) * right + (v - 1) * down
                    expected[key] = point
                    p = projection @ [*point, setup["surface_z"], 1]
                    col, row = p[:2] / p[2]
                    # Omit the entire top row and all typing targets except D.
                    if key in "SDFGJKXCVBNM" and 16 < col < 624 and 16 < row < 464:
                        detections[key] = np.array([col, row])
                detections["H"] = detections["G"] + [0, 24]  # spurious OCR result
                with patch("keyboard.recognize_keys", return_value=detections):
                    fitted, count, residual = locate(frame, home, setup)
                self.assertEqual(count, len(detections) - 1)
                self.assertLess(residual, 1e-8)
                for key in KEYS:
                    np.testing.assert_allclose(fitted[key], expected[key], rtol=0, atol=1e-8)

    def test_blank_photo_is_rejected(self):
        setup = read_setup()
        with self.assertRaisesRegex(RuntimeError, "too few letters"):
            locate(np.zeros((480, 640, 3), dtype=np.uint8), setup["home"], setup)

    def test_measured_translation_and_full_path(self):
        a, b = [replay(path) for path in FRAMES]
        for plan in (a, b):
            self.assertGreaterEqual(plan.inliers, 7)
            self.assertLess(plan.rms_mm, 2.5)
            self.assertEqual(len(plan.targets), 8)
            self.assertEqual(set(plan.poses), set(KEYS))
            for key, (hover, bottom) in plan.poses.items():
                with self.subTest(key=key):
                    for q in (hover, bottom):
                        tip, _ = fk(q)
                        np.testing.assert_allclose(tip[:2, 3], plan.targets[key], atol=1e-8, rtol=0)
                    self.assertGreater(fk(hover)[0][2, 3], fk(bottom)[0][2, 3])
        # Tesseract builds may recognise different subsets of the same letters.
        for key, distance in displacement(a, b).items():
            with self.subTest(key=key):
                self.assertAlmostEqual(distance, 20.0, delta=1.5)
                self.assertGreater(b.targets[key][0] - a.targets[key][0], 18.0)
                self.assertLess(abs(b.targets[key][1] - a.targets[key][1]), 2.0)


if __name__ == "__main__":
    unittest.main()
