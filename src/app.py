import os
import sqlite3
import uuid
from datetime import datetime

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

from flask import Flask, flash, redirect, render_template, request, session, url_for
from PIL import Image
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

import numpy as np

try:
    import tensorflow as tf
except ImportError:
    tf = None


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "users_predictions.db")
MODEL_DIR = os.path.join(BASE_DIR, "models")
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
AVATAR_DIR = os.path.join(BASE_DIR, "static", "avatars")
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
app.config["UPLOAD_FOLDER"] = UPLOAD_DIR
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024


@app.after_request
def prevent_page_cache(response):
    if request.path in ("/", "/login", "/register") or request.path.startswith("/profile"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(AVATAR_DIR, exist_ok=True)

MODEL_FILES = {
    "Custom CNN": os.path.join(MODEL_DIR, "best_custom_cnn.h5"),
    "ResNet50": os.path.join(MODEL_DIR, "best_resnet50.h5"),
}
loaded_models = {}


def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with get_db() as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
            """
        )
        user_columns = {
            row["name"]
            for row in db.execute("PRAGMA table_info(users)").fetchall()
        }
        if "full_name" not in user_columns:
            db.execute("ALTER TABLE users ADD COLUMN full_name TEXT NOT NULL DEFAULT ''")
        if "email" not in user_columns:
            db.execute("ALTER TABLE users ADD COLUMN email TEXT NOT NULL DEFAULT ''")
        if "avatar_filename" not in user_columns:
            db.execute("ALTER TABLE users ADD COLUMN avatar_filename TEXT NOT NULL DEFAULT ''")
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                model_name TEXT NOT NULL,
                label TEXT NOT NULL,
                probability REAL NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )


def load_models():
    if tf is None:
        app.logger.warning("TensorFlow is not installed; prediction is unavailable.")
        return

    for model_name, model_path in MODEL_FILES.items():
        if os.path.isfile(model_path):
            try:
                loaded_models[model_name] = tf.keras.models.load_model(
                    model_path, compile=False
                )
                try:
                    tf.config.threading.set_intra_op_parallelism_threads(
                        max(1, min(4, os.cpu_count() or 1))
                    )
                    tf.config.threading.set_inter_op_parallelism_threads(1)
                except Exception:
                    pass
                loaded_models[model_name].predict(
                    np.zeros((1, 224, 224, 3), dtype=np.float32),
                    verbose=0,
                )
                app.logger.info("Loaded model: %s", model_name)
            except Exception as exc:
                app.logger.error("Could not load %s: %s", model_name, exc)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def preprocess_image(image_path):
    with Image.open(image_path) as image:
        image = image.convert("RGB")
        image = image.resize((224, 224))
        array = np.asarray(image, dtype=np.float32) / 255.0
    return np.expand_dims(array, axis=0)


def predict(model_name, image_path):
    model = loaded_models.get(model_name)
    if model is None:
        raise RuntimeError("Mô hình chưa được nạp. Kiểm tra thư mục models/")

    image = preprocess_image(image_path)
    prediction = model.predict(image, verbose=0)
    probability = float(np.asarray(prediction).reshape(-1)[0])
    probability = min(max(probability, 0.0), 1.0)

    if probability >= 0.5:
        label = "PNEUMONIA (1)"
        confidence = probability * 100
    else:
        label = "NORMAL (0)"
        confidence = (1 - probability) * 100

    return label, confidence, probability


@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not full_name or not email or not username or not password:
            flash("Vui lòng nhập đầy đủ họ tên, email, tài khoản và mật khẩu.", "danger")
        elif len(full_name) < 2:
            flash("Vui lòng nhập họ tên hợp lệ.", "danger")
        elif "@" not in email or "." not in email:
            flash("Email không hợp lệ.", "danger")
        elif len(username) < 3:
            flash("Tên đăng nhập phải có ít nhất 3 ký tự.", "danger")
        elif len(password) < 6:
            flash("Mật khẩu phải có ít nhất 6 ký tự.", "danger")
        else:
            with get_db() as db:
                exists = db.execute(
                    "SELECT id FROM users WHERE username = ? OR email = ?",
                    (username, email),
                ).fetchone()
                if exists:
                    flash("Tên đăng nhập hoặc email đã được sử dụng.", "danger")
                else:
                    db.execute(
                        """
                        INSERT INTO users (full_name, email, username, password_hash)
                        VALUES (?, ?, ?, ?)
                        """,
                        (full_name, email, username, generate_password_hash(password)),
                    )
                    flash("Đăng ký thành công. Hãy đăng nhập.", "success")
                    return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        with get_db() as db:
            user = db.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["full_name"] = user["full_name"] or user["username"]
            return redirect(url_for("index"))

        flash("Tên đăng nhập hoặc mật khẩu không chính xác.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Bạn đã đăng xuất.", "success")
    return redirect(url_for("login"))


@app.route("/profile", methods=["POST"])
def update_profile():
    if "user_id" not in session:
        return redirect(url_for("login"))

    current_password = request.form.get("current_password", "")
    new_password = request.form.get("new_password", "")
    confirm_password = request.form.get("confirm_password", "")
    avatar = request.files.get("avatar")

    with get_db() as db:
        user = db.execute(
            "SELECT * FROM users WHERE id = ?", (session["user_id"],)
        ).fetchone()

        avatar_filename = user["avatar_filename"] or ""
        if avatar and avatar.filename:
            if not allowed_file(avatar.filename):
                flash("Ảnh đại diện chỉ hỗ trợ JPG, JPEG hoặc PNG.", "danger")
                return redirect(url_for("index"))
            try:
                with Image.open(avatar.stream) as image:
                    image.verify()
                avatar.stream.seek(0)
                with Image.open(avatar.stream) as image:
                    image = image.convert("RGB")
                    image.thumbnail((512, 512), Image.Resampling.LANCZOS)
                    avatar_filename = f"{uuid.uuid4().hex}_{secure_filename(avatar.filename)}"
                    image.save(os.path.join(AVATAR_DIR, avatar_filename), quality=90)
            except Exception:
                flash("Tệp ảnh đại diện không hợp lệ.", "danger")
                return redirect(url_for("index"))

            if user["avatar_filename"]:
                old_avatar = os.path.join(AVATAR_DIR, user["avatar_filename"])
                if os.path.isfile(old_avatar):
                    os.remove(old_avatar)

        password_hash = user["password_hash"]
        if current_password or new_password or confirm_password:
            if not check_password_hash(user["password_hash"], current_password):
                flash("Mật khẩu hiện tại không chính xác.", "danger")
                return redirect(url_for("index"))
            if len(new_password) < 6:
                flash("Mật khẩu mới phải có ít nhất 6 ký tự.", "danger")
                return redirect(url_for("index"))
            if new_password != confirm_password:
                flash("Xác nhận mật khẩu mới không khớp.", "danger")
                return redirect(url_for("index"))
            password_hash = generate_password_hash(new_password)

        db.execute(
            """
            UPDATE users
            SET avatar_filename = ?, password_hash = ?
            WHERE id = ?
            """,
            (avatar_filename, password_hash, session["user_id"]),
        )

    flash("Đã cập nhật thông tin tài khoản.", "success")
    return redirect(url_for("index"))


@app.route("/predictions/delete", methods=["POST"])
def delete_predictions():
    if "user_id" not in session:
        return redirect(url_for("login"))

    prediction_ids = request.form.getlist("prediction_ids")
    if not prediction_ids:
        flash("Hãy chọn ít nhất một lần dự đoán để xóa.", "danger")
        return redirect(url_for("index"))

    safe_ids = []
    for prediction_id in prediction_ids:
        try:
            safe_ids.append(int(prediction_id))
        except (TypeError, ValueError):
            continue

    if not safe_ids:
        flash("Không có dữ liệu hợp lệ để xóa.", "danger")
        return redirect(url_for("index"))

    placeholders = ",".join("?" for _ in safe_ids)
    with get_db() as db:
        rows = db.execute(
            f"""
            SELECT filename
            FROM predictions
            WHERE user_id = ? AND id IN ({placeholders})
            """,
            (session["user_id"], *safe_ids),
        ).fetchall()
        db.execute(
            f"""
            DELETE FROM predictions
            WHERE user_id = ? AND id IN ({placeholders})
            """,
            (session["user_id"], *safe_ids),
        )

    for row in rows:
        image_path = os.path.join(app.config["UPLOAD_FOLDER"], row["filename"])
        if os.path.isfile(image_path):
            os.remove(image_path)

    flash(f"Đã xóa {len(rows)} lần dự đoán đã chọn.", "success")
    return redirect(url_for("index"))


@app.route("/", methods=["GET", "POST"])
def index():
    if "user_id" not in session:
        return redirect(url_for("login"))

    result = None

    if request.method == "POST":
        model_name = request.form.get("model_name")
        image = request.files.get("image")

        if model_name not in MODEL_FILES:
            flash("Vui lòng chọn mô hình hợp lệ.", "danger")
        elif not image or image.filename == "":
            flash("Vui lòng chọn một ảnh X-quang.", "danger")
        elif not allowed_file(image.filename):
            flash("Chỉ hỗ trợ ảnh có định dạng JPG, JPEG hoặc PNG.", "danger")
        else:
            original_name = secure_filename(image.filename)
            filename = f"{uuid.uuid4().hex}_{original_name}"
            image_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            image.save(image_path)

            try:
                label, confidence, probability = predict(model_name, image_path)
                created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                with get_db() as db:
                    db.execute(
                        """
                        INSERT INTO predictions
                            (user_id, filename, model_name, label, probability, created_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            session["user_id"],
                            filename,
                            model_name,
                            label,
                            probability,
                            created_at,
                        ),
                    )
                result = {
                    "label": label,
                    "confidence": confidence,
                    "probability": probability,
                    "model_name": model_name,
                    "filename": filename,
                }
            except Exception as exc:
                app.logger.error("Prediction failed: %s", exc)
                flash(str(exc), "danger")
                if os.path.isfile(image_path):
                    os.remove(image_path)

    with get_db() as db:
        user = db.execute(
            "SELECT full_name, email, avatar_filename FROM users WHERE id = ?",
            (session["user_id"],),
        ).fetchone()
        predictions = db.execute(
            """
            SELECT id, filename, model_name, label, probability, created_at
            FROM predictions
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 10
            """,
            (session["user_id"],),
        ).fetchall()

    return render_template(
        "index.html",
        username=session["username"],
        full_name=session.get("full_name") or session["username"],
        result=result,
        predictions=predictions,
        loaded_models=loaded_models,
        model_files=MODEL_FILES,
        profile=user,
    )


init_db()
load_models()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
