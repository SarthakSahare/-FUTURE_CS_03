# Walkthrough Video Script

**Title Card (5s)**
- “Secure File Portal – Flask Application”
- Subtitle: “AES-256 encrypted storage with authentication”

**Scene 1 – Intro (0:05-0:25)**
- Narration: “Welcome! In this short demo we’ll tour the Secure File Portal, a Flask 3.0 reference implementation for encrypted file storage.”
- Show login screen while highlighting background gradient and branding.

**Scene 2 – Login (0:25-0:45)**
- Narration: “Authentication uses Flask-Login with bcrypt-hashed users. We’ll sign in as `admin`.”
- Enter `admin / admin123`, click “Login”.
- Narration: “Sessions use HTTP-only cookies and redirect straight to the dashboard.”

**Scene 3 – Dashboard Overview (0:45-1:05)**
- Pan through upload card and encrypted files table.
- Narration: “The dashboard combines an upload-and-encrypt form with an inventory of stored ciphertext. Flash alerts surface any errors instantly.”

**Scene 4 – Upload & Encrypt (1:05-1:35)**
- Choose a sample file (e.g., `confidential.pdf`).
- Click “Encrypt & Store”.
- Narration: “Uploads are capped at 16 MB, sanitized with Werkzeug, and encrypted using AES-256 CBC with a unique IV for every file. Encrypted artifacts land in `protected_files/` as `.enc` files.”
- Show success flash message and refreshed table row.

**Scene 5 – Download & Decrypt (1:35-1:55)**
- Click the Download button for the new entry.
- Narration: “Downloads validate filenames, split out the IV, decrypt server-side, and stream the original file back with the correct MIME type.”
- Briefly open the downloaded file to confirm integrity.

**Scene 6 – Security Callouts (1:55-2:15)**
- Overlay bullet list: “Randomized secret key”, “Dedicated key directory”, “Path traversal defense”, “Production tips in docs”.
- Narration: “Review `README.md` and `SECURITY_OVERVIEW.md` for deployment guidance, CSRF/HTTPS requirements, rate limiting, and key rotation strategies.”

**Scene 7 – Logout & Outro (2:15-2:30)**
- Click Logout.
- Narration: “Logging out tears down the session, protecting encrypted data from unauthorized access. Thanks for watching—grab the code, customize the auth backend, and deploy behind HTTPS for production.”

