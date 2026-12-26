# Run with %run -i after fix_split.py. Exports numpy weights, checks they match Keras, builds the folder + zip.
import numpy as np, shutil, os, json, importlib.util
out = '/content/signlent_model'
ws = model.get_weights()
np.savez(f'{out}/signlent_weights.npz', **{f'W{i//2}' if i % 2 == 0 else f'b{i//2}': w for i, w in enumerate(ws)})
spec = importlib.util.spec_from_file_location('sw', '/content/signlent_webcam.py')
sw = importlib.util.module_from_spec(spec); spec.loader.exec_module(sw)
m = sw.SignModel(f'{out}/signlent_weights.npz', f'{out}/labels.json')
Xt = Xv[test_i]
np_pred = np.array([m.predict(x) for x in Xt])
k_pred = model.predict(Xt, verbose=0)
print('Max difference numpy vs Keras:', float(np.abs(np_pred - k_pred).max()))
print('Numpy test accuracy:', f'{(np_pred.argmax(1) == yi[test_i]).mean():.1%}')
for f in ['/content/signlent_webcam.py', '/content/README.txt', '/content/hand_landmarker.task']:
    shutil.copy(f, out)
zip_path = shutil.make_archive('/content/SignLent_BIM_checker', 'zip', out)
print('Zip:', zip_path, round(os.path.getsize(zip_path) / 1e6, 1), 'MB')
print(sorted(os.listdir(out)))
