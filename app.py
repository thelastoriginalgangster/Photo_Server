import os
import uuid
from flask import Flask, render_template, request

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

PHOTO_DIR = os.environ.get("PHOTO_DIR", "./photos")
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic"}

os.makedirs(PHOTO_DIR, exist_ok=True)

@app.get("/")
def index():
  return "<h1>Photos</h1>"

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
