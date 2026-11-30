from flask import Blueprint, request
from ..extensions import db
from ..models import Donor, User
from ..utils.decorators import authenticated, roles_required
from ..utils.helpers import audit, current_user, commit_or_conflict
from ..utils.responses import ApiError, success_response
from ..utils.validators import DonorSchema, DonorUpdateSchema, parse_body

bp = Blueprint("donors", __name__)


@bp.get("/donors")
@roles_required("admin", "recipient", "hospital")
def list_donors():
    query = Donor.query.join(User)
    if request.args.get("blood_group"):
        query = query.filter(Donor.blood_group == request.args["blood_group"])
    if request.args.get("city"):
        query = query.filter(Donor.city.ilike(f"%{request.args['city'].strip()}%"))
    donors = query.order_by(Donor.id.desc()).limit(100).all()
    privileged = current_user().role == "admin"
    return success_response("Donors loaded.", [donor.to_dict(include_contact=privileged) for donor in donors])


@bp.get("/donors/<int:donor_id>")
@authenticated
def get_donor(donor_id):
    donor = db.session.get(Donor, donor_id)
    if donor is None:
        raise ApiError("Donor not found.", 404)
    user = current_user()
    if user.role != "admin" and user.id != donor.user_id:
        raise ApiError("You cannot access sensitive donor details.", 403)
    return success_response("Donor loaded.", donor.to_dict(include_contact=True))


@bp.post("/donors")
@authenticated
def create_donor():
    user = current_user()
    if user.role != "donor" and user.role != "admin":
        raise ApiError("Only a donor may create a donor profile.", 403)
    data = parse_body(DonorSchema)
    target_user_id = data.pop("user_id", None)
    if user.role == "admin":
        target = db.session.get(User, target_user_id) if isinstance(target_user_id, int) else None
        if target is None or target.role != "donor":
            raise ApiError("A valid donor account user_id is required.", 422, {"user_id": ["Must reference a donor account."]})
        user = target
    elif target_user_id is not None:
        raise ApiError("Donor accounts cannot create profiles for other users.", 403)
    if user.donor is not None:
        raise ApiError("This account already has a donor profile.", 409)

    donor = Donor(user_id=user.id, **data)
    db.session.add(donor)
    db.session.flush()
    audit("donor_profile_created", "donor", donor.id)
    commit_or_conflict()
    return success_response("Donor profile created.", donor.to_dict(include_contact=True), 201)


@bp.put("/donors/<int:donor_id>")
@authenticated
def update_donor(donor_id):
    donor = db.session.get(Donor, donor_id)
    if donor is None:
        raise ApiError("Donor not found.", 404)
    user = current_user()
    if user.role != "admin" and user.id != donor.user_id:
        raise ApiError("You cannot update this donor profile.", 403)
    data = parse_body(DonorUpdateSchema)
    for key, value in data.items():
        setattr(donor, key, value)
    audit("donor_profile_updated", "donor", donor.id)
    commit_or_conflict()
    return success_response("Donor profile updated.", donor.to_dict(include_contact=True))


@bp.delete("/donors/<int:donor_id>")
@roles_required("admin")
def delete_donor(donor_id):
    donor = db.session.get(Donor, donor_id)
    if donor is None:
        raise ApiError("Donor not found.", 404)
    donor.user.is_active = False
    audit("donor_account_deactivated", "donor", donor.id)
    db.session.commit()
    return success_response("Donor account deactivated; donation history was retained.")
