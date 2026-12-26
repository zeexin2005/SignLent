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

### Host on Firebase Hosting (free)

On Firebase the page loads MediaPipe from public CDNs (jsDelivr and Google's model storage), so the hosting bandwidth stays small.

1. Install Node.js, then `npm install -g firebase-tools`.
2. `firebase login`
3. Put your project id in `.firebaserc` and your web config in `web/firebase-config.js`.
4. From the repository folder: `firebase deploy --only hosting,firestore:rules`

The site is then at `https://YOUR-PROJECT-ID.web.app`.

### Or host on GitHub Pages (free)

The workflow in `.github/workflows/pages.yml` publishes the `web/` folder on every push to `main`. One-time setup: repository **Settings → Pages → Build and deployment → Source: GitHub Actions**. The site is then at https://zeexin2005.github.io/SignLent/
