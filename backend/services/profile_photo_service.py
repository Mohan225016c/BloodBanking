import re
import uuid
import warnings
from io import BytesIO
from pathlib import Path

from flask import current_app
from PIL import Image, ImageOps, UnidentifiedImageError

from ..utils.responses import ApiError

_FORMAT_BY_EXTENSION = {
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".png": "PNG",
    ".webp": "WEBP",
}
_SAVED_FILE_PATTERN = re.compile(r"^[a-f0-9]{32}\.(jpg|jpeg|png|webp)$")


def _upload_directory():
    configured = current_app.config.get("PROFILE_UPLOAD_FOLDER")
    if configured:
        return Path(configured)
    return Path(current_app.instance_path) / "profile-uploads"


def save_profile_photo(upload):
    extension = Path(upload.filename or "").suffix.lower()
    expected_format = _FORMAT_BY_EXTENSION.get(extension)
    if expected_format is None:
        raise ApiError("Upload a JPG, JPEG, PNG, or WEBP image.", 422, {"photo": ["Unsupported image extension."]})

    max_bytes = current_app.config["PROFILE_IMAGE_MAX_BYTES"]
    raw = upload.stream.read(max_bytes + 1)
    if not raw:
        raise ApiError("The uploaded image is empty.", 422, {"photo": ["Choose a non-empty image file."]})
    if len(raw) > max_bytes:
        raise ApiError("Profile images must be 5 MB or smaller.", 413, {"photo": ["Image exceeds the 5 MB limit."]})

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image = Image.open(BytesIO(raw))
            if image.format != expected_format:
                raise ApiError("The image contents do not match the file extension.", 422, {"photo": ["Image format mismatch."]})
            image.verify()
            with Image.open(BytesIO(raw)) as decoded:
                if decoded.width > 5000 or decoded.height > 5000 or decoded.width * decoded.height > 20_000_000:
                    raise ApiError("Image dimensions are too large.", 422, {"photo": ["Maximum image dimensions are 5000 by 5000 pixels."]})
                decoded = ImageOps.exif_transpose(decoded)
                if expected_format == "JPEG":
                    decoded = decoded.convert("RGB")
                elif expected_format == "PNG" and decoded.mode not in ("RGB", "RGBA", "L", "LA", "P"):
                    decoded = decoded.convert("RGBA")
                elif expected_format == "WEBP" and decoded.mode not in ("RGB", "RGBA"):
                    decoded = decoded.convert("RGBA")

                filename = f"{uuid.uuid4().hex}{extension}"
                directory = _upload_directory()
                directory.mkdir(parents=True, exist_ok=True)
                save_options = {"optimize": True}
                if expected_format in ("JPEG", "WEBP"):
                    save_options["quality"] = 88
                decoded.save(directory / filename, format=expected_format, **save_options)
    except ApiError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ApiError("The uploaded file is not a valid supported image.", 422, {"photo": ["Image could not be decoded."]}) from exc

    return filename


def delete_profile_photo(filename):
    if not isinstance(filename, str) or not _SAVED_FILE_PATTERN.fullmatch(filename):
        return
    try:
        (_upload_directory() / filename).unlink(missing_ok=True)
    except OSError:
        current_app.logger.warning("Could not remove replaced profile image %s", filename)


def profile_photo_path(filename):
    if not isinstance(filename, str) or not _SAVED_FILE_PATTERN.fullmatch(filename):
        raise ApiError("Profile photo not found.", 404)
    return _upload_directory()
