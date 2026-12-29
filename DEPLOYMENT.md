# Pro Contact Book — Public Cloud Deployment Guide

This guide walks you step by step through deploying **Pro Contact Book** online using:

- **GitHub** (to store the app code — *without* your personal `contacts.db` or secrets)
- **Neon** (or **Supabase**) for a free, **persistent PostgreSQL cloud database**
- **Streamlit Community Cloud** for free hosting and a public `https://...streamlit.app` URL

Nothing is published automatically. Follow these steps whenever you are ready.

---

## Step 1: Create a Free Persistent PostgreSQL Database

Choose either **Neon** (quickest) or **Supabase**. Both have free tiers and keep your data permanently even when the app sleeps or restarts.

### Option A: Neon (Recommended)
1. Go to [neon.tech](https://neon.tech) and sign up.
2. Click **Create Project**, name it `pro-contact-book`, choose the nearest region, and create it.
3. On your project dashboard, click **Connect** and copy the **Connection string** (it starts with `postgresql://...`).
4. Keep this URL private — you will paste it into Streamlit Secrets in Step 4.

### Option B: Supabase
1. Go to [supabase.com](https://supabase.com) and create a new project named `pro-contact-book`.
2. Open **Connect** (or **Project Settings → Database**) and copy the **Session Pooler** URI (recommended for IPv4 networks, starting with `postgresql://...`).
3. Replace `[YOUR-PASSWORD]` with the database password you set.

---

## Step 2: Generate Your Private Login Password Hash

Instead of storing your plain password in secrets, generate a secure PBKDF2-SHA256 hash on your computer:

```bash
python scripts/generate_password_hash.py
```

Enter a strong password (8+ characters) twice. Copy the printed line:

```toml
APP_PASSWORD_HASH = "pbkdf2_sha256$260000$..."
```

*(Never share this hash or your password publicly.)*

---

## Step 3: Push Only the Safe App Files to GitHub

Your `.gitignore` is already configured to **exclude**:
- `contacts.db` and all `*.db` / `*.sqlite*` files
- `.streamlit/secrets.toml` and `.env*`
- Unrelated local files (`c_programs/`, `*.pdf`, `*.mp4`, `*.exe`)

1. Create a new repository on [github.com](https://github.com) named `pro-contact-book` (choose **Private** if you want the code private too — Streamlit Community Cloud supports private repos!).
2. Initialize Git and verify **exactly** which files will be uploaded before committing:

```bash
git init
git status
```

Double-check that `contacts.db`, `.streamlit/secrets.toml`, `c_programs/`, PDF, and MP4 files do **NOT** appear under untracked/staged files.

3. Commit and push to GitHub:

```bash
git add .
git commit -m "Prepare Pro Contact Book for cloud deployment"
git branch -M main
git remote add origin https://github.com/<YOUR-USERNAME>/pro-contact-book.git
git push -u origin main
```

---

## Step 4: Deploy on Streamlit Community Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
2. Click **Create app** (or **New app**).
3. Select:
   - **Repository**: `<YOUR-USERNAME>/pro-contact-book`
   - **Branch**: `main`
   - **Main file path**: `app.py`
4. Click **Advanced settings**:
   - **Python version**: select **3.12** (recommended)
   - Under **Secrets**, paste your real values:

```toml
DATABASE_URL = "postgresql://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require"
APP_USERNAME = "your-chosen-username"
APP_PASSWORD_HASH = "pbkdf2_sha256$260000$PASTE_YOUR_HASH_HERE"
```

5. Click **Save** and then **Deploy!**

---

## Step 5: Open Your Public URL & Verify

After ~1–2 minutes, Streamlit Community Cloud will give you your public URL:

```text
https://<your-app-name>.streamlit.app
```

Verify everything works:
1. Open the URL — you should see the blue-and-white **Pro Contact Book** login screen (no contacts are visible before signing in).
2. Sign in with your `APP_USERNAME` and password.
3. Add a contact, refresh the page, or reboot the app from the Streamlit dashboard — your contact will still be there because it is stored in PostgreSQL.
4. *(Optional)* Click **Load Sample Contacts** in the sidebar only if you want demo contacts added.

---

## Local Testing Before Deploying

If you want to test the cloud login and PostgreSQL connection locally first:

1. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.
2. Fill in your real `DATABASE_URL`, `APP_USERNAME`, and `APP_PASSWORD_HASH`.
3. Install dependencies and start the app:

```bash
pip install -r requirements.txt
streamlit run app.py
```

`.streamlit/secrets.toml` is ignored by Git and will never be uploaded.

---

## Troubleshooting

- **"Login Setup Required" screen**: `APP_USERNAME` or `APP_PASSWORD_HASH` is missing in Secrets.
- **"Cloud database connection required" screen**: `DATABASE_URL` is missing or doesn't start with `postgresql://`.
- **Connection timeout on Supabase**: Make sure you copied the **Session Pooler** URI (IPv4-compatible), not the Direct IPv6-only host.
- **Forgot password**: Re-run `python scripts/generate_password_hash.py` and update `APP_PASSWORD_HASH` in **App Settings → Secrets**, then reboot the app.
