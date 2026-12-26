# %run -i after the notebook + fix_split.py. Measures, on the RAW photos, where each hand is relative to the head
# and how the head is tilted, per sign. Saves body.json to Drive for the SignLent web avatar.
import json, os, urllib.request, numpy as np, collections
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

if not os.path.exists('/content/pose_landmarker_lite.task'):
    urllib.request.urlretrieve('https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task', '/content/pose_landmarker_lite.task')
pose = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
    base_options=mp_python.BaseOptions(model_asset_path='/content/pose_landmarker_lite.task'),
    running_mode=vision.RunningMode.IMAGE, min_pose_detection_confidence=0.3))

raw = [p for p in images if 'RAW' in p and '/train/' in p]
by = collections.defaultdict(list)
for p in raw:
    by[os.path.basename(os.path.dirname(p))].append(p)

rows = collections.defaultdict(list)
for lab, ps in sorted(by.items()):
    for p in ps[::max(1, len(ps) // 70)][:70]:
        im = mp.Image.create_from_file(p)
        pr = pose.detect(im); hr = landmarker.detect(im)
        if not pr.pose_landmarks or not hr.hand_landmarks:
            continue
        L = pr.pose_landmarks[0]
        nose = np.array([L[0].x, L[0].y]); le, re_ = np.array([L[7].x, L[7].y]), np.array([L[8].x, L[8].y])
        ew = np.linalg.norm(le - re_)                      # ear-to-ear width = head size
        if ew < 1e-3:
            continue
        a = np.array([L[2].x, L[2].y]) - np.array([L[5].x, L[5].y])   # eye line
        roll = float(np.degrees(np.arctan2(a[1], a[0])))
        if roll > 90: roll -= 180
        if roll < -90: roll += 180
        sh = np.array([(L[11].x + L[12].x) / 2, (L[11].y + L[12].y) / 2])
        pitch = float(((nose - (le + re_) / 2)[1]) / ew)   # nose below ears = head down
        hands = {}
        for lms, hd in zip(hr.hand_landmarks, hr.handedness):
            side = 'L' if hd[0].category_name == 'Left' else 'R'
            if side in hands: continue
            pc = np.mean([[lms[i].x, lms[i].y] for i in (0, 5, 9, 13, 17)], axis=0)
            hands[side] = ((pc - nose) / ew).tolist()
        rows[lab].append({'roll': roll, 'pitch': pitch, 'hands': hands, 'sh': ((sh - nose) / ew).tolist()})

out = {}
for lab, rs in sorted(rows.items()):
    o = {'n': len(rs), 'roll': round(float(np.median([r['roll'] for r in rs])), 1),
         'pitch': round(float(np.median([r['pitch'] for r in rs])), 3),
         'shoulder': np.median([r['sh'] for r in rs], axis=0).round(3).tolist(), 'hands': {}}
    for side in ('L', 'R'):
        v = [r['hands'][side] for r in rs if side in r['hands']]
        if v:
            o['hands'][side] = {'pos': np.median(v, axis=0).round(3).tolist(), 'share': round(len(v) / len(rs), 2)}
    out[lab] = o
    print(lab, o)
json.dump(out, open('/content/drive/MyDrive/SignLent_web_assets/body.json', 'w'), indent=1)
print('saved body.json')
