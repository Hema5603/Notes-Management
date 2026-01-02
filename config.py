import os

# Secret Key for Sessions
SECRET_KEY = "your_super_secret_key_here"

# File Upload Config
UPLOAD_FOLDER = os.path.join("static", "uploads")

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}
