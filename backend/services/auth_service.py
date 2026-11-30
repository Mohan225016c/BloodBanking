from datetime import datetime, timezone

from flask_jwt_extended import create_access_token, get_jwt, get_jwt_identity

from ..extensions import bcrypt, db
from ..models import Donor, Hospital, Recipient, TokenBlocklist, User
from ..utils.helpers import current_user
from ..utils.responses import ApiError


def register_user(data):
    email = data["email"].strip().lower()
    if User.query.filter_by(email=email).first():
        raise ApiError("An account with this email already exists.", 409, {"email": ["Email is already registered."]})

    role = data["role"]
    if role == "admin":
        raise ApiError("Administrator accounts can only be created by an existing administrator.", 403)

    user = User(
        full_name=data["full_name"].strip(),
        email=email,
        phone=data["phone"].strip(),
        password_hash=bcrypt.generate_password_hash(data["password"]).decode("utf-8"),
        role=role,
    )
    db.session.add(user)
    db.session.flush()

    if role == "donor" and data.get("blood_group"):
        db.session.add(Donor(user_id=user.id, blood_group=data["blood_group"]))
    elif role == "recipient":
        db.session.add(Recipient(user_id=user.id, address=data.get("address"), city=data.get("city")))
    elif role == "hospital":
        db.session.add(Hospital(
            user_id=user.id,
            hospital_name=data["hospital_name"].strip(),
            registration_number=data["registration_number"].strip(),
            contact_person=data["contact_person"].strip(),
            email=email,
            phone=data["phone"].strip(),
            address=data["address"].strip(),
            city=data["city"].strip(),
            verification_status="pending",
        ))

    db.session.commit()
    return user


def authenticate_user(email, password):
    normalized_email = email.strip().lower()
    user = User.query.filter_by(email=normalized_email).first()
    if user is None or not user.is_active or not bcrypt.check_password_hash(user.password_hash, password):
        raise ApiError("Invalid email or password.", 401)

    token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role},
    )
    return user, token


def update_profile(data):
    user = current_user()
    updates = dict(data)
    blood_group = updates.pop("blood_group", None)
    if "blood_group" in data and user.role != "donor":
        raise ApiError("Only donor accounts can update a blood group.", 422, {"blood_group": ["This field is only valid for donors."]})
    if "blood_group" in data and user.donor is None:
        raise ApiError("A donor profile is required to update a blood group.", 409)

    for key, value in updates.items():
        setattr(user, key, value.strip() if isinstance(value, str) else value)
    if "blood_group" in data:
        user.donor.blood_group = blood_group
    if user.donor:
        for key in ("gender", "address", "city"):
            if key in updates:
                setattr(user.donor, key, updates[key])
    if user.recipient:
        for key in ("address", "city"):
            if key in updates:
                setattr(user.recipient, key, updates[key])
    if user.hospital:
        for key in ("address", "city", "phone"):
            if key in updates:
                setattr(user.hospital, key, updates[key])
    db.session.commit()
    return user


def change_password(current_password, new_password):
    user = current_user()
    if not bcrypt.check_password_hash(user.password_hash, current_password):
        raise ApiError("Current password is incorrect.", 400, {"current_password": ["Password did not match."]})
    user.password_hash = bcrypt.generate_password_hash(new_password).decode("utf-8")
    db.session.commit()


def revoke_current_token():
    claims = get_jwt()
    db.session.add(TokenBlocklist(
        jti=claims["jti"],
        token_type=claims["type"],
        user_id=int(get_jwt_identity()),
        expires_at=datetime.fromtimestamp(claims["exp"], tz=timezone.utc),
        revoked_at=datetime.now(timezone.utc),
    ))
    db.session.commit()
