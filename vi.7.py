
import cv2
import torch
import easyocr
import numpy as np

# -----------------------------
# CONFIGURATION
# -----------------------------
CAMERA_INDEX = 0
CONF_THRESHOLD = 0.4
YOLO_MODEL_PATH = "lp_detector.pt"
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# -----------------------------
# LOAD YOLOv5 MODEL
# -----------------------------
print("[INFO] Loading YOLOv5 model...")
model = torch.hub.load(
    'ultralytics/yolov5',
    'custom',
    path=YOLO_MODEL_PATH,
    force_reload=False
)

model.conf = CONF_THRESHOLD
model.iou = 0.45

# -----------------------------
# LOAD OCR MODEL
# -----------------------------
print("[INFO] Loading EasyOCR...")
reader = easyocr.Reader(['en'], gpu=True)

# -----------------------------
# OPEN CAMERA
# -----------------------------
cap = cv2.VideoCapture(CAMERA_INDEX)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

if not cap.isOpened():
    print("[ERROR] Camera not accessible")
    exit()

print("[INFO] Starting real-time license plate recognition...")

# -----------------------------
# MAIN LOOP
# -----------------------------
while True:
    ret, frame = cap.read()
    if not ret:
        break

    # YOLO inference
    results = model(frame, size=416)
    detections = results.xyxy[0]

    for det in detections:
        x1, y1, x2, y2, conf, cls = det.tolist()
        x1, y1, x2, y2 = map(int, [x1, y1, x2, y2])

        # Crop license plate
        plate_img = frame[y1:y2, x1:x2]

        if plate_img.size == 0:
            continue

        # Preprocess for OCR
        gray = cv2.cvtColor(plate_img, cv2.COLOR_BGR2GRAY)
        gray = cv2.bilateralFilter(gray, 11, 17, 17)
        _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)

        # OCR
        text_results = reader.readtext(thresh, detail=0)

        plate_text = ""
        if len(text_results) > 0:
            plate_text = text_results[0]

        # Draw bounding box
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

        # Draw text
        cv2.putText(
            frame,
            plate_text,
            (x1, y1 - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (0, 255, 0),
            2
        )

    # Display
    cv2.imshow("License Plate Recognition - Jetson Nano", frame)

    # Exit on 'q'
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# -----------------------------
# CLEANUP
# -----------------------------
cap.release()
cv2.destroyAllWindows()
print("[INFO] Program terminated.")

