from datetime import date
import secrets

from flask import Blueprint, request

from ..extensions import db
from ..models import Appointment, Donation, Donor, InventoryTransaction
from ..services.inventory_service import receive_batch
from ..utils.decorators import clinical_staff_required, roles_required
from ..utils.helpers import audit, current_user, notify, commit_or_conflict
from ..utils.responses import ApiError, success_response
from ..utils.validators import DonationCreateSchema, DonationReviewSchema, parse_body

bp = Blueprint("donations", __name__)


@bp.get("/donations")
@roles_required("admin", "donor")
def list_donations():
    user = current_user()
    query = Donation.query
    if user.role == "donor":
        if user.donor is None:
            return success_response("Donation history loaded.", [])
        query = query.filter_by(donor_id=user.donor.id)
    elif request.args.get("donor_id"):
        query = query.filter_by(donor_id=request.args["donor_id"])
    rows = query.order_by(Donation.donation_date.desc(), Donation.id.desc()).limit(200).all()
    return success_response("Donation history loaded.", [item.to_dict() for item in rows])


@bp.get("/donations/<int:donation_id>")
@roles_required("admin", "donor")
def get_donation(donation_id):
    donation = db.session.get(Donation, donation_id)
    if donation is None:
        raise ApiError("Donation not found.", 404)
    user = current_user()
    if user.role == "donor" and (user.donor is None or donation.donor_id != user.donor.id):
        raise ApiError("You cannot access another donor's records.", 403)
    return success_response("Donation loaded.", donation.to_dict())


@bp.post("/donations")
@roles_required("admin", clinical=True)
def create_donation():
    data = parse_body(DonationCreateSchema)
    donor = db.session.get(Donor, data["donor_id"])
    if donor is None:
        raise ApiError("Donor not found.", 404)
    if donor.blood_group != data["blood_group"]:
        raise ApiError("Recorded donation blood group must match the donor's verified profile.", 422)
    appointment = None
    if data.get("appointment_id"):
        appointment = db.session.get(Appointment, data["appointment_id"])
        if appointment is None or appointment.donor_id != donor.id:
            raise ApiError("Appointment does not belong to this donor.", 422)
        if appointment.status not in ("confirmed", "completed"):
            raise ApiError("Donation requires a confirmed appointment.", 409)
    if data["donation_date"] > date.today():
        raise ApiError("Donation date cannot be in the future.", 422)

    donation = Donation(
        donor_id=donor.id,
        appointment_id=data.get("appointment_id"),
        blood_group=data["blood_group"],
        component_type=data["component_type"],
        units=data["units"],
        donation_date=data["donation_date"],
        notes=data.get("notes"),
        recorded_by=current_user().id,
    )
    db.session.add(donation)
    db.session.flush()
    audit("donation_recorded", "donation", donation.id)
    notify(donor.user_id, "donation_confirmation", "Donation recorded", "Your donation record has been created and is pending screening.", "donation", donation.id)
    commit_or_conflict()
    return success_response("Donation recorded; it is not available for clinical issue until screening and approval.", donation.to_dict(), 201)


@bp.put("/donations/<int:donation_id>")
@clinical_staff_required
def review_donation(donation_id):
    donation = db.session.get(Donation, donation_id)
    if donation is None:
        raise ApiError("Donation not found.", 404)
    data = parse_body(DonationReviewSchema)
    if not data:
        raise ApiError("Provide screening or approval information.", 422)
    if donation.approval_status != "pending":
        raise ApiError("This donation has already received a final decision.", 409)

    if "screening_status" in data:
        donation.screening_status = data["screening_status"]
        donation.screened_by = current_user().id
    if "notes" in data:
        donation.notes = data["notes"]
    if data.get("approval_status") == "approved":
        if donation.screening_status != "approved":
            raise ApiError("Donation screening must be approved before inventory can be created.", 409)
        if data["expiry_date"] <= date.today() or data["expiry_date"] <= donation.donation_date:
            raise ApiError("A future, staff-verified expiry date is required.", 422, {"expiry_date": ["Expiry date must be after donation and today."]})
        donation.approval_status = "approved"
        donation.approved_by = current_user().id
        receive_batch(
            {
                "batch_id": f"DON-{donation.id}-{secrets.token_hex(4).upper()}",
                "blood_group": donation.blood_group,
                "component_type": donation.component_type,
                "units": donation.units,
                "collection_date": donation.donation_date,
                "expiry_date": data["expiry_date"],
            },
            actor_id=current_user().id,
            donation_id=donation.id,
            pre_screened=True,
        )
        if donation.appointment:
            donation.appointment.status = "completed"
        donor = donation.donor
        donor.last_donation_date = donation.donation_date
        notify(donor.user_id, "donation_confirmation", "Donation approved", "Your donation passed staff screening and has been recorded in inventory.", "donation", donation.id)
    elif data.get("approval_status") == "rejected" or donation.screening_status == "rejected":
        donation.approval_status = "rejected"
        donation.approved_by = current_user().id
        notify(donation.donor.user_id, "donation_confirmation", "Donation review updated", "Your donation was not approved for inventory.", "donation", donation.id)

    audit("donation_reviewed", "donation", donation.id, {
        "screening_status": donation.screening_status,
        "approval_status": donation.approval_status,
    })
    commit_or_conflict()
    return success_response("Donation review saved.", donation.to_dict())


@bp.delete("/donations/<int:donation_id>")
@roles_required("admin", clinical=True)
def delete_donation(donation_id):
    donation = db.session.get(Donation, donation_id)
    if donation is None:
        raise ApiError("Donation not found.", 404)
    if donation.inventory_batch and donation.inventory_batch.units > 0:
        raise ApiError("Donations with remaining inventory cannot be deleted.", 409)
    audit("donation_record_deleted", "donation", donation.id)
    if donation.inventory_batch:
        donation.inventory_batch.donation_id = None
        InventoryTransaction.query.filter_by(donation_id=donation.id).update(
            {"donation_id": None},
            synchronize_session=False,
        )
    db.session.delete(donation)
    db.session.commit()
    return success_response("Donation record deleted.")
