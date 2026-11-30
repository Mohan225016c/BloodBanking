from datetime import date, datetime, timedelta, timezone

from flask import Blueprint, current_app, request
from sqlalchemy import func

from ..extensions import db
from ..models import Appointment, BloodInventory, BloodRequest, Donation, Donor, Hospital, Recipient, User
from ..services.inventory_service import stock_by_group_component
from ..utils.decorators import roles_required
from ..utils.responses import ApiError, success_response

bp = Blueprint("admin", __name__)


def _month_windows(months=6):
    today = date.today()
    current = today.replace(day=1)
    windows = []
    for offset in range(months - 1, -1, -1):
        month_index = current.month - offset
        year = current.year + (month_index - 1) // 12
        month = (month_index - 1) % 12 + 1
        start = date(year, month, 1)
        next_month = date(year + (month == 12), 1 if month == 12 else month + 1, 1)
        windows.append((start, next_month))
    return windows


def _date_range():
    start_raw = request.args.get("start_date")
    end_raw = request.args.get("end_date")
    try:
        start = date.fromisoformat(start_raw) if start_raw else date.today() - timedelta(days=30)
        end = date.fromisoformat(end_raw) if end_raw else date.today()
    except ValueError as exc:
        raise ApiError("Dates must use YYYY-MM-DD format.", 422) from exc
    if start > end:
        raise ApiError("start_date must be on or before end_date.", 422)
    return start, end


@bp.get("/admin/dashboard")
@roles_required("admin")
def admin_dashboard():
    today = date.today()
    stock = stock_by_group_component()
    monthly_donations = []
    monthly_requests = []
    for start, next_month in _month_windows():
        label = start.strftime("%b")
        monthly_donations.append({
            "month": label,
            "donations": Donation.query.filter(Donation.donation_date >= start, Donation.donation_date < next_month).count(),
        })
        monthly_requests.append({
            "month": label,
            "requests": BloodRequest.query.filter(BloodRequest.request_date >= start, BloodRequest.request_date < next_month).count(),
        })
    today_appointments = Appointment.query.filter(
        Appointment.appointment_date == today,
        Appointment.status.in_(("pending", "confirmed")),
    ).order_by(Appointment.appointment_time).limit(10).all()
    recent_requests = BloodRequest.query.order_by(BloodRequest.created_at.desc()).limit(5).all()
    low_stock_threshold = current_app.config["LOW_STOCK_THRESHOLD"]
    expiring_batches = BloodInventory.query.filter(
        BloodInventory.units > 0,
        BloodInventory.expiry_date >= today,
        BloodInventory.expiry_date <= today + timedelta(days=7),
    ).order_by(BloodInventory.expiry_date).limit(10).all()
    payload = {
        "total_users": User.query.count(),
        "total_donors": Donor.query.count(),
        "total_recipients": Recipient.query.count(),
        "total_hospitals": Hospital.query.count(),
        "total_units": sum(row["units"] for row in stock),
        "total_requests": BloodRequest.query.count(),
        "pending_requests": BloodRequest.query.filter_by(status="pending").count(),
        "approved_requests": BloodRequest.query.filter_by(status="approved").count(),
        "rejected_requests": BloodRequest.query.filter_by(status="rejected").count(),
        "total_donations": Donation.query.filter_by(approval_status="approved").count(),
        "blood_group_distribution": [
            {"group": row["blood_group"], "component_type": row["component_type"], "units": row["units"]}
            for row in stock
        ],
        "low_stock_alerts": [
            {**row, "threshold": low_stock_threshold}
            for row in stock
            if row["units"] <= low_stock_threshold
        ],
        "expiring_batches": [
            {
                "id": batch.id,
                "batch_id": batch.batch_id,
                "blood_group": batch.blood_group,
                "component_type": batch.component_type,
                "units": batch.units,
                "expiry_date": batch.expiry_date.isoformat(),
            }
            for batch in expiring_batches
        ],
        "monthly_donations": monthly_donations,
        "monthly_requests": monthly_requests,
        "recent_requests": [
            {
                "id": item.id,
                "reference": item.reference,
                "hospital_name": item.hospital.hospital_name,
                "blood_group": item.blood_group,
                "component_type": item.component_type,
                "status": item.status.replace("_", " ").title(),
                "created_at": item.created_at.isoformat(),
            }
            for item in recent_requests
        ],
        "appointments_today": [
            {
                "id": item.id,
                "donor_name": item.donor.user.full_name,
                "blood_group": item.donor.blood_group,
                "time": item.appointment_time.strftime("%H:%M"),
                "status": item.status,
            }
            for item in today_appointments
        ],
    }
    return success_response("Admin dashboard loaded.", payload, **payload)


@bp.get("/dashboard/donor")
@roles_required("donor")
def donor_dashboard():
    from ..utils.helpers import current_user
    user = current_user()
    donor = user.donor
    donations = Donation.query.filter_by(donor_id=donor.id).order_by(Donation.donation_date.desc()).all() if donor else []
    upcoming = Appointment.query.filter(
        Appointment.donor_id == donor.id,
        Appointment.appointment_date >= date.today(),
        Appointment.status.in_(("pending", "confirmed")),
    ).order_by(Appointment.appointment_date, Appointment.appointment_time).first() if donor else None
    payload = {
        "donations": sum(1 for item in donations if item.approval_status == "approved"),
        "blood_group": donor.blood_group if donor else None,
        "next_appointment": upcoming.appointment_date.isoformat() if upcoming else None,
        "donation_history": [
            {
                "id": item.id,
                "donation_date": item.donation_date.isoformat(),
                "component": item.component_type,
                "location": item.appointment.donation_center if item.appointment else "Donation center",
                "status": item.approval_status,
            }
            for item in donations
        ],
    }
    return success_response("Donor dashboard loaded.", payload, **payload)


@bp.get("/dashboard/recipient")
@roles_required("recipient")
def recipient_dashboard():
    from ..utils.helpers import current_user
    user = current_user()
    queries = BloodRequest.query.filter_by(requested_by=user.id)
    payload = {
        "active_requests": queries.filter(BloodRequest.status.in_(("pending", "under_review", "approved"))).count(),
        "fulfilled_requests": queries.filter_by(status="fulfilled").count(),
        "total_requests": queries.count(),
    }
    return success_response("Recipient dashboard loaded.", payload, **payload)


@bp.get("/dashboard/hospital")
@roles_required("hospital")
def hospital_dashboard():
    from ..utils.helpers import current_user
    user = current_user()
    hospital = user.hospital
    if hospital is None:
        raise ApiError("Complete your hospital profile before opening its dashboard.", 409)
    queries = BloodRequest.query.filter_by(hospital_id=hospital.id)
    payload = {
        "hospital_name": hospital.hospital_name,
        "verification_status": hospital.verification_status,
        "active_requests": queries.filter(BloodRequest.status.in_(("pending", "under_review", "approved"))).count(),
        "fulfilled_requests": queries.filter_by(status="fulfilled").count(),
        "total_requests": queries.count(),
    }
    return success_response("Hospital dashboard loaded.", payload, **payload)


@bp.get("/admin/blood-group-statistics")
@roles_required("admin")
def blood_group_statistics():
    return success_response("Blood-group and component statistics loaded.", stock_by_group_component())


@bp.get("/admin/donation-statistics")
@roles_required("admin")
def donation_statistics():
    return success_response("Monthly donation statistics loaded.", [
        {
            "month": start.strftime("%Y-%m"),
            "donations": Donation.query.filter(Donation.donation_date >= start, Donation.donation_date < next_month).count(),
            "approved": Donation.query.filter(
                Donation.donation_date >= start,
                Donation.donation_date < next_month,
                Donation.approval_status == "approved",
            ).count(),
        }
        for start, next_month in _month_windows(12)
    ])


@bp.get("/admin/request-statistics")
@roles_required("admin")
def request_statistics():
    counts = db.session.query(BloodRequest.status, func.count(BloodRequest.id)).group_by(BloodRequest.status).all()
    return success_response("Request statistics loaded.", [{"status": status, "count": count} for status, count in counts])


@bp.get("/admin/inventory-statistics")
@roles_required("admin")
def inventory_statistics():
    return success_response("Component-specific inventory statistics loaded.", stock_by_group_component())


@bp.get("/admin/reports")
@roles_required("admin")
def reports():
    start, end = _date_range()
    start_at = datetime.combine(start, datetime.min.time(), tzinfo=timezone.utc)
    end_at = datetime.combine(end + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc)
    donation_count = Donation.query.filter(Donation.donation_date >= start, Donation.donation_date <= end).count()
    requests = BloodRequest.query.filter(BloodRequest.created_at >= start_at, BloodRequest.created_at < end_at)
    return success_response("Report generated.", {
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "donations": donation_count,
        "requests": requests.count(),
        "requests_by_status": [
            {"status": status, "count": count}
            for status, count in db.session.query(BloodRequest.status, func.count(BloodRequest.id))
            .filter(BloodRequest.created_at >= start_at, BloodRequest.created_at < end_at)
            .group_by(BloodRequest.status).all()
        ],
    })
