from utils.utils import cleanup_motor_pins, load_config


def main() -> None:
    cfg = load_config("config/config.yaml")
    motor_cfg = cfg["motor"]
    cleanup_motor_pins(motor_cfg["dir_pin"], motor_cfg["pul_pin"])
    print("Pins are cleaned.")


if __name__ == "__main__":
    main()
