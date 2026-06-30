import os

class Config:
    SECRET_KEY = 'findmypaw-secret-key-2026'
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:root1234@localhost/findmypaw_db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = 'static/uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max upload size
    SIMILARITY_THRESHOLD = 0.68