from flask import Blueprint

from ..extensions import db
from ..models import Recipient, User
from ..utils.decorators import authenticated, roles_required
from ..utils.helpers import audit, current_user, commit_or_conflict
from ..utils.responses import ApiError, success_response
from ..utils.validators import RecipientSchema, RecipientUpdateSchema, parse_body

bp = Blueprint("recipients", __name__)


@bp.get("/recipients")
@roles_required("admin")
def list_recipients():
    recipients = Recipient.query.order_by(Recipient.id.desc()).limit(100).all()
    return success_response("Recipients loaded.", [recipient.to_dict(include_contact=True) for recipient in recipients])


@bp.get("/recipients/<int:recipient_id>")
@authenticated
def get_recipient(recipient_id):
    recipient = db.session.get(Recipient, recipient_id)
    if recipient is None:
        raise ApiError("Recipient not found.", 404)
    user = current_user()
    if user.role != "admin" and user.id != recipient.user_id:
        raise ApiError("You cannot access this recipient profile.", 403)
    return success_response("Recipient loaded.", recipient.to_dict(include_contact=True))


@bp.post("/recipients")
@authenticated
def create_recipient():
    user = current_user()
    data = parse_body(RecipientSchema)
    target_user_id = data.pop("user_id", None)
    if user.role == "admin":
        target = db.session.get(User, target_user_id) if isinstance(target_user_id, int) else None
        if target is None or target.role != "recipient":
            raise ApiError("A valid recipient account user_id is required.", 422)
        user = target
    elif user.role != "recipient":
        raise ApiError("Only recipients may create recipient profiles.", 403)
    elif target_user_id is not None:
        raise ApiError("Recipient accounts cannot create profiles for other users.", 403)
    if user.recipient:
        raise ApiError("This account already has a recipient profile.", 409)
    recipient = Recipient(user_id=user.id, **data)
    db.session.add(recipient)
    db.session.flush()
    audit("recipient_profile_created", "recipient", recipient.id)
    commit_or_conflict()
    return success_response("Recipient profile created.", recipient.to_dict(include_contact=True), 201)


@bp.put("/recipients/<int:recipient_id>")
@authenticated
def update_recipient(recipient_id):
    recipient = db.session.get(Recipient, recipient_id)
    if recipient is None:
        raise ApiError("Recipient not found.", 404)
    user = current_user()
    if user.role != "admin" and user.id != recipient.user_id:
        raise ApiError("You cannot update this recipient profile.", 403)
    data = parse_body(RecipientUpdateSchema)
    for key, value in data.items():
        setattr(recipient, key, value)
    audit("recipient_profile_updated", "recipient", recipient.id)
    db.session.commit()
    return success_response("Recipient profile updated.", recipient.to_dict(include_contact=True))


@bp.delete("/recipients/<int:recipient_id>")
@roles_required("admin")
def delete_recipient(recipient_id):
    recipient = db.session.get(Recipient, recipient_id)
    if recipient is None:
        raise ApiError("Recipient not found.", 404)
    if recipient.requests:
        recipient.user.is_active = False
        db.session.commit()
        return success_response("Recipient account deactivated; request history was retained.")
    db.session.delete(recipient)
    db.session.commit()
    return success_response("Recipient profile deleted.")
