import time

from utils.utils import (
    cleanup_motor_pins,
    detect_tomatoes,
    draw_detector_results,
    estimate_distance_cm_stub,
    load_config,
    load_detector,
    open_camera,
    rotate_stepper,
)
import cv2


def main() -> None:
    cfg = load_config("config/config.yaml")
    model_cfg = cfg["models"]
    motor_cfg = cfg["motor"]
    camera_cfg = cfg["camera"]
    distance_cfg = cfg["distance"]

    detector = load_detector(model_cfg["detector_path"])
    cap, idx = open_camera(camera_cfg["max_index"], camera_cfg["backend"])
    if cap is None:
        raise RuntimeError("Cannot open camera")
    print(f"Camera opened index: {idx}")

    last_action_time = 0.0
    try:
        from utils.utils import setup_motor_pins

        setup_motor_pins(motor_cfg["dir_pin"], motor_cfg["pul_pin"])
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            results = detect_tomatoes(
                frame,
                detector,
                conf=model_cfg["detect_conf"],
                iou=model_cfg["detect_iou"],
                imgsz=model_cfg["detect_imgsz"],
            )

            best_box = None
            best_conf = 0.0
            for result in results:
                for box in result.boxes:
                    conf = float(box.conf[0])
                    if conf > best_conf:
                        best_conf = conf
                        best_box = box

            if best_box is not None:
                cls = int(best_box.cls[0])
                label = "Ripe" if cls == 0 else "unripe"
                x1, _, x2, _ = map(int, best_box.xyxy[0])
                width_px = max(1, x2 - x1)
                dist = estimate_distance_cm_stub(
                    width_px, distance_cfg["focal_length_px"], distance_cfg["tomato_diameter_cm"]
                )
                print(f"Best: {label} conf={best_conf:.2f} dist~{dist:.1f}cm")

                now = time.time()
                if now - last_action_time >= 2.0:
                    rotate_stepper(
                        motor_cfg["dir_pin"],
                        motor_cfg["pul_pin"],
                        clockwise=(label.lower() == "ripe"),
                        steps=motor_cfg["steps_per_action"],
                        pulse_delay_ms=motor_cfg["pulse_delay_ms"],
                    )
                    last_action_time = now

            plotted = draw_detector_results(frame, results)
            cv2.imshow("Main2 detect+motor", plotted)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cleanup_motor_pins(motor_cfg["dir_pin"], motor_cfg["pul_pin"])
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
