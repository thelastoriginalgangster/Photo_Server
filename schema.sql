CREATE TABLE IF NOT EXISTS photos (
  id TEXT PRIMARY KEY,
  ext TEXT NOT NULL,
  uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS albums (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS album_photos (
  album_id INTEGER REFERENCES albums(id),
  photo_id TEST REFERENCES photos(id),
  PRIMARY KEY (album_id, photo_id)
);
