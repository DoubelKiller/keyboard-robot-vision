# Keyboard robot · From a wrist camera to four joint angles

[![Automated checks](https://github.com/DoubelKiller/keyboard-robot-vision/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/DoubelKiller/keyboard-robot-vision/actions/workflows/ci.yml) · [Run the demo](#run-the-demo) · [Tests](test_replay.py) · [Engineering portfolio](https://github.com/DoubelKiller)

How can a robot plan a key press when it can barely see the key? After a **20 mm** keyboard shift, the top row almost disappears from the wrist camera. The planner fits a grid to the visible letters to infer the missing targets. It recovers a **20.32 mm shift for H** and plans all 11 characters of `hello world` in each photo.

**My role.** I calibrated the wrist camera and wrote the Python code that converts detected key positions into joint angles for our four-joint arm. This offline replay uses two real photographs from our DTU 34753 group project. You can run it without a robot.

| [Original position](examples/keyboard_before.png) | [After the shift](examples/keyboard_after.png) |
| --- | --- |
| ![Detected letters and inferred targets for L and space](examples/key-fit.jpg) | ![The grid supplies W, E, R and O near the top edge](examples/key-fit-shifted.jpg) |

Teal brackets show letters read by OCR. Amber marks show inferred targets. The column headings open the full camera frames.

## Run the demo

Use Python 3.12, Make and Tesseract 5 with English language data. On Ubuntu 24.04, run these commands from the repository root. The [Python dependencies](requirements.txt) pin NumPy, OpenCV and pytesseract.

```sh
sudo apt-get update
sudo apt-get install -y python3-venv make tesseract-ocr tesseract-ocr-eng
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
tesseract --version
make demo
make check
```

`make demo` prints the coordinates and displacement of all eight distinct targets, including the space bar. To inspect the four hover angles for each target, run `python replay.py --image examples/keyboard_after.png`. On the reference run, H gives approximately −14.02°, −54.05°, −77.10° and −48.85°.

## What the two photographs show

| Reference replay with Tesseract 5.5.0 | Before | After |
| --- | ---: | ---: |
| Letters retained in the fit | 18 | 12 |
| RMS distance of retained letters from the fitted grid | 1.44 mm | 0.99 mm |
| Estimated H in robot base coordinates (X, Y) | (120.68, −34.85) mm | (140.99, −35.20) mm |
| Segments passing sampled geometry checks | 34 of 34 | 34 of 34 |

Across the eight targets, estimated shifts range from **20.04 to 20.51 mm**. The same photo pair helped set the row pitch, so this is a regression check. The RMS values measure how closely the letters fit the grid. Measuring absolute stylus error or typing success would require independent physical trials.

![Estimated targets in the robot base frame before and after the shift](examples/targets.svg)

## How the planner works

```mermaid
flowchart TD
    A["640 × 480 camera frame"] --> B["OpenCV and Tesseract"]
    B --> C["Fit the keyboard in base coordinates"]
    D["Camera calibration and key spacing"] --> C
    C --> E["Solve hover and press angles"]
    F["Five measured key heights"] --> E
    E --> G["Check joint limits and sampled clearances"]
```

1. [Vision](vision.py) tries several image orientations and filters OCR readings against the staggered letter rows. It excludes ambiguous letters such as I and L. The fitted grid still provides the target for L.
2. [Projection](keyboard.py) maps pixels to millimetres on the desk plane. It requires at least seven consistent letters spanning multiple rows and columns. The final fit keeps key spacing fixed and solves for rotation and translation.
3. [Planning](replay.py) interpolates key heights from [five measurements](setup.json). [Inverse kinematics](kinematics.py) gives joint angles for the hover and press poses. Each character uses a transfer, press and lift. Returning home brings the total to 34 segments.
4. [Geometry checks](geometry.py) sample joint motion at intervals of at most one degree and check the estimated tip, housing and link heights. The model assumes a fixed camera mount, keyboard height and desk. Clearance between samples and contact with real keys remain unverified.

## Test coverage and scope

[Six unit tests](test_replay.py) include 72 inverse-to-forward kinematic checks, four synthetic board poses with a false detection, rejected inputs and the two recorded frames. The synthetic cases supply pixel positions directly, so they isolate the geometry from OCR. The photo test allows ±1.5 mm around the 20 mm reference shift to accommodate OCR variation. Different Tesseract builds can retain different letters.

The replay uses local files only. It has no motor driver or live camera input. To rebuild the coordinate plot, run `make plot`. The optional `make overlay` also requires Inkscape and ImageMagick 7 (`magick`). Both commands overwrite generated illustrations in `examples/`.

## Provenance

[My handoff](https://github.com/terezeRafajova/34753-robotics-project-group3/commit/f9cf5630d39b56d07507b01045a1fe4bb4efb5c0) contains the original photographs, calibration, vision, projection and kinematics used here. The replay separates planning and clearance checks from the hardware code. The comparison, tests and figures were added for this portfolio. The [group repository](https://github.com/terezeRafajova/34753-robotics-project-group3) documents the physical system. The handoff describes a hardware typing trial as pending for that version.

[Ask a technical question in a public GitHub issue](https://github.com/DoubelKiller/DoubelKiller/issues/new)
