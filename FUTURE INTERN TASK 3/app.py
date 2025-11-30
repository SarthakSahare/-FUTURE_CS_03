from __future__ import annotations

import mimetypes
import os
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

try:  # Optional, but keeps parity with dotenv usage expectations.
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - package optional at runtime
    load_dotenv = lambda *_args, **_kwargs: None  # type: ignore

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
PROTECTED_DIR = BASE_DIR / "protected_files"
KEY_DIR = BASE_DIR / "keys"
ENCRYPTION_KEY_FILE = KEY_DIR / "encryption.key"
SECRET_KEY_FILE = KEY_DIR / "flask_secret.key"
ALLOWED_EXTENSIONS = {
    "txt",
    "pdf",
    "doc",
    "docx",
    "png",
    "jpg",
    "jpeg",
    "gif",
    "zip",
    "csv",
}


def ensure_directories() -> None:
    """Make sure storage directories exist before the app handles requests."""
    PROTECTED_DIR.mkdir(parents=True, exist_ok=True)
    KEY_DIR.mkdir(parents=True, exist_ok=True)


def load_or_create_secret_key() -> str:
    if SECRET_KEY_FILE.exists():
        return SECRET_KEY_FILE.read_text().strip()
    secret = os.urandom(32).hex()
    SECRET_KEY_FILE.write_text(secret)
    return secret


def load_or_create_encryption_key() -> bytes:
    if ENCRYPTION_KEY_FILE.exists():
        return ENCRYPTION_KEY_FILE.read_bytes()
    key = os.urandom(32)
    ENCRYPTION_KEY_FILE.write_bytes(key)
    return key


ensure_directories()
SECRET_KEY = load_or_create_secret_key()
ENCRYPTION_KEY = load_or_create_encryption_key()

app = Flask("Secure File Portal – Flask Application")
app.secret_key = SECRET_KEY
app.config.update(
    MAX_CONTENT_LENGTH=16 * 1024 * 1024,  # 16 MB
    UPLOAD_FOLDER=str(PROTECTED_DIR),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

login_manager = LoginManager(app)
login_manager.login_view = "login"


class User(UserMixin):
    def __init__(self, user_id: str, username: str, password_hash: str) -> None:
        self.id = user_id
        self.username = username
        self.password_hash = password_hash

    def verify_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


def seed_users() -> Dict[str, User]:
    return {
        "admin": User(
            user_id="1",
            username="admin",
            password_hash=generate_password_hash("admin123"),
        ),
        "user1": User(
            user_id="2",
            username="user1",
            password_hash=generate_password_hash("password123"),
        ),
    }


USERS_BY_USERNAME = seed_users()
USERS_BY_ID = {user.id: user for user in USERS_BY_USERNAME.values()}


@login_manager.user_loader
def load_user(user_id: str) -> Optional[User]:
    return USERS_BY_ID.get(user_id)


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def encrypt_bytes(data: bytes) -> bytes:
    iv = os.urandom(16)
    cipher = AES.new(ENCRYPTION_KEY, AES.MODE_CBC, iv=iv)
    ciphertext = cipher.encrypt(pad(data, AES.block_size))
    return iv + ciphertext


def decrypt_bytes(blob: bytes) -> bytes:
    if len(blob) <= 16:
        raise ValueError("Encrypted data is too short.")
    iv = blob[:16]
    ciphertext = blob[16:]
    cipher = AES.new(ENCRYPTION_KEY, AES.MODE_CBC, iv=iv)
    return unpad(cipher.decrypt(ciphertext), AES.block_size)


def list_encrypted_files() -> List[Dict[str, str]]:
    files: List[Dict[str, str]] = []
    for enc_file in sorted(PROTECTED_DIR.glob("*.enc")):
        stats = enc_file.stat()
        files.append(
            {
                "stored_name": enc_file.name,
                "original_name": enc_file.stem,
                "size": human_readable_size(stats.st_size),
                "modified": datetime.fromtimestamp(stats.st_mtime).strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
            }
        )
    return files


def human_readable_size(num_bytes: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if num_bytes < 1024.0:
            return f"{num_bytes:3.1f} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.1f} TB"


def sanitize_encrypted_filename(filename: str) -> str:
    safe_name = secure_filename(filename)
    if not safe_name.endswith(".enc"):
        raise ValueError("Invalid encrypted file extension.")
    return safe_name


@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = USERS_BY_USERNAME.get(username)
        if user and user.verify_password(password):
            login_user(user)
            flash("Login successful.", "success")
            next_url = request.args.get("next")
            return redirect(next_url or url_for("dashboard"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard", methods=["GET"])
@login_required
def dashboard():
    files = list_encrypted_files()
    return render_template(
        "dashboard.html",
        files=files,
        allowed_extensions=", ".join(sorted(ALLOWED_EXTENSIONS)),
    )


@app.route("/upload", methods=["POST"])
@login_required
def upload():
    uploaded_file = request.files.get("file")
    if not uploaded_file or uploaded_file.filename == "":
        flash("No file selected.", "warning")
        return redirect(url_for("dashboard"))

    sanitized_name = secure_filename(uploaded_file.filename)
    if not sanitized_name:
        flash("Invalid filename.", "danger")
        return redirect(url_for("dashboard"))
    if not allowed_file(sanitized_name):
        flash("File type is not allowed.", "danger")
        return redirect(url_for("dashboard"))

    file_bytes = uploaded_file.read()
    if not file_bytes:
        flash("File is empty.", "warning")
        return redirect(url_for("dashboard"))

    encrypted_blob = encrypt_bytes(file_bytes)
    destination = PROTECTED_DIR / f"{sanitized_name}.enc"
    destination.write_bytes(encrypted_blob)
    flash(f"{sanitized_name} encrypted and stored securely.", "success")
    return redirect(url_for("dashboard"))


@app.route("/download/<path:filename>", methods=["GET"])
@login_required
def download(filename: str):
    try:
        safe_name = sanitize_encrypted_filename(filename)
    except ValueError:
        abort(400, description="Invalid filename.")

    file_path = PROTECTED_DIR / safe_name
    if not file_path.exists():
        flash("Requested file not found.", "danger")
        return redirect(url_for("dashboard"))

    encrypted_data = file_path.read_bytes()
    try:
        decrypted = decrypt_bytes(encrypted_data)
    except ValueError:
        flash("Failed to decrypt file. It may be corrupted.", "danger")
        return redirect(url_for("dashboard"))

    original_name = Path(safe_name).stem
    mime_type = mimetypes.guess_type(original_name)[0] or "application/octet-stream"
    return send_file(
        BytesIO(decrypted),
        mimetype=mime_type,
        as_attachment=True,
        download_name=original_name,
    )


@app.errorhandler(413)
def request_entity_too_large(_error):
    flash("File exceeds the 16 MB limit.", "danger")
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)

