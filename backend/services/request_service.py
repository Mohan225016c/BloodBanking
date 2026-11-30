from datetime import date
from ..extensions import db
from ..models import BloodInventory, BloodRequest, Hospital, InventoryTransaction
from ..utils.helpers import audit, current_user, notify, request_reference
from ..utils.responses import ApiError
from .inventory_service import issueable_query


def create_request(data):
    user = current_user()
    hospital = db.session.get(Hospital, data["hospital_id"])
    if hospital is None or hospital.verification_status != "verified":
        raise ApiError("Requests require an administrator-verified hospital.", 403)

    if user.role == "hospital":
        if hospital.user_id != user.id:
            raise ApiError("You can only submit requests for your own hospital.", 403)
        recipient_id = None
    elif user.role == "recipient":
        if data.get("recipient_id"):
            raise ApiError("Recipient identity is determined from your authenticated account.", 400)
        recipient = user.recipient
        if recipient is None:
            raise ApiError("Complete your recipient profile before submitting a request.", 409)
        recipient_id = recipient.id
    elif user.role == "admin":
        recipient_id = data.get("recipient_id")
    else:
        raise ApiError("Only recipients, verified hospitals, or administrators can submit requests.", 403)

    blood_request = BloodRequest(
        reference=request_reference(),
        recipient_id=recipient_id,
        requested_by=user.id,
        hospital_id=hospital.id,
        blood_group=data["blood_group"],
        component_type=data["component_type"],
        required_units=data["required_units"],
        priority=data["priority"],
        patient_reference=data["patient_reference"].strip(),
        reason=data.get("reason"),
        request_date=date.today(),
    )
    db.session.add(blood_request)
    db.session.flush()
    notify(user.id, "request_confirmation", "Blood request received", f"Request {blood_request.reference} is pending review.", "blood_request", blood_request.id)
    audit("blood_request_created", "blood_request", blood_request.id, {"reference": blood_request.reference})
    db.session.commit()
    return blood_request


def update_request_status(blood_request, status, decision_note=None):
    if status == "approved" and blood_request.hospital.verification_status != "verified":
        raise ApiError("Requests for unverified hospitals cannot be approved.", 409)
    if blood_request.status in ("fulfilled", "rejected"):
        raise ApiError("This request can no longer be changed.", 409)
    old_status = blood_request.status
    blood_request.status = status
    blood_request.decision_note = decision_note
    user = current_user()
    if status == "approved":
        blood_request.approved_by = user.id
    audit("blood_request_status_changed", "blood_request", blood_request.id, {"from": old_status, "to": status})
    kind = "request_rejection" if status == "rejected" else "request_approval"
    notify(blood_request.requested_by, kind, "Blood request updated", f"Request {blood_request.reference} is now {status.replace('_', ' ')}.", "blood_request", blood_request.id)
    db.session.commit()
    return blood_request


def release_request(blood_request, clinical_actor):
    if blood_request.status != "approved":
        raise ApiError("Only approved requests can be physically released.", 409)
    if blood_request.hospital.verification_status != "verified":
        raise ApiError("The hospital must be verified before release.", 409)

    batches = issueable_query().filter(
        BloodInventory.blood_group == blood_request.blood_group,
        BloodInventory.component_type == blood_request.component_type,
    ).order_by(BloodInventory.expiry_date, BloodInventory.id).with_for_update().all()
    total = sum(batch.units for batch in batches)
    if total < blood_request.required_units:
        raise ApiError("Not enough screened, unexpired stock for this exact blood group and component.", 409)

    remaining = blood_request.required_units
    for batch in batches:
        if remaining == 0:
            break
        issued = min(batch.units, remaining)
        batch.units -= issued
        remaining -= issued
        db.session.add(InventoryTransaction(
            batch_id=batch.id,
            request_id=blood_request.id,
            actor_id=clinical_actor.id,
            transaction_type="issue",
            units=issued,
            balance_after=batch.units,
            reason=f"Clinical release for request {blood_request.reference}; compatibility and crossmatch confirmed.",
        ))

    blood_request.compatibility_verified_by = clinical_actor.id
    blood_request.crossmatch_verified_by = clinical_actor.id
    blood_request.released_by = clinical_actor.id
    from .base import utc_now
    blood_request.released_at = utc_now()
    blood_request.status = "fulfilled"
    audit("blood_request_released", "blood_request", blood_request.id, {
        "reference": blood_request.reference,
        "blood_group": blood_request.blood_group,
        "component_type": blood_request.component_type,
        "units": blood_request.required_units,
    })
    notify(blood_request.requested_by, "request_confirmation", "Blood request fulfilled", f"Request {blood_request.reference} was released by authorized staff.", "blood_request", blood_request.id)
    db.session.commit()
    return blood_request
