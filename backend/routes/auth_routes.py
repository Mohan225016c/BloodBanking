from flask import Blueprint, current_app, request, send_from_directory
from sqlalchemy.exc import SQLAlchemyError
from marshmallow import ValidationError

from ..extensions import bcrypt, db, limiter
from ..services.auth_service import (
    authenticate_user,
    change_password,
    register_user,
    revoke_current_token,
    update_profile,
)
from ..services.profile_photo_service import delete_profile_photo, profile_photo_path, save_profile_photo
from ..utils.decorators import authenticated
from ..utils.helpers import current_user
from ..utils.responses import ApiError, success_response
from ..utils.validators import (
    PasswordChangeSchema,
    ProfileUpdateSchema,
    RegisterSchema,
    parse_body,
    validate_email,
)

bp = Blueprint("auth", __name__)


@bp.post("/auth/register")
@limiter.limit("5 per minute")
def register():
    data = parse_body(RegisterSchema)
    user = register_user(data)
    return success_response("Account created successfully.", user.to_dict(), 201)


@bp.post("/auth/login")
@limiter.limit("5 per minute")
def login():
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        raise ApiError("Request body must be a JSON object.", 400)
    try:
        email = validate_email(payload.get("email", ""))
    except ValidationError as exc:
        raise ApiError("Request validation failed.", 422, {"email": ["Enter a valid email address."]}) from exc
    password = payload.get("password")
    if not isinstance(password, str) or not password or len(password.encode("utf-8")) > 72:
        raise ApiError("Request validation failed.", 422, {"password": ["A valid password is required."]})

    user, token = authenticate_user(email, password)
    profile = user.to_dict()
    return success_response(
        "Login successful.",
        {"user": profile, "access_token": token},
        access_token=token,
        user=profile,
    )


@bp.post("/auth/logout")
@authenticated
def logout():
    revoke_current_token()
    return success_response("Logged out successfully.")


@bp.get("/auth/profile")
@authenticated
def profile():
    user = current_user()
    data = user.to_dict()
    data["is_clinical_staff"] = user.is_clinical_staff
    if user.donor:
        data["donor"] = user.donor.to_dict(include_contact=True)
        data["gender"] = user.gender or user.donor.gender
        data["address"] = user.address or user.donor.address
        data["city"] = user.city or user.donor.city
        data["blood_group"] = user.donor.blood_group
    if user.recipient:
        data["recipient"] = user.recipient.to_dict(include_contact=True)
        data["address"] = user.address or user.recipient.address
        data["city"] = user.city or user.recipient.city
    if user.hospital:
        data["hospital"] = user.hospital.to_dict()
        data["phone"] = user.hospital.phone
        data["address"] = user.address or user.hospital.address
        data["city"] = user.city or user.hospital.city
    return success_response("Profile loaded.", data)


@bp.post("/auth/profile/photo")
@authenticated
def upload_profile_photo():
    upload = request.files.get("photo")
    if upload is None:
        raise ApiError("Choose a profile photo to upload.", 400, {"photo": ["This file is required."]})
    user = current_user()
    old_photo = user.profile_photo
    filename = save_profile_photo(upload)
    user.profile_photo = f"/api/auth/profile/photo/{filename}"
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        delete_profile_photo(filename)
        raise
    if old_photo:
        old_filename = old_photo.rsplit("/", 1)[-1]
        if old_filename != filename:
            delete_profile_photo(old_filename)
    return success_response("Profile photo updated.", user.to_dict())


@bp.get("/auth/profile/photo/<filename>")
def get_profile_photo(filename):
    directory = profile_photo_path(filename)
    response = send_from_directory(directory, filename, conditional=True, max_age=3600)
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@bp.put("/auth/profile")
@authenticated
def update_user_profile():
    data = parse_body(ProfileUpdateSchema)
    if not data:
        raise ApiError("Provide at least one profile field to update.", 422)
    user = update_profile(data)
    return success_response("Profile updated.", user.to_dict())


@bp.put("/auth/change-password")
@authenticated
def update_password():
    data = parse_body(PasswordChangeSchema)
    change_password(data["current_password"], data["new_password"])
    return success_response("Password changed successfully.")
