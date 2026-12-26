"""SignLent: retrain the model with your own recorded signs.

Combines the original 10 MyWSL2023 signs (base_features.npz) with everything in my_data/,
trains a new model and replaces signlent_weights.npz + labels.json (old ones are backed up).

Install once:  pip install scikit-learn
Run:           python signlent_train.py
               python signlent_train.py --no-base     (only your own words)
"""
import argparse
import collections
import glob
import json
import os
import shutil
import time

import numpy as np
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier

HERE = os.path.dirname(os.path.abspath(__file__))


def load_my_data():
    names = {}
    words_txt = os.path.join(HERE, 'my_data', 'words.txt')
    if os.path.exists(words_txt):
        for line in open(words_txt, encoding='utf-8'):
            if '\t' in line:
                k, v = line.rstrip('\n').split('\t', 1)
                names[k] = v
    X, y, person = [], [], []
    for path in sorted(glob.glob(os.path.join(HERE, 'my_data', '*.npy'))):
        base = os.path.splitext(os.path.basename(path))[0]
        word_key, _, who = base.partition('__')
        arr = np.load(path)
        X.append(arr)
        y += [names.get(word_key, word_key.replace('_', ' '))] * len(arr)
        person += [who or 'unknown'] * len(arr)
    if not X:
        return np.zeros((0, 128), np.float32), np.array([]), np.array([])
    return np.concatenate(X), np.array(y), np.array(person)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--no-base', action='store_true', help='leave out the original 10 MyWSL2023 signs')
    args = ap.parse_args()
    rng = np.random.default_rng(0)

    Xm, ym, pm = load_my_data()
    print(f'Your recordings: {len(Xm)} samples')
    for w, n in sorted(collections.Counter(ym).items()):
        people = sorted(set(pm[ym == w]))
        flag = '  <- record more (aim for 100+)' if n < 60 else ''
        print(f'  {w}: {n} samples from {len(people)} person(s) {people}{flag}')

    # ---- train / test split ----
    tr_X, tr_y, te_X, te_y = [], [], [], []
    for w in sorted(set(ym)):
        m = ym == w
        Xw, pw = Xm[m], pm[m]
        people = sorted(set(pw))
        if len(people) >= 2:
            test_person = people[-1]          # test on someone the model has not seen for this word
            te, tr = pw == test_person, pw != test_person
            print(f'  testing "{w}" on {test_person}, who is left out of training for it')
        else:
            idx = rng.permutation(len(Xw)); cut = max(1, len(Xw) // 5)
            te = np.zeros(len(Xw), bool); te[idx[:cut]] = True; tr = ~te
        tr_X.append(Xw[tr]); tr_y += [w] * int(tr.sum()); te_X.append(Xw[te]); te_y += [w] * int(te.sum())

    base_path = os.path.join(HERE, 'base_features.npz')
    if not args.no_base:
        if os.path.exists(base_path):
            b = np.load(base_path, allow_pickle=False)
            is_test = b['split'] == 'test'
            tr_X.append(b['X'][~is_test]); tr_y += list(b['y'][~is_test])
            te_X.append(b['X'][is_test]); te_y += list(b['y'][is_test])
            print(f'Original MyWSL2023 signs: {len(b["X"])} samples, 10 signs')
        else:
            print('base_features.npz not found: training on your recordings only.')

    X_tr, y_tr = np.concatenate(tr_X), np.array(tr_y)
    X_te, y_te = np.concatenate(te_X), np.array(te_y)
    classes = sorted(set(y_tr))
    if len(classes) < 2:
        raise SystemExit('Need at least 2 different signs to train.')

    # small jitter so the model tolerates slightly different hands (same as the notebook)
    def augment(x):
        return x + rng.normal(0, 0.02, x.shape).astype(np.float32) * (x != 0)
    X_fit = np.concatenate([X_tr] + [augment(X_tr) for _ in range(3)])
    y_fit = np.concatenate([y_tr] * 4)

    print(f'\nTraining on {len(X_tr)} samples (+ jitter), {len(classes)} signs...')
    t = time.time()
    clf = MLPClassifier(hidden_layer_sizes=(128, 64), alpha=1e-3, batch_size=64, max_iter=300,
                        early_stopping=True, validation_fraction=0.15, n_iter_no_change=20, random_state=0)
    clf.fit(X_fit, y_fit)
    print(f'Done in {time.time() - t:.0f}s')

    if len(X_te):
        pred = clf.predict(X_te)
        print(f'\nTEST ACCURACY: {(pred == y_te).mean():.1%}  ({len(X_te)} test samples)\n')
        print(classification_report(y_te, pred, labels=classes, digits=3, zero_division=0))
        cm = confusion_matrix(y_te, pred, labels=classes)
        print('Most common mistakes:')
        mistakes = [(cm[i, j], classes[i], classes[j]) for i in range(len(classes))
                    for j in range(len(classes)) if i != j and cm[i, j]]
        for n, a, b_ in sorted(mistakes, reverse=True)[:8]:
            print(f'  {a} read as {b_}: {n}')
        if not mistakes:
            print('  none')

    # ---- save (back up the old model first) ----
    wpath, lpath = os.path.join(HERE, 'signlent_weights.npz'), os.path.join(HERE, 'labels.json')
    if os.path.exists(wpath):
        bdir = os.path.join(HERE, 'backup', time.strftime('%Y%m%d_%H%M%S'))
        os.makedirs(bdir, exist_ok=True)
        for p in (wpath, lpath):
            if os.path.exists(p):
                shutil.copy(p, bdir)
        print(f'\nOld model backed up to {bdir}')
    order = [str(c) for c in clf.classes_]
    weights = {}
    for i, (W, b_) in enumerate(zip(clf.coefs_, clf.intercepts_)):
        weights[f'W{i}'], weights[f'b{i}'] = W.astype(np.float32), b_.astype(np.float32)
    np.savez(wpath, **weights)
    json.dump(order, open(lpath, 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'New model saved: {len(order)} signs -> {order}')
    print('Run  python signlent_webcam.py  to try it.')


if __name__ == '__main__':
    main()
