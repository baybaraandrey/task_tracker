from pathlib import Path
from uuid import uuid4

from werkzeug.utils import secure_filename


ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024


def allowed_image(filename):
    return bool(filename and "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS)


def image_size(file_storage):
    stream = file_storage.stream
    position = stream.tell()
    stream.seek(0, 2)
    size = stream.tell()
    stream.seek(position)
    return size


def validate_image(file_storage, max_bytes=MAX_IMAGE_BYTES):
    original = secure_filename(file_storage.filename or "")
    if not allowed_image(original):
        raise ValueError("Choose a PNG, JPG, JPEG, or WEBP image.")
    if image_size(file_storage) > max_bytes:
        raise ValueError("Each image must be 10 MB or smaller.")
    return original


def save_image(file_storage, upload_folder, max_bytes=MAX_IMAGE_BYTES):
    original = validate_image(file_storage, max_bytes)
    extension = original.rsplit(".", 1)[1].lower()
    stored = f"{uuid4().hex}.{extension}"
    Path(upload_folder).mkdir(parents=True, exist_ok=True)
    file_storage.save(Path(upload_folder) / stored)
    return stored, original


def remove_image(filename, upload_folder):
    path = Path(upload_folder) / filename
    if path.is_file():
        path.unlink()
