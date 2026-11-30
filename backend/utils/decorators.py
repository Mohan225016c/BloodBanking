from functools import wraps

from flask import g
from flask_jwt_extended import get_jwt_identity, jwt_required

from ..extensions import db
from ..models import User
from .responses import ApiError


def _authenticated(clinical=False, roles=None):
    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            try:
                user_id = int(get_jwt_identity())
            except (TypeError, ValueError) as exc:
                raise ApiError("Invalid authentication token.", 401) from exc
            user = db.session.get(User, user_id)
            if user is None or not user.is_active:
                raise ApiError("Account is unavailable.", 401)
            if roles and user.role not in roles:
                raise ApiError("You do not have permission to perform this action.", 403)
            if clinical and not user.is_clinical_staff:
                raise ApiError("Qualified blood-bank staff authorization is required.", 403)
            g.current_user = user
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def authenticated(fn):
    return _authenticated()(fn)


def roles_required(*roles, clinical=False):
    return _authenticated(clinical=clinical, roles=roles)


def clinical_staff_required(fn):
    return _authenticated(clinical=True, roles=("admin",))(fn)
