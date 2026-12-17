FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PHOTO_DIR=/data/photos \
    THUMB_DIR=/data/thumbs \
    DB_PATH=/data/app.db \
    UPLOAD_DIR=/data/uploads \
    FAILED_DIR=/data/failed_uploads

CMD ["sh", "-c", "python init_db.py && gunicorn -w 2 -b 0.0.0.0:5000 --timeout 900 app:app"]
