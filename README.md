# SignLent

SignLent is a scholarship community project (Yayasan Tunku Abdul Rahman, BTAR 2025) by Lim Zee Xin, Software Engineering, Universiti Sains Malaysia. It introduces **Bahasa Isyarat Malaysia (BIM)** to young people through a short intro session, 4-week peer practice groups, and a learning platform with an AI sign checker.

> Status: draft. The sign steps have not yet been reviewed by a Deaf BIM instructor. Every sign will be checked before it is used in class.

## What is in this repository

| Folder | What it is |
|---|---|
| `web/` | The web platform (one `index.html`). Learn 10 signs from the cartoon avatar Isya, practise in front of the camera with an on-device AI, quiz, 4-week group plan. Malay, English and Chinese. Learner / teacher / admin roles when opened on claude.ai. |
| `desktop/` | Python webcam checker for a computer, plus tools to record new signs and retrain the model (see `desktop/README.txt`). |
| `training/` | Google Colab notebook and scripts used to train the model on MyWSL2023, export it, and measure hand and head positions for the avatar. |
| `survey/` | Google Apps Script survey web app used before the YTAR proposal. |

## Running the web platform

The page is fully static. Serve the `web/` folder with any static server, for example:

```
cd web
python -m http.server 8000
```

Then open http://localhost:8000. Outside claude.ai there are no accounts: everyone learns as a guest and progress is kept in the browser. The camera needs `localhost` or HTTPS (GitHub Pages works).

### Accounts and data with Firebase (free Spark plan)

With a `web/firebase-config.js` file, the page uses **Firebase Authentication** (email + password) and **Cloud Firestore** for accounts, learner progress, teacher recordings, trained models and the admin dashboard. Without that file it runs as a guest-only page.

1. Create a project at https://console.firebase.google.com (Google Analytics not needed).
2. Build → Authentication → Sign-in method → enable **Email/Password**.
3. Build → Firestore Database → Create database → location `asia-southeast1`, **Production mode**.
4. Firestore → Rules: paste the contents of [`firestore.rules`](firestore.rules) and Publish.
5. Project settings → Your apps → add a **Web** app, copy the config into `web/firebase-config.js` (start from `web/firebase-config.example.js`).
6. Open the site, register your own account, then in Firestore → `users` → your document, change `role` from `learner` to `admin`. From then on you can make teachers from the admin page.
7. Authentication → Settings → Authorized domains: add your GitHub Pages domain (for example `zeexin2005.github.io`).

Roles: **learner** (learn, practise, quiz, groups), **teacher** (add signs, record samples, train and publish the AI), **admin** (members and roles, learner progress timelines, AI model versions). The rules in `firestore.rules` enforce this on the server.

The same page also runs as a claude.ai artifact, where it uses the artifact's built-in `user` and `db` instead.

### Publish on GitHub Pages

Repository Settings → Pages → Source: **Deploy from a branch**, Branch: `main`, folder `/web` is not offered, so either move `web/` to `docs/` and pick `/docs`, or use a GitHub Actions static deploy of `web/`.

## How the AI works

1. MediaPipe Hand Landmarker finds 21 points on each hand.
2. Each hand is centred on the wrist and scaled to size 1, giving 63 numbers per hand; a left slot, a right slot and two presence flags make 128 features.
3. A small neural network (128 → 128 → 64 → signs) picks the sign. Test accuracy on the MyWSL2023 test folder: 97.9% (477 photos, 10 static signs, 5 signers).

The model judges hand shape and position in a single frame, not movement. It supports practice and does not replace a Deaf instructor.

## Credits and licences

- Sign data: **MyWSL2023, Malaysian Words Sign Language Dataset**, Rina Tasia Johari, Rizauddin Ramli, Zuliani Zulkoffli, Nizaroyani Saibani (Universiti Kebangsaan Malaysia). CC BY 4.0. https://doi.org/10.17632/cmpv6vj6vh.4
- `web/mp/`: **MediaPipe Tasks Vision 1.4.0** and the Hand Landmarker model, © Google, Apache License 2.0 (`hand_landmarker.json` is the `hand_landmarker.task` file stored as base64).
- `web/base.json` and `web/weights.json` are hand-point features and model weights derived from MyWSL2023; no photos are included.

## Terms

We say "Deaf" / "Pekak" / "聋人" and "the Deaf community". Please avoid "deaf-mute" / "bisu" / "聋哑": many Deaf people can speak, and BIM is a complete language.
