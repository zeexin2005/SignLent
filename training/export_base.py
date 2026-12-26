# %run -i after fix_split.py: save the MyWSL2023 features so new words can be added on the computer.
import numpy as np, shutil, os
out = '/content/signlent_add_words'; os.makedirs(out, exist_ok=True)
np.savez_compressed(f'{out}/base_features.npz', X=Xv.astype(np.float32), y=np.array(yv).astype(str), split=sp.astype(str))
for f in ['signlent_record.py', 'signlent_train.py', 'README.txt', 'signlent_webcam.py']:
    shutil.copy(f'/content/{f}', out)
print({f: round(os.path.getsize(f'{out}/{f}')/1e3) for f in os.listdir(out)}, 'KB')
z = shutil.make_archive('/content/SignLent_add_words', 'zip', out); print(z, round(os.path.getsize(z)/1e6, 2), 'MB')
