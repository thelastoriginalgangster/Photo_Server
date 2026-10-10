import os
import uuid
from flask import Flask, render_template, request, redirect, url_for, send_from_directory, flash
from PIL import Image, ImageOps

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass  # HEIC uploads will be rejected without pillow-heif

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100 MB per submission
# flash() needs a secret key. Set a real one on the server.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

PHOTO_DIR = os.path.abspath(os.environ.get("PHOTO_DIR", "./photos"))
THUMB_DIR = os.path.abspath(os.environ.get("THUMB_DIR", "./thumbs"))
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic"}
THUMB_SIZE = (400, 400)

os.makedirs(PHOTO_DIR, exist_ok=True)
os.makedirs(THUMB_DIR, exist_ok=True)

def list_photos():
    names = [
        n for n in os.listdir(PHOTO_DIR)
        if os.path.splitext(n)[1].lower() in ALLOWED_EXTENSIONS
    ]
    # Newest first, based on write time
    names.sort(key=lambda n: os.path.getmtime(os.path.join(PHOTO_DIR, n)), reverse=True)
    return names

def thumb_name(filename):
    # Every thumbnail is a JPEG, named after the original's ID
    return os.path.splitext(filename)[0] + ".jpg"

def make_thumbnail(filename):
    src = os.path.join(PHOTO_DIR, filename)
    dst = os.path.join(THUMB_DIR, thumb_name(filename))
    with Image.open(src) as img:
        # Applies the phone's rotation flag so portrait photos aren't sideways
        img = ImageOps.exif_transpose(img).convert("RGB")
        img.thumbnail(THUMB_SIZE)
        img.save(dst, "JPEG", quality=85)

def fill_missing_thumbnails():
    for name in list_photos():
        if not os.path.exists(os.path.join(THUMB_DIR, thumb_name(name))):
            try:
                make_thumbnail(name)
            except Exception as e:
                # Printed, not flashed: flash() needs a web request
                print(f"Could not make thumbnail for {name}: {e}")

app.jinja_env.globals["thumb_name"] = thumb_name


@app.get("/")
def index():
    fill_missing_thumbnails()
    return render_template("gallery.html", photos=list_photos())

@app.get("/photos/<path:filename>")
def photo(filename):
    return send_from_directory(PHOTO_DIR, filename)

@app.get("/thumbs/<path:filename>")
def thumb(filename):
    # If the thumbnail is missing, create it from the original first
    base = os.path.splitext(filename)[0]
    if not os.path.exists(os.path.join(THUMB_DIR, filename)):
        for ext in ALLOWED_EXTENSIONS:
            if os.path.exists(os.path.join(PHOTO_DIR, base + ext)):
                make_thumbnail(base + ext)
                break
    return send_from_directory(THUMB_DIR, filename)

@app.get("/upload")
def upload_page():
    return render_template("upload.html")

@app.post("/upload")
def upload():
    saved = 0

    for f in request.files.getlist("photo"):
        if f.filename == "":
            continue

        original = f.filename
        ext = os.path.splitext(original)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            flash(f"{original}: unsupported file type, not saved.", "error")
            continue

        full_id = uuid.uuid4().hex + ext
        path = os.path.join(PHOTO_DIR, full_id)
        f.save(path)

        try:
            make_thumbnail(full_id)
        except Exception as e:
            # Remove the original so photos/ never holds a file the gallery can't show
            os.remove(path)
            flash(f"{original}: could not make a thumbnail ({e}). Not saved.", "error")
            continue

        saved += 1

    if saved:
        flash(f"Saved {saved} photo(s).", "success")

    return redirect(url_for("upload_page"))

if __name__ == "__main__":
    fill_missing_thumbnails()
    app.run(debug=True, port=5001)
