# OrangePi Tomato Modular Repo

Репозиторий собран на основе логики из backup:
- `main.py` (классификация + мотор),
- `makescreen.py` (снять кадр),
- `SendScreen.py` (снять и отправить по SCP),
- `clearpin.py` (очистка GPIO).

Цель: иметь переиспользуемый `utils/utils.py`, чтобы новые сценарии писать через импорт функций, без копипаста.

## Структура

- `models/`
  - `model.tflite` — классификатор (спелый/неспелый кадр)
  - `best_int8.tflite` — детектор (bbox по каждому помидору)
- `config/config.yaml` — все параметры (камера, модели, мотор, SCP, distance stub)
- `utils/utils.py` — основные функции:
  - камера (`open_camera`, `capture_one_frame`)
  - классификация (`load_classifier`, `predict_ripe_unripe`)
  - детекция (`load_detector`, `detect_tomatoes`, `draw_detector_results`)
  - мотор (`setup_motor_pins`, `rotate_stepper`, `rotate_by_label`, `cleanup_motor_pins`)
  - скриншот/SCP (`save_screenshot`, `send_file_scp`)
  - заглушка расстояния (`estimate_distance_cm_stub`)
- `img/` — тестовые изображения (`ripe1.jpg`, `unripe1.jpg`)
- `main.py` — версия близкая к старой логике backup
- `main2.py` — та же идея, но уже через `utils` + детектор
- `makescreen.py` — снять кадр и сохранить
- `SendScreen.py` — снять кадр и отправить на основной ПК
- `clearpin.py` — очистить пины двигателя

## Установка на чистую Ubuntu (OrangePi)

### 1) Обновление системы

```bash
sudo apt update
sudo apt -y upgrade
sudo apt -y autoremove
```

### 2) Системные зависимости

```bash
sudo apt install -y \
  git curl wget ca-certificates \
  python3 python3-pip python3-venv python3-dev \
  build-essential pkg-config cmake \
  libgl1 libglib2.0-0 libjpeg-dev zlib1g-dev \
  v4l-utils ffmpeg openssh-client
```

### 3) Установка `gpio` CLI (wiringOP)

```bash
cd ~
git clone https://github.com/orangepi-xunlong/wiringOP.git
cd wiringOP
chmod +x build
sudo ./build clean
sudo ./build
gpio -v
gpio readall
```

### 4) Клонирование и Python окружение

```bash
git clone <YOUR_REPO_URL> orangepi_modular_repo
cd orangepi_modular_repo
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

Если `tflite-runtime` не ставится на вашей сборке:

```bash
pip uninstall -y tflite-runtime
pip install tensorflow
```

## Настройка

Открой `config/config.yaml` и проверь:
- `camera.backend` (`dshow` для Windows, `v4l2` для Linux),
- `motor.dir_pin` и `motor.pul_pin`,
- `transfer.ssh_host`, `transfer.ssh_username`, `transfer.remote_file_path`,
- `models.*` пути к моделям.

## Запуск

### 1) Старый стиль логики (как backup)

```bash
python main.py
```

### 2) Новый стиль через utils (рекомендуется)

```bash
python main2.py
```

### 3) Очистить пины

```bash
python clearpin.py
```

### 4) Сделать скриншот с камеры

```bash
python makescreen.py
```

### 5) Сделать скриншот и отправить на основной ПК

```bash
python SendScreen.py
```

## Про расстояние (заглушка)

В `utils/utils.py` есть `estimate_distance_cm_stub(...)`.
Сейчас это базовая формула (pinhole), но она помечена как TODO для будущей калибровки под вашу камеру/реальные размеры томатов.
