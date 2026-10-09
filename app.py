import os
import uuid
from flask import Flask, render_template, request, send_from_directory

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

PHOTO_DIR = os.path.abspath(os.environ.get("PHOTO_DIR", "./photos"))
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic"}

os.makedirs(PHOTO_DIR, exist_ok=True)

def list_photos():
  names = [
    n for n in os.listdir(PHOTO_DIR)
    if os.path.splitext(n)[1].lower() in ALLOWED_EXTENSIONS
  ]
  # Newest first, base on write time
  names.sort(key=lambda n: os.path.getmtime(os.path.join(PHOTO_DIR, n)), reverse=True)
  return names

@app.get("/")
def index():
  return render_template("gallery.html", photos=list_photos())

@app.get("/photos/<path:filename>")
def photo(filename):
  return send_from_directory(PHOTO_DIR, filename)

@app.get("/upload")
def upload_page():
  return render_template("upload.html")

@app.post("/upload")
def upload():
  f = request.files.get("photo")
  if f is None or f.filename == "":
    return "No file selected", 400

  ext = os.path.splitext(f.filename)[1].lower()
  if ext not in ALLOWED_EXTENSIONS:
    return f"File type {ext or '(none)'} not allowed", 400

  photo_id = uuid.uuid4().hex
  filename = photo_id + ext
  f.save(os.path.join(PHOTO_DIR, filename))
  return f"Saved {filename}"

if __name__ == "__main__":
  app.run(debug=True, port=5001)
