SignLent BIM webcam checker
===========================

Files in this folder
  signlent_webcam.py     the program you run
  signlent_weights.npz   the trained model (used by the program, no TensorFlow needed)
  labels.json            the 10 signs: air, demam, dengar, makan, minum, salah, saya, senyap, tidur, waktu
  hand_landmarker.task   MediaPipe hand model
  signlent_bim.tflite    same model as TFLite, for the future mobile app
  signlent_bim.keras     same model in Keras format, for retraining
  results.json           test accuracy and confusion matrix

Setup (once)
  1. Install Python 3.10, 3.11 or 3.12 from python.org (tick "Add Python to PATH").
  2. Open a terminal in this folder and run:
       pip install mediapipe numpy

Run
  python signlent_webcam.py
  (if the wrong camera opens:  python signlent_webcam.py --camera 1)

Keys
  1-9, 0   choose the sign to practise
  n / p    next / previous sign
  f        free mode: just show what the model recognises
  m        flip the image sent to the model - try this if your signs are often read wrong
  q / Esc  quit

"BETUL! Correct" appears when the model sees the chosen sign with at least 70% confidence
for about half a second. Change with --threshold 0.8 or --hold 20.

Adding your own words
  Copy signlent_record.py, signlent_train.py and base_features.npz into this folder, then:
  1. pip install scikit-learn                      (once)
  2. python signlent_record.py "terima kasih" --person zeexin
       SPACE records 50 samples at a time; move a little between rounds. Aim for 150 per person.
       Repeat with --person for each signer (at least 3 people per word is best).
  3. python signlent_train.py
       Trains on the original 10 signs + everything in my_data/, prints test accuracy,
       backs up the old model to backup/ and saves the new one.
  4. python signlent_webcam.py                      to try it.
  Recordings are only hand points (no video, no faces), saved in my_data/.
  Signs with movement: record the main held hand shape for now. A video model is needed
  later to judge movement properly.

Limits
  - 10 signs only, judged from single frames (hand shape and position, not movement).
  - Trained on 5 signers from the MyWSL2023 dataset (CC BY 4.0, doi:10.17632/cmpv6vj6vh.4).
  - Have a Deaf BIM instructor check the signs before using this with learners.
