# Repository Summary

이 저장소는 ROS 2 기반 자율주행 모형차/실습 차량을 위한 워크스페이스입니다. 카메라와 라이다로 주변 정보를 인식하고, 차선/신호등/장애물 정보를 바탕으로 주행 명령을 만든 뒤, 아두이노로 시리얼 명령을 보내는 흐름으로 구성되어 있습니다.

## 최상위 구성

| 경로 | 내용 |
| --- | --- |
| `README.md` | 저장소 소개. "ROS 2 기반 자율주행 차량 설계 및 구현" 교재용 설치/실습 파일이라고 설명되어 있습니다. |
| `install.sh` | 기본 설치 스크립트. `python3-pip`, `ultralytics`, `opencv-python`, `pyserial`, `setuptools==58.2.0` 등을 설치합니다. |
| `src/` | ROS 2 패키지, 아두이노 제어 코드, 데이터 수집 코드가 들어 있습니다. |
| `LICENSE` | 저장소 라이선스 파일입니다. |

## ROS 2 패키지

### `interfaces_pkg`

커스텀 메시지 정의 패키지입니다. `ament_cmake` 기반이며 `rosidl_generate_interfaces`로 메시지를 생성합니다.

주요 메시지:

| 메시지 | 역할 |
| --- | --- |
| `Detection`, `DetectionArray` | YOLOv8 객체 인식 결과와 프레임별 감지 목록 |
| `BoundingBox2D`, `BoundingBox3D`, `Mask`, `KeyPoint2D/3D` | 객체 검출의 박스, 마스크, 키포인트 정보 |
| `LaneInfo`, `TargetPoint` | 차선 기울기와 목표 주행점 정보 |
| `PathPlanningResult` | 경로 계획 결과의 x/y 점 배열 |
| `MotionCommand` | 조향, 왼쪽 모터 속도, 오른쪽 모터 속도 명령 |

### `camera_perception_pkg`

카메라 기반 인식 패키지입니다. 이미지 입력, YOLOv8 추론, 차선 정보 추출, 신호등 색상 판단을 담당합니다.

실행 노드:

| 노드 | 기본 토픽 | 역할 |
| --- | --- | --- |
| `image_publisher_node` | publish: `image_raw` | 카메라, 이미지 폴더, 비디오 파일 중 하나를 입력으로 받아 ROS `Image`를 발행합니다. 기본 입력은 `video`이며 샘플 비디오 경로는 `Collected_Datasets/driving_simulation.mp4`입니다. |
| `yolov8_node` | subscribe: `image_raw`, publish: `detections` | Ultralytics YOLO 모델(`best.pt` 기본값)을 사용해 객체 검출 결과를 `DetectionArray`로 발행합니다. lifecycle node입니다. |
| `lane_info_extractor_node` | subscribe: `detections`, publish: `yolov8_lane_info`, `roi_image` | 검출 결과 중 차선 클래스를 이용해 bird-eye 변환, ROI 추출, 차선 중심 목표점 계산을 수행합니다. |
| `traffic_light_detector_node` | subscribe: `detections`, `image_raw`, publish: `yolov8_traffic_light_info` | 신호등 bbox 영역의 HSV 색상 비율로 `Red`, `Yellow`, `Green`, `Unknown`, `None` 등의 상태를 발행합니다. |

부가 자료:

| 경로 | 내용 |
| --- | --- |
| `camera_perception_pkg/lib/camera_perception_func_lib.py` | 차선/이미지 처리, bird-eye 변환, ROI, 신호등 색상 판단 함수 |
| `camera_perception_pkg/lib/Collected_Datasets/` | 샘플 이미지, 수집 이미지, 주행 시뮬레이션 비디오 |

### `lidar_perception_pkg`

라이다 센서 입력, 전처리, 장애물 감지를 담당합니다.

실행 노드:

| 노드 | 기본 토픽 | 역할 |
| --- | --- | --- |
| `lidar_publisher_node` | publish: `lidar_raw` | `/dev/ttyUSB0`의 RPLidar 데이터를 읽어 `sensor_msgs/LaserScan`으로 발행합니다. `base_link`에서 `laser_frame`으로 TF도 발행합니다. |
| `lidar_processor_node` | subscribe: `lidar_raw`, publish: `lidar_processed` | 라이다 스캔 데이터를 회전/반전하는 전처리 노드입니다. |
| `lidar_obstacle_detector_node` | subscribe: `lidar_processed`, publish: `lidar_obstacle_info` | 특정 각도/거리 범위 안의 장애물 여부를 `Bool`로 발행합니다. 기본 감지 범위는 0-30도, 0.5-2.0m입니다. |

부가 자료:

| 경로 | 내용 |
| --- | --- |
| `lidar_perception_pkg/lib/lidar_perception_func_lib.py` | RPLidar 통신, 스캔 변환, 장애물 감지 보조 함수 |

### `decision_making_pkg`

인식 결과를 바탕으로 경로와 주행 명령을 생성하는 패키지입니다.

실행 노드:

| 노드 | 기본 토픽 | 역할 |
| --- | --- | --- |
| `path_planner_node` | subscribe: `yolov8_lane_info`, publish: `path_planning_result` | 차선 중심 목표점과 차량 중심점 `(320, 179)`을 이용해 cubic spline 경로를 생성합니다. |
| `motion_planner_node` | subscribe: `detections`, `path_planning_result`, `yolov8_traffic_light_info`, `lidar_obstacle_info`; publish: `topic_control_signal` | 라이다 장애물 또는 빨간 신호등이면 정지하고, 그 외에는 경로 기울기를 기준으로 조향값을 정해 `MotionCommand`를 발행합니다. |

부가 자료:

| 경로 | 내용 |
| --- | --- |
| `decision_making_pkg/lib/decision_making_function_lib.py` | 경로점 기울기 계산 등 판단 보조 함수 |

### `serial_communication_pkg`

ROS 2 주행 명령을 아두이노 시리얼 프로토콜로 변환해 송신하는 패키지입니다.

실행 노드:

| 노드 | 기본 토픽/장치 | 역할 |
| --- | --- | --- |
| `serial_sender_node` | subscribe: `topic_control_signal`, serial: `/dev/ttyACM0` | `MotionCommand`를 `s{steering}l{left_speed}r{right_speed}\n` 형태로 변환해 아두이노에 전송합니다. |

### `debug_pkg`

시각화와 디버깅용 패키지입니다.

실행 노드:

| 노드 | 기본 토픽 | 역할 |
| --- | --- | --- |
| `path_visualizer_node` | subscribe: `roi_image`, `path_planning_result`; publish: `path_visualized_img` | ROI 이미지 위에 경로 계획 결과를 그려 발행합니다. |
| `yolov8_visualizer_node` | subscribe: `image_raw`, `detections`; publish: `yolov8_visualized_img`, `dgb_bb_markers`, `dgb_kp_markers` | YOLOv8 검출 결과를 이미지와 RViz marker 형태로 시각화합니다. lifecycle node입니다. |

## 아두이노/임베디드 제어 코드

`src/control/` 아래에 아두이노 스케치가 있습니다.

| 경로 | 내용 |
| --- | --- |
| `driving/driving.ino` | 시리얼 명령을 받아 조향 모터와 좌/우 구동 모터를 제어합니다. 명령 형식은 ROS 쪽과 같은 `s...l...r...` 형태입니다. |
| `motor_test/motor_test.ino` | 모터 테스트용 코드로 보입니다. |
| `ultrasonic/ultrasonic.ino` | 초음파 센서 테스트/실습용 코드로 보입니다. |
| `check_variable_resistor/check_variable_resistor.ino` | 조향 위치 피드백용 가변저항 확인 코드로 보입니다. |

## 데이터 수집 코드

| 경로 | 내용 |
| --- | --- |
| `src/data_collection/data_collection.py` | 카메라 영상과 수동 제어값을 함께 수집하는 스크립트입니다. 기본 카메라 번호는 `4`, 기본 시리얼 포트는 `/dev/ttyACM1`입니다. |
| `src/camera_perception_pkg/camera_perception_pkg/lib/Collected_Datasets/` | 수집된 이미지와 샘플 데이터가 저장되는 위치입니다. |

## 기본 데이터 흐름

```text
image_publisher_node
  -> image_raw
  -> yolov8_node
  -> detections
  -> lane_info_extractor_node
  -> yolov8_lane_info
  -> path_planner_node
  -> path_planning_result
  -> motion_planner_node
  -> topic_control_signal
  -> serial_sender_node
  -> Arduino
```

라이다와 신호등 정보는 `motion_planner_node`에서 추가로 사용됩니다.

```text
lidar_publisher_node
  -> lidar_raw
  -> lidar_processor_node
  -> lidar_processed
  -> lidar_obstacle_detector_node
  -> lidar_obstacle_info
  -> motion_planner_node
```

```text
yolov8_node + image_publisher_node
  -> traffic_light_detector_node
  -> yolov8_traffic_light_info
  -> motion_planner_node
```

## 실행 시 주의할 점

- `yolov8_node`의 기본 모델 파일은 `best.pt`입니다. 실행 위치 또는 설치 환경에서 이 파일이 접근 가능해야 합니다.
- 카메라 기본 입력은 비디오 파일입니다. 실제 카메라를 쓰려면 `image_publisher_node`의 `data_source`를 `camera`로 바꾸거나 파라미터로 넘겨야 합니다.
- 라이다 기본 포트는 `/dev/ttyUSB0`, 아두이노 기본 포트는 `/dev/ttyACM0`, 데이터 수집 기본 포트는 `/dev/ttyACM1`입니다.
- 일부 라이브러리는 `.pyc` 파일도 함께 들어 있습니다. 사람이 읽기 좋은 소스와 숨겨진/컴파일된 보조 코드가 섞여 있습니다.
- ROS 2 Python 패키지들은 기본 lint 테스트 파일을 포함하지만, 실제 기능 테스트는 많지 않아 보입니다.
