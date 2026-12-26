# Re-split MyWSL2023 properly: one image version only, and the dataset's own train/test folders.
# Uses X, y, kept_paths, images, labels, features() from the notebook's earlier cells.
import os, json, re
import numpy as np
from collections import Counter, defaultdict
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix
import tensorflow as tf

def parts(p):
    return p.replace('/content/data/', '').split('/')

def version_of(p):
    hits = [s for s in parts(p) if 'DATA' in s.upper()]
    return hits[-1] if hits else 'default'

def split_of(p):
    for s in parts(p):
        if s.lower() in ('train', 'training'): return 'train'
        if s.lower() in ('test', 'testing'): return 'test'
        if s.lower() in ('val', 'valid', 'validation'): return 'val'
    return 'none'

all_v = Counter(version_of(p) for p in images)
kept_v = Counter(version_of(p) for p in kept_paths)
print('Image versions in the download (images / hands found):')
for v in all_v:
    print(f'  {v}: {all_v[v]} / {kept_v.get(v, 0)} ({kept_v.get(v, 0) / all_v[v]:.0%})')
print('Splits:', Counter((version_of(p), split_of(p)) for p in images))

best = max(all_v, key=lambda v: kept_v.get(v, 0) / all_v[v])
print('\nUsing version:', best)

idx = [i for i, p in enumerate(kept_paths) if version_of(p) == best]
Xv = X[idx]; yv = np.array(y)[idx]; pv = [kept_paths[i] for i in idx]
enc = LabelEncoder().fit(yv); yi = enc.transform(yv); classes = list(enc.classes_)

sp = np.array([split_of(p) for p in pv])
if (sp == 'test').any() and (sp == 'train').any():
    test_i = np.where(sp == 'test')[0]
    train_pool = np.where(sp != 'test')[0]
    print(f'Using the dataset\'s own test folder ({len(test_i)} images).')
else:
    train_pool, test_i = train_test_split(np.arange(len(Xv)), test_size=0.15, stratify=yi, random_state=0)
    print('No test folder found: random split.')
train_i, val_i = train_test_split(train_pool, test_size=0.15, stratify=yi[train_pool], random_state=0)
print(f'train {len(train_i)} / val {len(val_i)} / test {len(test_i)}')

def augment(x):
    return x + np.random.normal(0, 0.02, x.shape).astype(np.float32) * (x != 0)

np.random.seed(0); tf.random.set_seed(0)
X_train = np.concatenate([Xv[train_i]] + [augment(Xv[train_i]) for _ in range(3)])
y_train = np.concatenate([yi[train_i]] * 4)

model = tf.keras.Sequential([
    tf.keras.layers.Input(shape=(Xv.shape[1],)),
    tf.keras.layers.Dense(128, activation='relu'),
    tf.keras.layers.Dropout(0.3),
    tf.keras.layers.Dense(64, activation='relu'),
    tf.keras.layers.Dropout(0.3),
    tf.keras.layers.Dense(len(classes), activation='softmax')])
model.compile(optimizer='adam', loss='sparse_categorical_crossentropy', metrics=['accuracy'])
hist = model.fit(X_train, y_train, validation_data=(Xv[val_i], yi[val_i]), epochs=200, batch_size=64, verbose=0,
                 callbacks=[tf.keras.callbacks.EarlyStopping(patience=20, restore_best_weights=True)])

pred = model.predict(Xv[test_i], verbose=0).argmax(1)
acc = (pred == yi[test_i]).mean()
print(f'\nEpochs: {len(hist.history["loss"])}, best val acc {max(hist.history["val_accuracy"]):.1%}')
print(f'TEST ACCURACY: {acc:.1%}\n')
print(classification_report(yi[test_i], pred, target_names=classes, digits=3))
cm = confusion_matrix(yi[test_i], pred)
print('Confusion matrix (rows = true, cols = predicted):', classes)
print(cm)

os.makedirs('/content/signlent_model', exist_ok=True)
model.save('/content/signlent_model/signlent_bim.keras')
json.dump(classes, open('/content/signlent_model/labels.json', 'w'))
open('/content/signlent_model/signlent_bim.tflite', 'wb').write(tf.lite.TFLiteConverter.from_keras_model(model).convert())
json.dump({'version': best, 'test_accuracy': float(acc), 'n_train': int(len(train_i)), 'n_val': int(len(val_i)),
           'n_test': int(len(test_i)), 'classes': classes, 'confusion_matrix': cm.tolist()},
          open('/content/signlent_model/results.json', 'w'), indent=1)
print('Saved to /content/signlent_model:', os.listdir('/content/signlent_model'))
