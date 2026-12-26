# %run -i after fix_split.py. Collects what the SignLent web platform needs into Drive.
import json, os, shutil, subprocess, tarfile, urllib.request, datetime
from PIL import Image

out = '/content/drive/MyDrive/SignLent_web_assets'
os.makedirs(out + '/refs', exist_ok=True)

# 1. MediaPipe Tasks Vision web files, newest version at least 14 days old
meta = json.load(urllib.request.urlopen('https://registry.npmjs.org/@mediapipe/tasks-vision'))
cut = datetime.datetime.utcnow() - datetime.timedelta(days=14)
vers = [(t, v) for v, t in meta['time'].items() if v[0].isdigit() and '-' not in v
        and datetime.datetime.fromisoformat(t.replace('Z', '')) < cut]
ver = max(vers)[1]
print('tasks-vision version', ver)
tgz = f'/content/tasks-vision-{ver}.tgz'
urllib.request.urlretrieve(meta['versions'][ver]['dist']['tarball'], tgz)
with tarfile.open(tgz) as t:
    t.extractall('/content/tv')
pkg = '/content/tv/package'
print(sorted(os.listdir(pkg)), sorted(os.listdir(pkg + '/wasm')))
for f in ['vision_bundle.mjs']:
    shutil.copy(f'{pkg}/{f}', out)
for f in ['vision_wasm_internal.js', 'vision_wasm_internal.wasm']:
    shutil.copy(f'{pkg}/wasm/{f}', out)
shutil.copy('/content/hand_landmarker.task', out)
open(out + '/version.txt', 'w').write(ver)

# 2. model weights as JSON (same layer order as signlent_weights.npz)
ws = model.get_weights()
json.dump({'labels': classes, 'layers': [{'W': ws[i].round(5).tolist(), 'b': ws[i + 1].round(5).tolist()}
                                         for i in range(0, len(ws), 2)]},
          open(out + '/weights.json', 'w'), separators=(',', ':'))

# 3. one hand-only reference photo per sign (CROP version, a train image where a hand was found)
picked = {}
for p in kept_paths:
    if 'CROP' in p and '/train/' in p:
        lab = os.path.basename(os.path.dirname(p))
        picked.setdefault(lab, []).append(p)
for lab, ps in sorted(picked.items()):
    im = Image.open(ps[len(ps) // 2]).convert('RGB')
    im.thumbnail((360, 360))
    im.save(f'{out}/refs/{lab}.jpg', quality=82)
print({f: round(os.path.getsize(f'{out}/{f}') / 1e6, 2) for f in os.listdir(out) if f != 'refs'}, 'MB')
print('refs:', sorted(os.listdir(out + '/refs')))
