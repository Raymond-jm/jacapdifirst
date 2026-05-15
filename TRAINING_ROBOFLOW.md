# Roboflow to YOLOv8 Training

이 문서는 Roboflow에서 라벨링한 데이터셋을 내려받아 YOLOv8로 학습하고, 이 ROS 2 자율주행 프로젝트의 `yolov8_node`에서 사용할 `best.pt`를 만드는 절차입니다.

## 1. Roboflow에서 Dataset Version 만들기

Roboflow 웹에서 다음 순서로 진행합니다.

```text
Project -> Versions -> Generate Version
```

학습 task는 라벨링 방식에 맞춥니다.

| 라벨링 방식 | 학습 task |
| --- | --- |
| 객체를 bounding box로 라벨링 | `detect` |
| 차선 모양을 polygon, mask로 라벨링 | `segment` |

이 프로젝트의 차선 처리 노드는 YOLO 결과에서 차선 edge/mask를 활용하는 구조라서, 차선 데이터는 가능하면 segmentation으로 라벨링하는 편이 좋습니다.

Roboflow API key는 저장소에 쓰지 말고 환경변수로만 넣습니다.

```bash
export ROBOFLOW_API_KEY="여기에_API_KEY"
```

workspace, project, version 값은 Roboflow URL에서 확인합니다.

```text
https://app.roboflow.com/<workspace>/<project>/<version>
```

예를 들어 URL이 `https://app.roboflow.com/my-team/self-driving-lane/3`이면:

```text
workspace = my-team
project   = self-driving-lane
version   = 3
```

## 2. 학습 환경 확인

이 레포는 ROS Humble과 맞는 Python 3.10 계열을 쓰는 것이 안전합니다.

```bash
python3.10 -c "from ultralytics import YOLO; print('ultralytics ok')"
python3.10 -c "from roboflow import Roboflow; print('roboflow ok')"
```

없으면 설치합니다.

```bash
python3.10 -m pip install ultralytics roboflow
```

GPU 확인:

```bash
python3.10 -c "import torch; print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
```

## 3. Roboflow에서 바로 내려받아 학습

현재 스크립트에는 이 Roboflow 프로젝트 정보가 기본값으로 들어 있습니다.

```text
workspace = 1-o2jrv
project   = autonomous-driving-zknji
version   = 1
```

먼저 API key를 환경변수로 넣습니다. API key는 코드 파일에 직접 쓰지 않습니다.

```bash
export ROBOFLOW_API_KEY="여기에_API_KEY"
```

bounding box detection 학습:

```bash
cd /home/raymond/ros2_ws

python3.10 scripts/train_yolov8.py \
  --task detect \
  --epochs 100 \
  --imgsz 640 \
  --batch 8
```

차선 segmentation 학습:

```bash
cd /home/raymond/ros2_ws

python3.10 scripts/train_yolov8.py \
  --task segment \
  --epochs 100 \
  --imgsz 640 \
  --batch 8
```

다운로드된 데이터셋은 기본적으로 `datasets/roboflow/` 아래에 저장됩니다.

Roboflow에서 새 dataset version을 만들면 `--version`만 바꿉니다.

```bash
python3.10 scripts/train_yolov8.py --task detect --version 2
```

GPU를 명시하고 싶으면 `--device 0`을 추가합니다. GPU 메모리가 부족하면 `--batch 4` 또는 `--batch 2`로 낮춥니다.

## 2026-05-13 현재 작업 기록

- 데이터셋 위치: `datasets/roboflow/`
- Roboflow 프로젝트: `1-o2jrv/autonomous-driving-zknji`, version `1`
- 클래스: `crosswalk`, `lane1`, `lane2`, `traffic_light`
- 라벨 파일 한 줄의 숫자 개수가 5개보다 많아서 polygon segmentation 데이터셋으로 확인했습니다.
- 따라서 학습 task는 `segment`를 사용합니다.
- 가장 가벼운 시작 모델은 `yolov8n-seg.pt`입니다.
- `yolov8n-seg.pt`는 최종 모델이 아니라 Ultralytics가 받는 사전학습 시작 모델입니다.
- 최종 ROS 노드에 넣을 모델은 학습 후 생성되는 `runs/segment_roboflow_v1/weights/best.pt`입니다.
- W&B는 학습 로그 클라우드 서비스라 필수는 아니며, 지금은 끄고 진행합니다.

현재 추천 실행 명령:

```bash
cd /home/raymond/ros2_ws

WANDB_DISABLED=true MPLCONFIGDIR=/tmp/matplotlib YOLO_CONFIG_DIR=/tmp/ultralytics \
python3.10 scripts/train_yolov8.py \
  --task segment \
  --epochs 300 \
  --patience 40 \
  --imgsz 640 \
  --batch 8 \
  --device 0
```

GPU 메모리가 부족하면 먼저 `--batch 4`, 그래도 부족하면 `--batch 2`로 낮춥니다.
`--epochs`는 최대 학습 횟수이고, `--patience`는 validation 성능이 개선되지 않을 때 몇 epoch를 더 기다릴지 정하는 early stopping 값입니다.

GPU 학습 전 확인:

```bash
nvidia-smi
python3.10 -c "import torch; print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
```

## 4. 결과 확인

학습이 끝나면 `runs/` 아래에 결과가 생깁니다.

```text
runs/detect_roboflow_v1/weights/best.pt
```

실제 경로는 학습 로그 마지막의 `Best weights:` 줄에 출력됩니다.

테스트 이미지에 예측해보기:

```bash
yolo segment predict \
  model=runs/train/weights/best.pt \
  source=datasets/autonomous_dataset/test/images
```

detection 학습이면 `segment` 대신 `detect`를 사용하고, 모델 경로는 실제 학습 결과 경로에 맞춥니다.

## 5. ROS 노드에 적용

`camera_perception_pkg/yolov8_node.py`의 기본 모델명은 `best.pt`입니다. 학습된 모델을 워크스페이스 루트에 복사하면 가장 단순합니다.

```bash
cp runs/detect_roboflow_v1/weights/best.pt /home/raymond/ros2_ws/best.pt
```

그 다음 ROS 실행 시 `yolov8_node`가 이 모델을 로드할 수 있습니다. 다른 경로를 쓰고 싶다면 노드 실행 때 `model` 파라미터로 경로를 넘기면 됩니다.

## 추천 설정

- 처음에는 `yolov8n`/`yolov8n-seg`로 빠르게 검증합니다.
- 성능이 부족하면 `yolov8s`/`yolov8s-seg`로 올립니다.
- Roboflow augmentation은 2-3배 정도부터 시작합니다.
- 차선/신호등 프로젝트에서는 과한 색상 변경, 상하 반전, 과한 회전은 피합니다.
