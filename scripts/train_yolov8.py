#!/usr/bin/env python3
"""Download the Roboflow dataset and train a YOLOv8 model.

API key는 .env 또는 환경변수에서 읽습니다. .env는 .gitignore에 들어있어서
GitHub에 올라가지 않습니다.

    python3.10 scripts/train_yolov8.py
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path


# Roboflow가 준 코드에 있던 프로젝트 정보입니다.
# 다른 version을 만들면 DEFAULT_VERSION만 바꾸거나 실행할 때 --version을 넘기면 됩니다.
DEFAULT_WORKSPACE = "1-o2jrv"
DEFAULT_PROJECT = "autonomous-driving-zknji"
DEFAULT_VERSION = 1

# Roboflow YOLOv8 export는 data.yaml, train/valid/test 폴더를 내려받습니다.
ROBOFLOW_FORMAT = "yolov8"
DATASET_DIR = Path("datasets/roboflow")
ENV_FILE = Path(".env")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train YOLOv8 from Roboflow data.")

    parser.add_argument(
        "--task",
        choices=("detect", "segment"),
        default="segment",
        help="detect는 bounding box, segment는 polygon/mask 라벨 학습입니다.",
    )
    parser.add_argument("--version", type=int, default=DEFAULT_VERSION)
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument(
        "--patience",
        type=int,
        default=100,
        help="validation 성능이 이 epoch 수만큼 개선되지 않으면 early stopping합니다.",
    )
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument(
        "--device",
        default=None,
        help="GPU면 0, CPU면 cpu. 비워두면 Ultralytics가 자동 선택합니다.",
    )
    return parser.parse_args()


def load_env_file() -> None:
    """.env 파일이 있으면 KEY=VALUE 형식의 값을 환경변수에 넣습니다."""
    if not ENV_FILE.exists():
        return

    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def get_api_key() -> str:
    """Roboflow API key를 .env 또는 환경변수에서 읽습니다."""
    load_env_file()
    api_key = os.environ.get("ROBOFLOW_API_KEY")
    if not api_key:
        raise SystemExit(
            "ROBOFLOW_API_KEY가 없습니다. .env 파일을 만들고 아래처럼 적어주세요:\n"
            '  ROBOFLOW_API_KEY="your_api_key"'
        )
    return api_key


def download_dataset(version_number: int) -> Path:
    """Roboflow에서 YOLOv8 형식 데이터셋을 내려받고 data.yaml 경로를 반환합니다."""
    try:
        from roboflow import Roboflow
    except ImportError as exc:
        raise SystemExit(
            "roboflow 패키지가 없습니다. 설치하세요:\n"
            "  python3.10 -m pip install roboflow"
        ) from exc

    download_dir = DATASET_DIR.resolve()
    download_dir.mkdir(parents=True, exist_ok=True)

    print("Roboflow 데이터셋 다운로드 중...")
    print(f"workspace: {DEFAULT_WORKSPACE}")
    print(f"project: {DEFAULT_PROJECT}")
    print(f"version: {version_number}")
    print(f"format: {ROBOFLOW_FORMAT}")

    rf = Roboflow(api_key=get_api_key())
    project = rf.workspace(DEFAULT_WORKSPACE).project(DEFAULT_PROJECT)
    version = project.version(version_number)

    # Roboflow SDK 버전에 따라 overwrite 인자를 지원하지 않을 수 있어서 둘 다 대응합니다.
    try:
        dataset = version.download(ROBOFLOW_FORMAT, location=str(download_dir), overwrite=True)
    except TypeError:
        dataset = version.download(ROBOFLOW_FORMAT, location=str(download_dir))

    data_yaml = Path(dataset.location).resolve() / "data.yaml"
    if not data_yaml.exists():
        raise FileNotFoundError(f"data.yaml을 찾지 못했습니다: {data_yaml}")

    return data_yaml


def base_model_for(task: str) -> str:
    """학습 task에 맞는 가장 작은 YOLOv8 기본 모델을 고릅니다."""
    if task == "segment":
        return "yolov8n-seg.pt"
    return "yolov8n.pt"


def train_yolo(args: argparse.Namespace, data_yaml: Path) -> Path:
    """Ultralytics YOLOv8 학습을 실행하고 best.pt 경로를 반환합니다."""
    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise SystemExit(
            "ultralytics 패키지가 없습니다. 설치하세요:\n"
            "  python3.10 -m pip install ultralytics"
        ) from exc

    model_name = base_model_for(args.task)
    train_options = {
        "data": str(data_yaml),
        "epochs": args.epochs,
        "patience": args.patience,
        "imgsz": args.imgsz,
        "batch": args.batch,
        "project": "runs",
        "name": f"{args.task}_roboflow_v{args.version}",
    }
    if args.device is not None:
        train_options["device"] = args.device

    print("\nYOLOv8 학습 시작")
    print(f"task: {args.task}")
    print(f"model: {model_name}")
    print(f"data: {data_yaml}")

    model = YOLO(model_name)
    results = model.train(**train_options)

    return Path(results.save_dir) / "weights" / "best.pt"


def main() -> None:
    args = parse_args()
    data_yaml = download_dataset(args.version)
    best_weights = train_yolo(args, data_yaml)

    print("\n학습 완료")
    print(f"best.pt: {best_weights}")
    print("ROS 노드에서 바로 쓰려면 워크스페이스 루트로 복사하세요:")
    print(f"  cp {best_weights} {Path.cwd() / 'best.pt'}")


if __name__ == "__main__":
    main()
