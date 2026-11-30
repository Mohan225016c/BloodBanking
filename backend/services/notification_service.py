from datetime import date, timedelta

from sqlalchemy import desc

from ..extensions import db
from ..models import BloodInventory, Notification, User
from ..utils.helpers import current_user
from ..utils.responses import ApiError


def list_notifications(user_id=None):
    user = current_user()
    if user.role != "admin":
        if user_id is not None and user_id != user.id:
            raise ApiError("You cannot access another user's notifications.", 403)
        user_id = user.id
    query = Notification.query
    if user_id is not None:
        query = query.filter_by(user_id=user_id)
    return query.order_by(desc(Notification.created_at)).limit(200).all()


def mark_notification_read(notification_id):
    notification = db.session.get(Notification, notification_id)
    if notification is None:
        raise ApiError("Notification not found.", 404)
    user = current_user()
    if notification.user_id != user.id and user.role != "admin":
        raise ApiError("You cannot access another user's notification.", 403)
    from .base import utc_now
    notification.is_read = True
    notification.read_at = utc_now()
    db.session.commit()
    return notification


def delete_notification(notification_id):
    notification = db.session.get(Notification, notification_id)
    if notification is None:
        raise ApiError("Notification not found.", 404)
    user = current_user()
    if notification.user_id != user.id and user.role != "admin":
        raise ApiError("You cannot delete another user's notification.", 403)
    db.session.delete(notification)
    db.session.commit()


def refresh_inventory_alerts():
    from flask import current_app

    admins = User.query.filter_by(role="admin", is_active=True).all()
    threshold = current_app.config["LOW_STOCK_THRESHOLD"]
    alerts = []
    stock_rows = db.session.query(
        BloodInventory.blood_group,
        BloodInventory.component_type,
        db.func.sum(BloodInventory.units).label("units"),
    ).filter(
        BloodInventory.screening_status == "approved",
        BloodInventory.storage_status == "available",
        BloodInventory.expiry_date >= date.today(),
        BloodInventory.units > 0,
    ).group_by(BloodInventory.blood_group, BloodInventory.component_type).all()
    for row in stock_rows:
        if row.units <= threshold:
            title = f"Low stock: {row.blood_group} {row.component_type}"
            alerts.append(("stock_alert", title, f"{int(row.units)} issueable unit(s); configured threshold is {threshold}.", "blood_inventory", None))

    soon = BloodInventory.query.filter(
        BloodInventory.expiry_date >= date.today(),
        BloodInventory.expiry_date <= date.today() + timedelta(days=7),
        BloodInventory.units > 0,
    ).all()
    for batch in soon:
        title = f"Expiry approaching: {batch.batch_id}"
        alerts.append((
            "expiry_alert",
            title,
            f"Batch {batch.batch_id} expires on {batch.expiry_date.isoformat()}; staff review required.",
            "blood_inventory",
            batch.id,
        ))

    created = 0
    for admin in admins:
        for kind, title, message, related_type, related_id in alerts:
            existing = Notification.query.filter_by(
                user_id=admin.id,
                notification_type=kind,
                title=title,
                is_read=False,
            ).first()
            if existing is None:
                db.session.add(Notification(
                    user_id=admin.id,
                    notification_type=kind,
                    title=title,
                    message=message,
                    related_type=related_type,
                    related_id=related_id,
                ))
                created += 1
    db.session.commit()
    return created
