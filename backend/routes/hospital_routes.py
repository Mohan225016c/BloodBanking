from datetime import datetime, timezone

from flask import Blueprint, request

from ..extensions import db
from ..models import Hospital
from ..utils.decorators import authenticated, roles_required
from ..utils.helpers import audit, current_user, commit_or_conflict
from ..utils.responses import ApiError, success_response
from ..utils.validators import HospitalSchema, HospitalUpdateSchema, parse_body

bp = Blueprint("hospitals", __name__)


@bp.get("/hospitals")
@roles_required("admin")
def list_hospitals():
    status = request.args.get("verification_status")
    query = Hospital.query
    if status in ("pending", "verified", "rejected"):
        query = query.filter_by(verification_status=status)
    return success_response("Hospitals loaded.", [hospital.to_dict() for hospital in query.order_by(Hospital.id.desc()).limit(100).all()])


@bp.get("/hospitals/verified")
def list_verified_hospitals():
    hospitals = Hospital.query.filter_by(verification_status="verified").order_by(Hospital.hospital_name).all()
    return success_response("Verified hospitals loaded.", [
        {"id": hospital.id, "hospital_name": hospital.hospital_name, "city": hospital.city}
        for hospital in hospitals
    ])


@bp.get("/hospitals/<int:hospital_id>")
@authenticated
def get_hospital(hospital_id):
    hospital = db.session.get(Hospital, hospital_id)
    if hospital is None:
        raise ApiError("Hospital not found.", 404)
    user = current_user()
    if user.role != "admin" and hospital.user_id != user.id:
        raise ApiError("You cannot access this hospital profile.", 403)
    return success_response("Hospital loaded.", hospital.to_dict())


@bp.post("/hospitals")
@roles_required("admin")
def create_hospital():
    data = parse_body(HospitalSchema)
    data.pop("verification_status", None)
    hospital = Hospital(**data, verification_status="pending")
    db.session.add(hospital)
    db.session.flush()
    audit("hospital_created", "hospital", hospital.id)
    commit_or_conflict()
    return success_response("Hospital created and pending verification.", hospital.to_dict(), 201)


@bp.put("/hospitals/<int:hospital_id>")
@authenticated
def update_hospital(hospital_id):
    hospital = db.session.get(Hospital, hospital_id)
    if hospital is None:
        raise ApiError("Hospital not found.", 404)
    user = current_user()
    if user.role != "admin" and hospital.user_id != user.id:
        raise ApiError("You cannot update this hospital profile.", 403)
    data = parse_body(HospitalUpdateSchema)
    if not data:
        raise ApiError("Provide at least one hospital field to update.", 422)
    if user.role != "admin" and "verification_status" in data:
        raise ApiError("Only administrators can change hospital verification.", 403)
    requested_status = data.pop("verification_status", None)
    for key, value in data.items():
        setattr(hospital, key, value.strip() if isinstance(value, str) else value)
    if user.role == "admin" and requested_status:
        hospital.verification_status = requested_status
        hospital.verified_by = user.id if requested_status == "verified" else None
        hospital.verified_at = datetime.now(timezone.utc) if requested_status == "verified" else None
    audit("hospital_updated", "hospital", hospital.id, {"verification_status": hospital.verification_status})
    commit_or_conflict()
    return success_response("Hospital updated.", hospital.to_dict())


@bp.delete("/hospitals/<int:hospital_id>")
@roles_required("admin")
def delete_hospital(hospital_id):
    hospital = db.session.get(Hospital, hospital_id)
    if hospital is None:
        raise ApiError("Hospital not found.", 404)
    if hospital.requests:
        raise ApiError("Hospitals with request history cannot be deleted; reject or deactivate the hospital instead.", 409)
    if hospital.user:
        hospital.user.is_active = False
        hospital.verification_status = "rejected"
        db.session.commit()
    else:
        db.session.delete(hospital)
        db.session.commit()
    audit("hospital_deleted", "hospital", hospital.id)
    db.session.commit()
    return success_response("Hospital deleted or deactivated.")
