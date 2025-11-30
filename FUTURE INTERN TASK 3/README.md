# Secure File Portal – Flask Application

![Python Version](https://img.shields.io/badge/python-3.10%2B-blue)
![Flask](https://img.shields.io/badge/flask-3.0-green)
![Security](https://img.shields.io/badge/encryption-AES--256-critical)

## Features

- AES-256 CBC encryption with per-file IVs and PKCS7 padding.
- Flask-Login authentication with bcrypt-hashed seed users.
- Sanitized uploads capped at 16 MB stored as `.enc` artifacts.
- Secure download flow that decrypts on demand with MIME detection.
- Hardened defaults: randomized secret key, dedicated key directory, HTTP-only cookies.
- UX-ready Bootstrap layout, flash messaging, and responsive dashboard.

## Quick Start

1. **Install dependencies**
   ```bash
   python -m venv .venv
   .\.venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. **Run the server**
   ```bash
   flask --app app run --host 0.0.0.0 --port 5000
   ```
   Flask debug must remain **disabled** in production.
3. **Login**
   - `admin / admin123`
   - `user1 / password123`
   > Change or remove these seed credentials immediately outside of testing.

## Project Structure

```
app.py
protected_files/
keys/
requirements.txt
README.md
SECURITY_OVERVIEW.md
WALKTHROUGH_VIDEO_SCRIPT.md
LICENSE
templates/
└── base.html, login.html, dashboard.html
static/
├── css/style.css
└── js/main.js
```

## Encryption Overview

- A single 32-byte master key lives in `keys/encryption.key` (auto-created and persisted).
- Upload bytes are encrypted with AES-256 CBC using a random 16-byte IV and PKCS7 padding.
- The IV is prepended to the ciphertext and stored as `<sanitized_filename>.enc`.
- During download, the server validates the filename, splits IV/ciphertext, decrypts, and streams the file with its original name and MIME type.

## Manual Testing Checklist

- [ ] Login succeeds with default accounts and fails with invalid creds.
- [ ] Uploading a supported file <16 MB stores a `.enc` artifact under `protected_files/`.
- [ ] Attempting to upload blocked extensions or oversized files surfaces descriptive flash errors.
- [ ] Downloaded files match the original checksum/contents after decryption.
- [ ] Session logout invalidates dashboard access.
- [ ] Direct access to `/dashboard`, `/upload`, `/download/...` redirects to login when not authenticated.

## Production Recommendations

- Run behind HTTPS with a reverse proxy that enforces TLS 1.2+.
- Enable CSRF protection (Flask-WTF or custom tokens) for form submissions.
- Add rate limiting (e.g., Flask-Limiter) and centralized logging.
- Rotate the master encryption key via envelope techniques; re-encrypt existing blobs.
- Integrate MFA/SSO and move users to a proper identity store.
- Store secrets (Flask secret key, AES key) in a managed secret vault, not on disk.
- Monitor file integrity and implement automated backup/restore for encrypted artifacts.

## Default Credential Warning

The seed accounts exist for demonstration only. Replace the bcrypt hashes with your own user creation workflow before any real deployment.

