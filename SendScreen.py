from pathlib import Path
import subprocess

from utils.utils import capture_one_frame, load_config, save_screenshot, send_file_scp


def main() -> None:
    cfg = load_config("config/config.yaml")
    camera = cfg["camera"]
    transfer = cfg["transfer"]

    frame, idx = capture_one_frame(camera["max_index"], camera["backend"])
    local_path = transfer["local_screenshot_path"]
    save_screenshot(frame, local_path)
    print(f"Screenshot saved: {local_path} (camera index {idx})")

    result = send_file_scp(
        local_path=local_path,
        ssh_host=transfer["ssh_host"],
        ssh_username=transfer["ssh_username"],
        remote_file_path=transfer["remote_file_path"],
    )
    if result.returncode == 0:
        print("Screenshot sent to main computer.")
        try:
            Path(local_path).unlink(missing_ok=True)
        except TypeError:
            if Path(local_path).exists():
                subprocess.run(["rm", local_path], check=False)
    else:
        print(f"SCP error: {result.stderr}")


if __name__ == "__main__":
    main()
