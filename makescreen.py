from utils.utils import capture_one_frame, load_config, save_screenshot


def main() -> None:
    cfg = load_config("config/config.yaml")
    transfer = cfg["transfer"]
    camera = cfg["camera"]

    frame, idx = capture_one_frame(camera["max_index"], camera["backend"])
    save_screenshot(frame, transfer["local_screenshot_path"])
    print(f"Screenshot saved: {transfer['local_screenshot_path']} (camera index {idx})")


if __name__ == "__main__":
    main()
