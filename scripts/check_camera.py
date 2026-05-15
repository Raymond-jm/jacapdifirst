#!/usr/bin/env python3
"""Check whether a camera device can open and return frames.

Usage:
    python3 scripts/check_camera.py
    python3 scripts/check_camera.py --camera 2 --save /tmp/camera2.jpg
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check an OpenCV camera device.")
    parser.add_argument("--camera", type=int, default=0, help="Camera index, e.g. 0 for /dev/video0.")
    parser.add_argument("--width", type=int, default=None, help="Optional capture width.")
    parser.add_argument("--height", type=int, default=None, help="Optional capture height.")
    parser.add_argument("--save", type=Path, default=None, help="Optional path to save one captured frame.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # OpenCV camera index maps to Linux video devices such as /dev/video0.
    cap = cv2.VideoCapture(args.camera)
    if args.width is not None:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    if args.height is not None:
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)

    print(f"camera index: {args.camera}")
    print(f"opened: {cap.isOpened()}")

    if not cap.isOpened():
        raise SystemExit("카메라를 열지 못했습니다. --camera 번호를 바꿔보세요.")

    ok, frame = cap.read()
    cap.release()

    print(f"frame read: {ok}")
    if not ok or frame is None:
        raise SystemExit("카메라는 열렸지만 프레임을 읽지 못했습니다.")

    height, width = frame.shape[:2]
    print(f"frame shape: {width}x{height}")

    if args.save is not None:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(args.save), frame)
        print(f"saved frame: {args.save}")


if __name__ == "__main__":
    main()
