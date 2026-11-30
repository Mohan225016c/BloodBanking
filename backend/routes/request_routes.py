from flask import Blueprint, request

from ..extensions import db
from ..models import BloodRequest
from ..services.request_service import create_request, release_request, update_request_status
from ..utils.decorators import authenticated, clinical_staff_required, roles_required
from ..utils.helpers import audit, current_user, commit_or_conflict
from ..utils.responses import ApiError, success_response
from ..utils.validators import (
    BloodRequestCreateSchema,
    ReleaseSchema,
    RequestStatusSchema,
    RequestUpdateSchema,
    parse_body,
)

bp = Blueprint("requests", __name__)


def _can_access(blood_request, user):
    if user.role == "admin":
        return True
    if blood_request.requested_by == user.id:
        return True
    if user.role == "recipient" and user.recipient and blood_request.recipient_id == user.recipient.id:
        return True
    if user.role == "hospital" and user.hospital and blood_request.hospital_id == user.hospital.id:
        return True
    return False


@bp.post("/requests")
@roles_required("admin", "recipient", "hospital")
def create_blood_request():
    data = parse_body(BloodRequestCreateSchema)
    record = create_request(data)
    return success_response("Blood request submitted for review.", record.to_dict(), 201)


@bp.get("/requests")
@roles_required("admin", "recipient", "hospital")
def list_requests():
    user = current_user()
    query = BloodRequest.query
    if user.role == "recipient":
        query = query.filter_by(requested_by=user.id)
    elif user.role == "hospital":
        if user.hospital is None:
            return success_response("Requests loaded.", [])
        query = query.filter_by(hospital_id=user.hospital.id)
    if request.args.get("blood_group"):
        query = query.filter_by(blood_group=request.args["blood_group"].upper())
    if request.args.get("status"):
        query = query.filter_by(status=request.args["status"].lower())
    records = query.order_by(BloodRequest.created_at.desc()).limit(200).all()
    return success_response("Requests loaded.", [record.to_dict() for record in records])


@bp.get("/requests/<int:request_id>")
@authenticated
def get_blood_request(request_id):
    record = db.session.get(BloodRequest, request_id)
    if record is None:
        raise ApiError("Blood request not found.", 404)
    if not _can_access(record, current_user()):
        raise ApiError("You cannot access this blood request.", 403)
    return success_response("Blood request loaded.", record.to_dict())


@bp.put("/requests/<int:request_id>")
@authenticated
def update_blood_request(request_id):
    record = db.session.get(BloodRequest, request_id)
    if record is None:
        raise ApiError("Blood request not found.", 404)
    user = current_user()
    if not _can_access(record, user):
        raise ApiError("You cannot update this blood request.", 403)
    if record.status not in ("pending", "under_review"):
        raise ApiError("Only pending requests can be edited.", 409)
    if user.role != "admin" and record.requested_by != user.id:
        raise ApiError("Only the request owner can update this request.", 403)
    data = parse_body(RequestUpdateSchema)
    if not data:
        raise ApiError("Provide at least one request field to update.", 422)
    for key, value in data.items():
        setattr(record, key, value.strip() if isinstance(value, str) else value)
    audit("blood_request_updated", "blood_request", record.id)
    commit_or_conflict()
    return success_response("Blood request updated.", record.to_dict())


@bp.put("/requests/<int:request_id>/status")
@roles_required("admin")
def change_request_status(request_id):
    record = db.session.get(BloodRequest, request_id)
    if record is None:
        raise ApiError("Blood request not found.", 404)
    data = parse_body(RequestStatusSchema)
    updated = update_request_status(record, data["status"], data.get("decision_note"))
    return success_response("Blood request status updated.", updated.to_dict())


@bp.post("/requests/<int:request_id>/release")
@clinical_staff_required
def release_blood_request(request_id):
    record = db.session.execute(
        db.select(BloodRequest).where(BloodRequest.id == request_id).with_for_update()
    ).scalar_one_or_none()
    if record is None:
        raise ApiError("Blood request not found.", 404)
    data = parse_body(ReleaseSchema)
    if not all(data.values()):
        raise ApiError("Compatibility, crossmatch, and physical release must each be confirmed by qualified staff.", 422)
    completed = release_request(record, current_user())
    return success_response("Blood request fulfilled; stock deductions were committed atomically.", completed.to_dict())


@bp.delete("/requests/<int:request_id>")
@authenticated
def delete_blood_request(request_id):
    record = db.session.get(BloodRequest, request_id)
    if record is None:
        raise ApiError("Blood request not found.", 404)
    user = current_user()
    if user.role != "admin" and not _can_access(record, user):
        raise ApiError("You cannot delete this blood request.", 403)
    if record.status not in ("pending", "rejected"):
        raise ApiError("Only pending or rejected requests can be deleted.", 409)
    audit("blood_request_deleted", "blood_request", record.id, {"reference": record.reference})
    db.session.delete(record)
    db.session.commit()
    return success_response("Blood request deleted.")
