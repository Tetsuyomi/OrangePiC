import cv2
import numpy as np
import tflite_runtime.interpreter as tflite
import time
import subprocess

# Путь к модели TFLite
MODEL_PATH = "models/model.tflite"

# Инициализация модели TensorFlow Lite
interpreter = tflite.Interpreter(model_path=MODEL_PATH)
interpreter.allocate_tensors()
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()
print("Model is loaded")


def preprocess_image(image):
    img = cv2.resize(image, (64, 64))
    img = img.astype("float32") / 255.0
    img = np.expand_dims(img, axis=0)
    return img


print("Process start")
cap = None
for i in range(3):
    cap = cv2.VideoCapture(i)
    if cap.isOpened():
        print(f"Cams with index {i} is open")
        break

if cap is None or not cap.isOpened():
    print("Error off cam opens")
    raise SystemExit(1)

DIR_PIN = 10
PUL_PIN = 13

subprocess.call(["gpio", "mode", str(DIR_PIN), "out"])
subprocess.call(["gpio", "mode", str(PUL_PIN), "out"])

start_time = time.time()
iteration = 0

while True:
    ret, frame = cap.read()
    if not ret:
        print("Error ret reading.")
        break

    img = preprocess_image(frame)
    interpreter.set_tensor(input_details[0]["index"], img)
    interpreter.invoke()
    output_data = interpreter.get_tensor(output_details[0]["index"])
    prediction = output_data[0][0]
    predicted_label = "Ripe" if prediction >= 0.5 else "unripe"

    if time.time() - start_time >= 5:
        print(f"Prediction: {predicted_label} (value: {prediction:.4f})")
        start_time = time.time()
        iteration += 1

        if predicted_label == "Ripe":
            subprocess.call(["gpio", "write", str(DIR_PIN), "1"])
        else:
            subprocess.call(["gpio", "write", str(DIR_PIN), "0"])

        step_count = 0
        delay = 0.001
        while step_count != 1000:
            subprocess.call(["gpio", "write", str(PUL_PIN), "1"])
            time.sleep(delay)
            subprocess.call(["gpio", "write", str(PUL_PIN), "0"])
            time.sleep(delay)
            step_count += 1

        subprocess.call(["gpio", "write", str(PUL_PIN), "0"])

    if iteration > 0 and iteration % 6 == 0:
        user_input = input("Stop? (y/n): ")
        if user_input.lower() == "y":
            break

subprocess.call(["gpio", "write", str(DIR_PIN), "0"])
subprocess.call(["gpio", "write", str(PUL_PIN), "0"])
subprocess.call(["gpio", "mode", str(DIR_PIN), "in"])
subprocess.call(["gpio", "mode", str(PUL_PIN), "in"])
cap.release()
cv2.destroyAllWindows()
print("Program completed.")
