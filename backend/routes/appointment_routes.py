from datetime import date

from flask import Blueprint, request

from ..extensions import db
from ..models import Appointment, Donor
from ..utils.decorators import authenticated, roles_required
from ..utils.helpers import audit, current_user, notify, commit_or_conflict
from ..utils.responses import ApiError, success_response
from ..utils.validators import AppointmentCreateSchema, AppointmentUpdateSchema, parse_body

bp = Blueprint("appointments", __name__)


@bp.post("/appointments")
@authenticated
def create_appointment():
    user = current_user()
    if user.role not in ("donor", "admin"):
        raise ApiError("Only donors may book appointments.", 403)
    data = parse_body(AppointmentCreateSchema)
    requested_donor_id = data.pop("donor_id", None)
    if user.role == "admin":
        donor = db.session.get(Donor, requested_donor_id) if isinstance(requested_donor_id, int) else None
        if donor is None:
            raise ApiError("A valid donor_id is required.", 422)
    else:
        if requested_donor_id is not None:
            raise ApiError("Donor accounts cannot book for another donor.", 403)
        donor = user.donor
        if donor is None:
            raise ApiError("Complete your donor profile before booking.", 409)
    if data["appointment_date"] < date.today():
        raise ApiError("Appointment date cannot be in the past.", 422)
    appointment = Appointment(donor_id=donor.id, **data)
    db.session.add(appointment)
    db.session.flush()
    audit("appointment_booked", "appointment", appointment.id)
    notify(donor.user_id, "appointment_reminder", "Appointment request received", f"Your appointment request for {appointment.appointment_date.isoformat()} is pending confirmation.", "appointment", appointment.id)
    commit_or_conflict()
    return success_response("Appointment requested; medical eligibility must be determined by qualified staff.", appointment.to_dict(), 201)


@bp.get("/appointments")
@roles_required("admin", "donor")
def list_appointments():
    user = current_user()
    query = Appointment.query
    if user.role == "donor":
        if user.donor is None:
            return success_response("Appointments loaded.", [])
        query = query.filter_by(donor_id=user.donor.id)
    elif request.args.get("status"):
        query = query.filter_by(status=request.args["status"].lower())
    rows = query.order_by(Appointment.appointment_date, Appointment.appointment_time).limit(200).all()
    return success_response("Appointments loaded.", [item.to_dict() for item in rows])


@bp.get("/appointments/<int:appointment_id>")
@authenticated
def get_appointment(appointment_id):
    appointment = db.session.get(Appointment, appointment_id)
    if appointment is None:
        raise ApiError("Appointment not found.", 404)
    user = current_user()
    if user.role != "admin" and (user.donor is None or appointment.donor_id != user.donor.id):
        raise ApiError("You cannot access this appointment.", 403)
    return success_response("Appointment loaded.", appointment.to_dict())


@bp.put("/appointments/<int:appointment_id>")
@authenticated
def update_appointment(appointment_id):
    appointment = db.session.get(Appointment, appointment_id)
    if appointment is None:
        raise ApiError("Appointment not found.", 404)
    user = current_user()
    if user.role != "admin" and (user.donor is None or appointment.donor_id != user.donor.id):
        raise ApiError("You cannot update this appointment.", 403)
    if appointment.status in ("completed", "cancelled", "rejected"):
        raise ApiError("This appointment is no longer editable.", 409)
    data = parse_body(AppointmentUpdateSchema)
    if user.role != "admin" and data.get("status") not in (None, "cancelled"):
        raise ApiError("Only administrators can confirm or reject appointments.", 403)
    if "appointment_date" in data and data["appointment_date"] < date.today():
        raise ApiError("Appointment date cannot be in the past.", 422)
    for key, value in data.items():
        if key == "status" and user.role == "admin":
            appointment.confirmed_by = user.id if value == "confirmed" else None
        setattr(appointment, key, value.strip() if isinstance(value, str) else value)
    audit("appointment_updated", "appointment", appointment.id, {"status": appointment.status})
    if appointment.status == "confirmed":
        notify(appointment.donor.user_id, "appointment_reminder", "Appointment confirmed", "Your donation appointment has been confirmed. Eligibility will be assessed at the center.", "appointment", appointment.id)
    commit_or_conflict()
    return success_response("Appointment updated.", appointment.to_dict())


@bp.delete("/appointments/<int:appointment_id>")
@authenticated
def delete_appointment(appointment_id):
    appointment = db.session.get(Appointment, appointment_id)
    if appointment is None:
        raise ApiError("Appointment not found.", 404)
    user = current_user()
    if user.role != "admin" and (user.donor is None or appointment.donor_id != user.donor.id):
        raise ApiError("You cannot cancel this appointment.", 403)
    if appointment.donation:
        raise ApiError("Appointments linked to donation records must be retained for audit.", 409)
    audit("appointment_cancelled", "appointment", appointment.id)
    db.session.delete(appointment)
    db.session.commit()
    return success_response("Appointment cancelled.")
