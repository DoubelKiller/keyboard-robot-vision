# Keyboard robot · From camera pixels to joint angles

[![Automated checks](https://github.com/DoubelKiller/keyboard-robot-vision/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/DoubelKiller/keyboard-robot-vision/actions/workflows/ci.yml) · [Engineering portfolio](https://github.com/DoubelKiller)

**Eduard Lych · DTU 34753 Robotics · Python · OpenCV · Tesseract · Inverse kinematics**

A four-joint arm had to type `hello world` with a stylus even when the keyboard moved between runs. I calibrated the wrist camera and wrote the Python code that converts key locations into joint angles. This repository lets you replay the planning step from two real photographs without connecting a camera or a robot.

[Run the demo](#run-the-demo) · [Camera projection](keyboard.py) · [Kinematics](kinematics.py) · [Tests](test_replay.py)

| [Before · original frame](examples/keyboard_before.png) | [After a 20 mm shift · original frame](examples/keyboard_after.png) |
| --- | --- |
| ![Camera view with 18 detected letters and inferred targets for L and space](examples/key-fit.jpg) | ![Twelve letters remain detectable. W, E, R and O are inferred at the top edge of the second frame.](examples/key-fit-shifted.jpg) |

**Where did the E key go?** Five of the eleven characters in `hello world` come from the top row. That row almost disappears in the second photo. The planner fits a single keyboard grid to the letters it can read and uses the grid to recover the missing targets.

Teal brackets mark the OCR detections. Amber marks show typing targets inferred from the grid, with arrows for keys on the upper edge. Click either column heading for the full, unmarked photograph.

## What moved

The ruler measurement was **20 mm**. Replaying the photos gave a displacement of **20.32 mm for H**, with shifts of **20.04–20.51 mm** across the eight distinct targets, including the space bar.

![Estimated key targets in the robot base frame. The highlighted H moves toward positive X.](examples/targets.svg)

*The plots use the same scale. The dashed circle marks the old H position. Each marker locates a target centre. Its size is illustrative.*

| Replay with Tesseract 5.5.0 | Before | After |
| --- | ---: | ---: |
| Letter centres retained in the fit | 18 | 12 |
| RMS distance from the fitted grid | 1.44 mm | 0.99 mm |
| Estimated H in robot base X, Y | 120.68, −34.85 mm | 140.99, −35.20 mm |
| Planned segments passing the geometry checks | 34 | 34 |

**How to interpret this.** The same photo pair helped determine row pitch. Repeating the measured shift checks that the pipeline still behaves as expected. Absolute stylus accuracy, typing time and success on unseen keyboard poses require separate physical trials. The RMS values describe the agreement of the detected letters with the fitted grid.

## Run the demo

Use Python 3.12 and Tesseract 5 with English language data. On Ubuntu, from the repository root, run

```sh
sudo apt-get install -y tesseract-ocr tesseract-ocr-eng python3-venv make
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make demo
make check
```

- `make demo` prints the before and after coordinates of all eight targets and their displacement.
- `python replay.py --image examples/keyboard_after.png` prints the four hover angles at each target for the second frame.
- `make plot` regenerates the [coordinate plot](examples/targets.svg). Small differences between Tesseract versions can change the set of accepted letters.
- `make overlay` rebuilds the two annotated views with [plot_detections.py](plot_detections.py), Inkscape and ImageMagick 7 (`magick`). The original 640 × 480 frames stay intact. The illustrations omit the bottom 90 pixels.

The replay reads local files. It contains no motor driver, serial connection or live camera capture.

## How a key becomes a pose

1. **Find a consistent set of letters.** [vision.py](vision.py) tries different orientations, reads bright glyphs and rejects detections that disagree with the staggered layout. It excludes I and L because they look alike. The grid still provides the target for L.
2. **Estimate keyboard position.** [keyboard.py](keyboard.py) maps pixel centres to the desk plane using the recorded camera pose. It rejects a fit with fewer than seven reliable letters or insufficient coverage across rows and columns. The final fit permits rotation and translation while keeping the measured key pitch fixed.
3. **Choose the joint angles.** [replay.py](replay.py) estimates key height from five measured surfaces. [kinematics.py](kinematics.py) solves for the four joint angles at hover and at the bottom of the planned press. For H in the second image the computed hover angles are approximately −14.02°, −54.05°, −77.10° and −48.85°.
4. **Check the route.** [geometry.py](geometry.py) samples the joint-space path to check the modelled tip, camera housing and links. Eleven characters require 33 approach, press and lift segments, followed by one return segment. The checks depend on the saved [calibration](setup.json), the keyboard height and the original 640 × 480 camera geometry.

## What the tests cover

[The test suite](test_replay.py) solves inverse kinematics for **36 synthetic points and two elbow configurations**. Forward kinematics must then recover all 72 target positions and tool orientations. It also checks unreachable inputs, invalid camera geometry, blank images, both recorded frames and the planned key poses. The photo test allows 1.5 mm around the measured translation for OCR variation. This is a software regression threshold.

**Four synthetic keyboard poses.** A separate test projects known letters at different translations and rotations from −9° to +11°. It omits the top row and supplies one false H detection. The metric fit must reject that detection and recover all eight targets. The test injects ideal pixel coordinates at the OCR boundary. Its numerical tolerance applies only to the geometry. Testing OCR on new poses still requires fresh camera frames.

## Source and scope

This is an offline extraction of [my handoff in the DTU group repository](https://github.com/terezeRafajova/34753-robotics-project-group3/commit/f9cf5630d39b56d07507b01045a1fe4bb4efb5c0). The photographs, calibration, vision, keyboard projection and kinematics are unchanged. The geometry checks and planner were separated from the hardware code. The comparison, tests, chart and annotated views were added for this portfolio. The [team project](https://github.com/terezeRafajova/34753-robotics-project-group3) documents the physical system.
