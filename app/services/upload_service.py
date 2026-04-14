import os
import uuid
from fastapi import UploadFile
from app.config import UPLOAD_DIR


def save_uploaded_audio(file: UploadFile) -> str:
    ext = os.path.splitext(file.filename)[1]
    if not ext:
        ext = ".wav"

    new_filename = f"{uuid.uuid4().hex}{ext}"
    save_path = UPLOAD_DIR / new_filename

    with open(save_path, "wb") as f:
        f.write(file.file.read())

    return str(save_path)