import os

class Config:
    SECRET_KEY = "smart_road_project_secret_key"
    DB_HOST = "localhost"
    DB_USER = "root"
    DB_PASSWORD = "dhanu"
    DB_NAME = "pothole_db"
    UPLOAD_FOLDER = os.path.join("static", "uploads", "potholes")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024