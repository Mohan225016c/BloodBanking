from datetime import datetime, timezone
import secrets

from flask import g

from ..extensions import db
from ..models import AuditLog, Notification, User
from .responses import ApiError


def current_user():
    user = getattr(g, "current_user", None)
    if user is None:
        raise ApiError("Authentication is required.", 401)
    return user


def audit(action, resource_type, resource_id, details=None):
    db.session.add(AuditLog(
        actor_id=current_user().id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details or {},
    ))


def notify(user_id, notification_type, title, message, related_type=None, related_id=None):
    if not db.session.get(User, user_id):
        return
    db.session.add(Notification(
        user_id=user_id,
        notification_type=notification_type,
        title=title,
        message=message,
        related_type=related_type,
        related_id=related_id,
    ))


def request_reference():
    return f"BR-{datetime.now(timezone.utc):%y%m%d}-{secrets.token_hex(3).upper()}"


def commit_or_conflict():
    from sqlalchemy.exc import IntegrityError

    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ApiError("A record with the same unique value already exists.", 409) from exc
