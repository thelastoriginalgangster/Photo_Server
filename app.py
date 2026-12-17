import os
import shutil
import uuid
import sqlite3
from flask import abort, Flask, render_template, request, redirect,session, url_for, send_from_directory, flash, get_flashed_messages, jsonify
from PIL import Image, ImageOps
import bcrypt as bc

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass  # HEIC uploads will be rejected without pillow-heif

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024 * 1024  # 1 GB per submission
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# flash() needs a secret key. Set a real one on the server.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")
FAILED_DIR = os.path.abspath(os.environ.get("FAILED_DIR", "./data/failed_uploads"))
DB_PATH = os.path.abspath(os.environ.get("DB_PATH", "./data/app.db"))
PHOTO_DIR = os.path.abspath(os.environ.get("PHOTO_DIR", "./data/photos"))
UPLOAD_DIR = os.path.abspath(os.environ.get("UPLOAD_DIR", "./data/uploads"))
THUMB_DIR = os.path.abspath(os.environ.get("THUMB_DIR", "./data/thumbs"))
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic"}
THUMB_SIZE = (400, 400)
APP_PASSWORD_HASH = os.environ.get("APP_PASSWORD_HASH")
PUB_ENDPOINTS = {"login", "account_page", "user_create", "static"}

if not APP_PASSWORD_HASH:
    print("hash not found for password, no one can log in.")


os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
os.makedirs(PHOTO_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(THUMB_DIR, exist_ok=True)
os.makedirs(FAILED_DIR, exist_ok=True)

def list_photos():
    return [
        n for n in os.listdir(PHOTO_DIR)
        if os.path.splitext(n)[1].lower() in ALLOWED_EXTENSIONS
        ]

def list_photos_for_user():
    user = session.get("user_id")
    conn = get_db()
    rows = conn.execute("SELECT id FROM photos WHERE uploaded_by = ? OR uploaded_by = 'global'", (user,)).fetchall()
    allowed_ids = {r[0] for r in rows}
    names = [
        n for n in os.listdir(PHOTO_DIR)
        if (parts := os.path.splitext(n))[1].lower() in ALLOWED_EXTENSIONS and parts[0] in allowed_ids   
        ]
    # Newest first, based on write time
    names.sort(key=lambda n: os.path.getmtime(os.path.join(PHOTO_DIR, n)), reverse=True)
    conn.close()
    return names
def list_albums():
    conn = get_db()
    user = session.get("user_id")
    rows = conn.execute("SELECT id, name FROM albums WHERE owner = ? ORDER BY name", (user,)).fetchall()
    conn.close()
    return rows

def get_or_create_album(album_name, user):
    conn = get_db()
    row = conn.execute("SELECT id FROM albums WHERE name = ? AND owner = ?", (album_name, user)).fetchone()
    if row is not None:
        conn.close()
        return row["id"]

    cur = conn.execute("INSERT INTO albums (name, owner) VALUES (?, ?)", (album_name, user))
    conn.commit()
    conn.close()
    return cur.lastrowid

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def add_photo_id_to_db(photo_id, hex_id, ext, user):
    conn = get_db()
    conn.execute("INSERT OR IGNORE INTO photos (id, id_og, ext, uploaded_by) VALUES (?, ?, ?, ?)", 
                 (hex_id, photo_id, ext, user),
                 )
    conn.commit()
    conn.close()

def sync_photos_to_db():
    conn = get_db()
    for name in list_photos():
        photo_id, ext = os.path.splitext(name)
        conn.execute(
            "INSERT OR IGNORE INTO photos (id, id_og, ext, uploaded_by) VALUES (?, ?, ?, ?)",
            (photo_id, photo_id, ext, 'global')
        )
    conn.commit()
    conn.close()


def find_original(photo_id):
    conn = get_db()
    row = conn.execute("SELECT ext FROM photos WHERE id = ?", (photo_id,)).fetchone()
    conn.close()
    if row is None:
        return None
    return photo_id + row["ext"]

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
@app.before_request
def require_login():
    #login page and static files must stay public
    if request.endpoint in PUB_ENDPOINTS:
        return None
    if not session.get("logged_in"):
        return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = request.form.get("user", "")
        password = request.form.get("password", "")
        
        conn = get_db()
        row = conn.execute("SELECT user_name, user_id, user_pass FROM user_ids WHERE user_name = ?", (user,)).fetchone()

        if row is not None:
            db_user, db_id, db_pass = row
        else:
            db_user, db_id, db_pass = None, None, None

        if db_user is None:
            flash("No user with that name. Try again.", "error")
            return render_template("login.html")
        
        pass_atp = password.encode("utf-8")
        
        if bc.checkpw(pass_atp, db_pass) is True: 
            session.clear()
            session["logged_in"] = True
            session["user_id"] = db_id
            session["user_name"] = db_user
            return redirect(url_for("index"))
        flash("wrong password. try again.", "error")
        conn.close()
    return render_template("login.html")

@app.get("/create_account")
def account_page():
    return render_template("create_acc.html")


@app.post("/create_acc")
def user_create():
    user = request.form.get("user", "").strip()
    passw = request.form.get("pass", "")
    passw_check = request.form.get("pass_2", "")
    if passw != passw_check:
        flash("Passwords did not match. Try again.", "error")
        return redirect(url_for("account_page"))
    
    conn = get_db()
    db_user = conn.execute("SELECT user_name FROM user_ids WHERE user_name = ?", (user,)).fetchone()
    if db_user is not None:
        flash("User already exists. Login to continue.", "error")
        return redirect(url_for("account_page"))

    
    encp = passw.encode("utf-8")
    salt = bc.gensalt()
    hash_encp = bc.hashpw(encp, salt)
    conn.execute("INSERT OR IGNORE INTO user_ids (user_name, user_pass) VALUES (?, ?)", (user, hash_encp))
    conn.commit()
    conn.close()
    flash("New account made!", "success")
    return redirect(url_for("login"))

@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.get("/")
def index():
    fill_missing_thumbnails()
    sync_photos_to_db()
    return render_template("gallery.html", photos=list_photos_for_user(), user_id=session["user_name"])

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
    user = session.get("user_id")

    for f in request.files.getlist("photo"):
        if f.filename == "":
            continue

        original = f.filename
        base, ext = os.path.splitext(original)
        ext = ext.lower()
        if ext not in ALLOWED_EXTENSIONS:
            flash(f"{original}: unsupported file type, not saved.", "error")
            continue

        hex_id = uuid.uuid4().hex
        disk_name = hex_id + ext
        path = os.path.join(PHOTO_DIR, disk_name)
        f.save(path)
        
        
        try:
            make_thumbnail(disk_name)
        except Exception as e:
            # Remove the original so photos/ never holds a file the gallery can't show
            os.remove(path)
            flash(f"{original}: could not make a thumbnail ({e}). Not saved.", "error")
            continue

        add_photo_id_to_db(base, hex_id, ext, user)
        saved += 1

    if saved:
        flash(f"Saved {saved} photo(s).", "success")
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        flashed = get_flashed_messages(with_categories=True)
        messages = [{"category": cat, "message": msg} for cat, msg in flashed]
        return jsonify({"messages": messages})
    return redirect(url_for("upload_page"))

@app.post("/upload/from-folder")
def upload_from_folder():
    saved = 0
    rejected = []
    user = session.get("user_id")
    
    for root, dirs, files in os.walk(UPLOAD_DIR):
        dirs[:] = [d for d in sorted(dirs) if not d.startswith(".")]
        album_name = None if root == UPLOAD_DIR else os.path.basename(root)

        for name in sorted(files):
            if name.startswith("."):
                continue

            src = os.path.join(root, name)
            if not os.path.isfile(src):
                continue
            
            base, ext = os.path.splitext(name)
            ext = ext.lower()

            if ext not in ALLOWED_EXTENSIONS:
                shutil.move(src, os.path.join(FAILED_DIR, name))
                rejected.append(f"{name} : unsupported file type")
                continue
            hex_id = uuid.uuid4().hex
            disk_name = hex_id + ext

            dst = os.path.join(PHOTO_DIR, disk_name)
            #copy2 keeps OG mod time rather than copy time
            shutil.copy2(src, dst)

            try:
                make_thumbnail(disk_name)
            except:
                os.remove(dst)
                shutil.move(src, os.path.join(FAILED_DIR, name))
                rejected.append(f"{name}: could not make thumbnail")
                continue
            add_photo_id_to_db(base, hex_id, ext, user)

            if album_name:
                conn = get_db()
                try:
                    album_id = get_or_create_album(album_name, user)
                    conn.execute(
                        "INSERT OR IGNORE INTO album_photos (album_id, photo_id) VALUES (?, ?)",
                        (album_id, hex_id)
                    )
                    conn.commit()
                finally:
                    conn.close()

            saved += 1
            os.remove(src)

    for root, dirs, files in os.walk(UPLOAD_DIR, topdown=False):
        if root == UPLOAD_DIR:
            continue
        if not os.listdir(root):
            os.rmdir(root)
    
    if saved:
        flash(f"Imported {saved} photo(s) from the uploads folder.", "success")
    for message in rejected:
        flash(message, "error")
    if not saved and not rejected:
        flash("the uploads folder was already empty.", "error")
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        flashed = get_flashed_messages(with_categories=True)
        messages = [{"category": cat, "message": msg} for cat, msg in flashed]
        return jsonify({"messages": messages})

    return redirect(url_for("upload_page"))

@app.get("/delete")
def delete_page():
    photos_base = [os.path.splitext(name)[0] for name in list_photos_for_user()]
    return render_template("delete.html", photos=photos_base)

@app.post("/delete/send")
def delete_photos():
    photo_ids = request.form.getlist("photo_delete")
    if not photo_ids:
        flash("No photos selected.", "error")
        return redirect(url_for("delete_page"))

    # Database first: remove links, then the photo rows, in one transaction
    conn = get_db()
    try:
        for photo_id in photo_ids:
            conn.execute("DELETE FROM album_photos WHERE photo_id = ?", (photo_id,))
            conn.execute("DELETE FROM photos WHERE id = ?", (photo_id,))
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        app.logger.exception("Could not delete photo rows")
        flash("Could not delete the selected photos.", "error")
        return redirect(url_for("delete_page"))
    finally:
        conn.close()

    # Files second. Only names that list_photos() returns are touched,
    # so user input never becomes a file path.
    selected = set(photo_ids)
    failed = []
    for name in list_photos():
        if os.path.splitext(name)[0] not in selected:
            continue
        for path in (os.path.join(PHOTO_DIR, name),
                     os.path.join(THUMB_DIR, thumb_name(name))):
            try:
                os.remove(path)
            except FileNotFoundError:
                pass  # already gone, nothing to do
            except OSError as e:
                failed.append(f"{os.path.basename(path)}: {e}")

    flash(f"Deleted {len(photo_ids)} photo(s).", "success")
    for message in failed:
        flash(f"Could not remove file {message}", "error")
    return redirect(url_for("delete_page"))

@app.get("/albums")
def album_page():
    photos_base =  [os.path.splitext(name)[0] for name in list_photos_for_user()]
    return render_template("albums.html", albums=list_albums(), photos=photos_base)


@app.post("/albums")
def create_album():
    album = request.form.get("album_name", "").strip()
    if album == "":
        flash("no name given, try again.")
        return redirect(url_for("album_page"))

    conn = get_db()
    user = session.get("user_id")

    existing = conn.execute("SELECT 1 FROM albums WHERE name = ? AND owner = ?", (album, user)).fetchone()
    if existing:
        conn.close()
        flash(f"An album named '{album}' already exists.")
        return redirect(url_for("album_page"))
    conn.execute("INSERT INTO albums (name, owner) VALUES (?, ?)", (album, user))
    conn.commit()
    conn.close()
    flash(f"album '{album}' succesfully created")
    return redirect(url_for("album_page"))

@app.post("/albums/delete")
def delete_album():
    album_id = request.form.get("delete_album", type=int)
    user = session.get("user_id")
    app.logger.warning("delete requested: album_id=%r (%s)", album_id, type(album_id).__name__)
    if album_id is None:
        flash("No album selected.", "error")
        return redirect(url_for("album_page"))
    conn = get_db()
    try:
        row = conn.execute("SELECT name FROM albums WHERE id = ? AND owner = ?", (album_id, user)).fetchone()
        if row is None:
            flash("That album no longer exists.", "error")
            return redirect(url_for("album_page"))

        cur = conn.execute("DELETE FROM album_photos WHERE album_id = ?", (album_id,))
        app.logger.warning("removed %d link rows", cur.rowcount)
        conn.execute("DELETE FROM albums WHERE id = ?", (album_id,))
        conn.commit()
        flash(f"deleted album '{row['name']}'. its photos are still in the gallery.", "success") 
    except sqlite3.Error:
        conn.rollback()
        app.logger.exception("Could not delete album %s", album_id)
        flash("Could not delete album", "error")
    finally:
        conn.close()

    return redirect(url_for("album_page"))

@app.post("/albums/add")
def photo_to_album():
    album_id = request.form.get("add_photo_album_select", type=int)
    photo_ids = request.form.getlist("photo")
    if album_id is None:
        flash("choose an album first.", "error")
        return redirect(url_for("album_page"))
    if not photo_ids:
        flash("no photos given", "error")
        return redirect(url_for("album_page"))


    user = session.get("user_id")
    conn = get_db()
    album = conn.execute("SELECT 1 FROM albums WHERE id = ? AND owner = ?", (album_id, user)).fetchone()
    if album is None:
        conn.close
        abort(403)
    conn.executemany("INSERT OR IGNORE INTO album_photos (album_id, photo_id) VALUES (?, ?)", [(album_id, photo_id) for photo_id in photo_ids])
    conn.commit()
    conn.close()
    return redirect(url_for("album_page"))

@app.get("/albums/<int:album_id>")
def view_album(album_id):
    conn = get_db()
    user = session.get("user_id")
    album = conn.execute("SELECT id, name FROM albums WHERE id =? AND owner = ?", (album_id, user)).fetchone()
    if album is None:
        conn.close()
        abort(404)
    photos = conn.execute("SELECT p.id, p.ext FROM album_photos ap JOIN photos p ON p.id = ap.photo_id WHERE ap.album_id = ?", (album_id,),).fetchall()
    conn.close()
    return render_template("view_album.html", album=album, photos=photos)





if __name__ == "__main__":
    fill_missing_thumbnails()
    sync_photos_to_db()
    app.run(debug=True, port=5001)

