from __future__ import annotations

import subprocess
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import yaml
from ultralytics import YOLO

try:
    import tflite_runtime.interpreter as tflite
except ImportError:  # fallback for environments without tflite_runtime
    import tensorflow.lite as tflite


def load_config(config_path: str = "config/config.yaml") -> dict[str, Any]:
    with Path(config_path).open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def open_camera(max_index: int = 3, backend: str = "dshow"):
    backend_code = cv2.CAP_DSHOW if backend.lower() == "dshow" else cv2.CAP_V4L2
    cap = None
    for i in range(max_index):
        cap = cv2.VideoCapture(i, backend_code)
        if cap.isOpened():
            return cap, i
    return None, -1


def preprocess_classifier_image(image: np.ndarray) -> np.ndarray:
    img = cv2.resize(image, (64, 64))
    img = img.astype("float32") / 255.0
    img = np.expand_dims(img, axis=0)
    return img


def load_classifier(model_path: str):
    interpreter = tflite.Interpreter(model_path=model_path)
    interpreter.allocate_tensors()
    return interpreter, interpreter.get_input_details(), interpreter.get_output_details()


def predict_ripe_unripe(
    frame: np.ndarray,
    interpreter,
    input_details,
    output_details,
    threshold: float = 0.5,
) -> tuple[str, float]:
    img = preprocess_classifier_image(frame)
    interpreter.set_tensor(input_details[0]["index"], img)
    interpreter.invoke()
    output_data = interpreter.get_tensor(output_details[0]["index"])
    prediction = float(output_data[0][0])
    label = "Ripe" if prediction >= threshold else "unripe"
    return label, prediction


def load_detector(model_path: str):
    return YOLO(model_path, task="detect")


def detect_tomatoes(frame: np.ndarray, detector, conf: float = 0.2, iou: float = 0.45, imgsz: int = 640):
    return detector.predict(frame, conf=conf, iou=iou, imgsz=imgsz, verbose=False)


def draw_detector_results(frame: np.ndarray, results) -> np.ndarray:
    return results[0].plot() if results else frame


def gpio_cmd(*args: str) -> None:
    subprocess.run(["gpio", *args], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def setup_motor_pins(dir_pin: int, pul_pin: int) -> None:
    gpio_cmd("mode", str(dir_pin), "out")
    gpio_cmd("mode", str(pul_pin), "out")
    gpio_cmd("write", str(dir_pin), "0")
    gpio_cmd("write", str(pul_pin), "0")


def cleanup_motor_pins(dir_pin: int, pul_pin: int) -> None:
    gpio_cmd("write", str(dir_pin), "0")
    gpio_cmd("write", str(pul_pin), "0")
    gpio_cmd("mode", str(dir_pin), "in")
    gpio_cmd("mode", str(pul_pin), "in")


def rotate_stepper(dir_pin: int, pul_pin: int, clockwise: bool, steps: int = 1000, pulse_delay_ms: float = 1.0) -> None:
    gpio_cmd("write", str(dir_pin), "1" if clockwise else "0")
    delay = pulse_delay_ms / 1000.0
    for _ in range(max(0, steps)):
        gpio_cmd("write", str(pul_pin), "1")
        time.sleep(delay)
        gpio_cmd("write", str(pul_pin), "0")
        time.sleep(delay)


def rotate_by_label(label: str, dir_pin: int, pul_pin: int, steps: int, pulse_delay_ms: float) -> None:
    clockwise = label.lower() == "ripe"
    rotate_stepper(dir_pin, pul_pin, clockwise, steps, pulse_delay_ms)


def capture_one_frame(max_index: int = 3, backend: str = "dshow"):
    cap, idx = open_camera(max_index, backend)
    if cap is None:
        raise RuntimeError("Cannot open camera")
    try:
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError("Failed to read frame")
        return frame, idx
    finally:
        cap.release()


def save_screenshot(frame: np.ndarray, output_path: str) -> None:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out), frame)


def send_file_scp(local_path: str, ssh_host: str, ssh_username: str, remote_file_path: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["scp", "-o", "StrictHostKeyChecking=no", local_path, f"{ssh_username}@{ssh_host}:{remote_file_path}"],
        capture_output=True,
        text=True,
    )


def estimate_distance_cm_stub(bbox_width_px: float, focal_length_px: float, object_width_cm: float) -> float:
    """
    Stub for future distance estimation calibration.
    TODO: replace with calibrated model and/or stereo/depth logic.
    """
    if bbox_width_px <= 0:
        return -1.0
    return (focal_length_px * object_width_cm) / bbox_width_px
