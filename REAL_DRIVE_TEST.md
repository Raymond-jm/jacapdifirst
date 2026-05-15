# Real Drive YOLO Test

이 문서는 실제 카메라 입력으로 학습된 YOLOv8 segmentation 모델을 ROS 2에서 바로 확인하는 절차입니다.

## 현재 모델

현재 실제 주행 테스트 후보 모델:

```text
/home/raymond/ros2_ws/best.pt
```

원본 학습 결과:

```text
runs/segment_roboflow_epoch_300_earlystopping_40/weights/best.pt
```

이 모델은 `yolov8n-seg.pt`를 시작점으로 Roboflow `autonomous-driving-zknji` 차선 segmentation 데이터셋에 맞게 fine-tuning한 custom model입니다.

## 터미널 준비

새 터미널에서:

```bash
cd /home/raymond/ros2_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
```

launch 파일을 새로 추가한 뒤 처음 한 번은 빌드합니다.

```bash
colcon build --packages-select camera_perception_pkg debug_pkg
source install/setup.bash
```

`~/.ros/log` 권한 문제로 launch가 실패하면 같은 터미널에서 로그 경로를 임시로 바꿉니다.

```bash
export ROS_LOG_DIR=/tmp/ros2_ws_logs
```

GPU가 보이는지 확인:

```bash
nvidia-smi
python3.10 -c "import torch; print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
```

카메라 확인:

```bash
v4l2-ctl --list-devices
```

OpenCV로 실제 프레임이 읽히는지 확인:

```bash
python3 scripts/check_camera.py --camera 0 --save /tmp/camera0.jpg
```

현재 확인된 노트북 카메라:

```text
/dev/video0
```

## 한 번에 실행

GPU로 실제 카메라 YOLO segmentation 테스트:

```bash
ros2 launch camera_perception_pkg real_drive_yolo_test.launch.py \
  model:=/home/raymond/ros2_ws/best.pt \
  device:=cuda:0 \
  cam_num:=0 \
  threshold:=0.5
```

GPU가 안 잡히면 CPU로 실행:

```bash
ros2 launch camera_perception_pkg real_drive_yolo_test.launch.py \
  model:=/home/raymond/ros2_ws/best.pt \
  device:=cpu \
  cam_num:=0 \
  threshold:=0.5
```

카메라 원본 창도 같이 보고 싶으면:

```bash
ros2 launch camera_perception_pkg real_drive_yolo_test.launch.py show_camera:=true
```

## 시각화 확인

다른 터미널에서:

```bash
source /opt/ros/humble/setup.bash
source /home/raymond/ros2_ws/install/setup.bash
rqt_image_view
```

`rqt_image_view`에서 아래 토픽을 선택합니다.

```text
/yolov8_visualized_img
```

토픽이 나오는지 터미널로 확인:

```bash
ros2 topic list
ros2 topic hz /image_raw
ros2 topic hz /detections
ros2 topic hz /yolov8_visualized_img
```

## 주행 전 체크

- `nvidia-smi`가 터미널에서 정상 출력되는지 확인합니다.
- `best.pt` 경로가 `/home/raymond/ros2_ws/best.pt`인지 확인합니다.
- 카메라가 `/dev/video0`가 아니면 `cam_num` 값을 바꿉니다.
- mask가 너무 많이 잡히면 `threshold:=0.6`처럼 올립니다.
- 차선을 놓치면 `threshold:=0.3`처럼 낮춰서 확인합니다.

## 이번 수정 기록

- `src/camera_perception_pkg/launch/real_drive_yolo_test.launch.py` 추가
- `src/camera_perception_pkg/setup.py`에 launch 파일 설치 설정 추가
- `runs/segment_roboflow_epoch_300_earlystopping_40/weights/best.pt`를 `/home/raymond/ros2_ws/best.pt`로 복사
- `scripts/check_camera.py` 추가: OpenCV로 카메라 open/read 여부와 프레임 크기 확인
