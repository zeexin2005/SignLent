"""SignLent: record your own BIM signs from the webcam.

Saves hand points (not video) to my_data/<word>__<person>.npy, ready for signlent_train.py.

Run:   python signlent_record.py "terima kasih" --person zeexin
       python signlent_record.py makan --person ali --samples 150

Keys:
  SPACE   start recording (3-second countdown, then records while a hand is visible)
  d       delete everything recorded for this word + person in this session
  q / Esc save and quit

Tips: record 100-200 samples per person per word. Move a little between rounds
(closer / further, slightly left / right, other lighting) so the model learns to be flexible.
Get at least 3 different people for each word.
"""
import argparse
import os
import re
import time

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

from signlent_webcam import HERE, draw_hands, features, text, GREEN, GREY, WHITE


def safe(s):
    return re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('word', help='the sign name, e.g. "terima kasih"')
    ap.add_argument('--person', default='me', help='who is signing (used to test on unseen people)')
    ap.add_argument('--samples', type=int, default=150, help='samples to record in total')
    ap.add_argument('--camera', type=int, default=0)
    ap.add_argument('--flip', action='store_true', help='flip the image sent to the model (match "m" in the checker)')
    args = ap.parse_args()

    word = args.word.strip().lower()
    out_dir = os.path.join(HERE, 'my_data')
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f'{safe(word)}__{safe(args.person)}.npy')
    old = np.load(out_path) if os.path.exists(out_path) else np.zeros((0, 128), np.float32)
    new = []

    options = vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=os.path.join(HERE, 'hand_landmarker.task')),
        running_mode=vision.RunningMode.VIDEO, num_hands=2,
        min_hand_detection_confidence=0.3, min_tracking_confidence=0.3)
    landmarker = vision.HandLandmarker.create_from_options(options)
    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise SystemExit(f'Could not open camera {args.camera}. Try --camera 1')

    state, countdown_end, last_t, t0 = 'idle', 0.0, 0.0, time.time()
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        model_frame = cv2.flip(frame, 1) if args.flip else frame
        rgb = cv2.cvtColor(model_frame, cv2.COLOR_BGR2RGB)
        result = landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb),
                                             int((time.time() - t0) * 1000))
        feats = features(result)
        now = time.time()
        total = len(old) + len(new)

        if state == 'countdown' and now >= countdown_end:
            state = 'recording'
        if state == 'recording' and feats is not None and now - last_t > 0.06:   # ~15 samples a second
            new.append(feats.astype(np.float32)); last_t = now
            if total + 1 >= args.samples or len(new) % 50 == 0:
                state = 'idle'   # pause every 50 so you can move a little

        view = cv2.flip(frame, 1)
        draw_hands(view, result, mirrored_display=True, input_flipped=args.flip)
        h, w = view.shape[:2]
        cv2.rectangle(view, (0, 0), (w, 70), (40, 40, 40), -1)
        text(view, f'Recording: {word.upper()}   ({args.person})', (15, 45), 0.9)
        cv2.rectangle(view, (15, 80), (15 + int((w - 30) * min(total / args.samples, 1)), 92), GREEN, -1)
        text(view, f'{total} / {args.samples}', (15, 120), 0.7)

        if state == 'countdown':
            text(view, str(int(countdown_end - now) + 1), (w // 2 - 20, h // 2), 3, WHITE, 5)
        elif state == 'recording':
            text(view, 'RECORDING' if feats is not None else 'show your hand...', (15, 160), 1.0,
                 (60, 60, 230) if feats is not None else GREY, 2)
        elif total >= args.samples:
            text(view, 'Done! Press q to save', (15, 160), 1.0, GREEN, 2)
        else:
            text(view, 'SPACE = record 50 more   (move a little between rounds)', (15, 160), 0.7, GREY, 2)
        text(view, 'SPACE record | d delete this session | q save & quit', (15, h - 15), 0.5, GREY, 1)
        cv2.imshow('SignLent recorder', view)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord('q'), 27):
            break
        elif key == ord(' ') and state == 'idle' and total < args.samples:
            state, countdown_end = 'countdown', now + 3
        elif key == ord('d'):
            new, state = [], 'idle'

    cap.release()
    cv2.destroyAllWindows()
    if new:
        np.save(out_path, np.concatenate([old, np.array(new, np.float32)]))
        print(f'Saved {len(new)} new samples for "{word}" ({args.person}) -> {out_path}')
        print(f'Total for this word + person: {len(old) + len(new)}')
    else:
        print('Nothing new recorded.')
    names = open(os.path.join(out_dir, 'words.txt'), 'a+', encoding='utf-8')
    names.seek(0)
    if f'{safe(word)}\t{word}\n' not in names.read():
        names.write(f'{safe(word)}\t{word}\n')
    names.close()


if __name__ == '__main__':
    main()
