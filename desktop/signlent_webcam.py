"""SignLent BIM webcam checker.

Runs the trained SignLent model on your webcam, live.
Files needed in the same folder as this script:
  signlent_weights.npz, labels.json, hand_landmarker.task

Install once:   pip install mediapipe numpy
Run:            python signlent_webcam.py

Keys:
  1-9, 0   pick the sign to practise (shown at the top)
  n / p    next / previous sign
  f        free mode (just show what the model sees)
  m        flip the camera image sent to the model (try this if results look wrong)
  q / Esc  quit
"""
import argparse
import collections
import json
import os
import time

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------- model (same maths as the Keras model, no TensorFlow needed) ----------
class SignModel:
    def __init__(self, weights_path, labels_path):
        w = np.load(weights_path)
        self.layers = [(w[f'W{i}'], w[f'b{i}']) for i in range(len(w.files) // 2)]
        self.labels = json.load(open(labels_path, encoding='utf-8'))

    def predict(self, x):
        h = x.astype(np.float32)
        for i, (W, b) in enumerate(self.layers):
            h = h @ W + b
            if i < len(self.layers) - 1:
                h = np.maximum(h, 0)          # relu
        e = np.exp(h - h.max())
        return e / e.sum()                    # softmax


# ---------- features (must match the training notebook exactly) ----------
def hand_vector(lms):
    pts = np.array([[p.x, p.y, p.z] for p in lms], dtype=np.float32)
    pts -= pts[0]
    scale = np.max(np.linalg.norm(pts[:, :2], axis=1)) or 1.0
    return (pts / scale).flatten()


def features(result):
    if not result.hand_landmarks:
        return None
    slots = {'Left': np.zeros(63, np.float32), 'Right': np.zeros(63, np.float32)}
    present = {'Left': 0.0, 'Right': 0.0}
    for lms, hd in zip(result.hand_landmarks, result.handedness):
        side = hd[0].category_name
        if present[side] == 0.0:
            slots[side] = hand_vector(lms)
            present[side] = 1.0
    return np.concatenate([slots['Left'], slots['Right'], [present['Left'], present['Right']]])


# ---------- drawing ----------
CONNECTIONS = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11),
               (11, 12), (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17)]
TEAL = (160, 160, 0)      # BGR
GREEN = (80, 200, 80)
WHITE = (255, 255, 255)
GREY = (170, 170, 170)


def draw_hands(img, result, mirrored_display, input_flipped):
    h, w = img.shape[:2]
    flip_x = mirrored_display != input_flipped
    for lms in result.hand_landmarks:
        pts = [(int(((1 - p.x) if flip_x else p.x) * w), int(p.y * h)) for p in lms]
        for a, b in CONNECTIONS:
            cv2.line(img, pts[a], pts[b], TEAL, 2, cv2.LINE_AA)
        for pt in pts:
            cv2.circle(img, pt, 4, WHITE, -1, cv2.LINE_AA)


def text(img, s, org, scale=0.8, color=WHITE, thick=2):
    cv2.putText(img, s, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thick + 3, cv2.LINE_AA)
    cv2.putText(img, s, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thick, cv2.LINE_AA)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--camera', type=int, default=0, help='camera number (0 = built-in)')
    ap.add_argument('--threshold', type=float, default=0.70, help='confidence needed to count as correct')
    ap.add_argument('--hold', type=int, default=12, help='frames the sign must be held')
    args = ap.parse_args()

    model = SignModel(os.path.join(HERE, 'signlent_weights.npz'), os.path.join(HERE, 'labels.json'))
    labels = model.labels
    options = vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=os.path.join(HERE, 'hand_landmarker.task')),
        running_mode=vision.RunningMode.VIDEO, num_hands=2,
        min_hand_detection_confidence=0.3, min_tracking_confidence=0.3)
    landmarker = vision.HandLandmarker.create_from_options(options)

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise SystemExit(f'Could not open camera {args.camera}. Try --camera 1')

    target = 0            # index into labels, or None for free mode
    flip_input = False    # 'm' toggles
    history = collections.deque(maxlen=8)
    held = 0
    t0 = time.time()

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        model_frame = cv2.flip(frame, 1) if flip_input else frame
        rgb = cv2.cvtColor(model_frame, cv2.COLOR_BGR2RGB)
        result = landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb),
                                             int((time.time() - t0) * 1000))
        feats = features(result)
        if feats is None:
            history.clear()
        else:
            history.append(model.predict(feats))

        view = cv2.flip(frame, 1)   # mirror view, like a selfie
        draw_hands(view, result, mirrored_display=True, input_flipped=flip_input)
        h, w = view.shape[:2]
        cv2.rectangle(view, (0, 0), (w, 70), (40, 40, 40), -1)

        if target is None:
            text(view, 'Free mode  (press 1-0 to practise a sign)', (15, 45), 0.8)
        else:
            text(view, f'Sign: {labels[target].upper()}', (15, 47), 1.2)
            text(view, f'{target + 1 if target < 9 else 0}/{len(labels)}', (w - 90, 45), 0.8, GREY)

        if history:
            probs = np.mean(history, axis=0)
            top = int(probs.argmax())
            # top-3 bars
            for k, i in enumerate(np.argsort(probs)[::-1][:3]):
                y0 = h - 110 + k * 32
                cv2.rectangle(view, (15, y0), (15 + int(250 * probs[i]), y0 + 22), TEAL, -1)
                text(view, f'{labels[i]} {probs[i]:.0%}', (275, y0 + 18), 0.6)
            if target is not None:
                if top == target and probs[target] >= args.threshold:
                    held += 1
                else:
                    held = 0
                if held >= args.hold:
                    text(view, 'BETUL!  Correct', (15, 120), 1.4, GREEN, 3)
                else:
                    text(view, f'Model sees: {labels[top]}', (15, 115), 0.8, GREY)
            else:
                text(view, f'{labels[top]}  {probs[top]:.0%}', (15, 120), 1.4, GREEN, 3)
        else:
            held = 0
            text(view, 'No hand found - show your hand(s) to the camera', (15, 115), 0.7, GREY)

        text(view, f"q quit | n/p change sign | f free | m flip input ({'on' if flip_input else 'off'})",
             (15, h - 15), 0.5, GREY, 1)
        cv2.imshow('SignLent BIM checker', view)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord('q'), 27):
            break
        elif key == ord('n'):
            target = 0 if target is None else (target + 1) % len(labels); held = 0
        elif key == ord('p'):
            target = 0 if target is None else (target - 1) % len(labels); held = 0
        elif key == ord('f'):
            target = None
        elif key == ord('m'):
            flip_input = not flip_input; history.clear()
        elif ord('0') <= key <= ord('9'):
            i = 9 if key == ord('0') else key - ord('1')
            if i < len(labels):
                target = i; held = 0

    cap.release()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
