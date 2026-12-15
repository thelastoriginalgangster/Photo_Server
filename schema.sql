CREATE TABLE IF NOT EXISTS photos (
    id TEXT PRIMARY KEY,
    id_og TEXT,
    ext TEXT NOT NULL,
    uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP,
    captured TEXT DEFAULT CURRENT_TIMESTAMP,
    uploaded_by TEXT DEFAULT "global" NOT NULL
);

CREATE TABLE IF NOT EXISTS albums (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    owner TEXT DEFAULT "global"
);

CREATE TABLE IF NOT EXISTS album_photos (
    album_id INTEGER REFERENCES albums(id),
    photo_id TEST REFERENCES photos(id),
    PRIMARY KEY (album_id, photo_id)
);
CREATE TABLE IF NOT EXISTS user_ids (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_name TEXT NOT NULL DEFAULT "global",
    user_pass TEXT NOT NULL DEFAULT ""
);
