from flask import Blueprint, request

from ..utils.helpers import current_user
from ..services.notification_service import (
    delete_notification,
    list_notifications,
    mark_notification_read,
    refresh_inventory_alerts,
)
from ..utils.decorators import authenticated, roles_required
from ..utils.responses import ApiError, success_response

bp = Blueprint("notifications", __name__)


@bp.get("/notifications")
@authenticated
def get_notifications():
    user_id = request.args.get("user_id")
    if user_id is not None:
        try:
            user_id = int(user_id)
        except ValueError as exc:
            raise ApiError("user_id must be an integer.", 422) from exc
    if user_id is not None and current_user().role != "admin" and user_id != current_user().id:
        raise ApiError("You cannot access another user's notifications.", 403)
    records = list_notifications(user_id)
    return success_response("Notifications loaded.", [item.to_dict() for item in records])


@bp.put("/notifications/<int:notification_id>/read")
@authenticated
def read_notification(notification_id):
    notification = mark_notification_read(notification_id)
    return success_response("Notification marked as read.", notification.to_dict())


@bp.delete("/notifications/<int:notification_id>")
@authenticated
def remove_notification(notification_id):
    delete_notification(notification_id)
    return success_response("Notification deleted.")


@bp.post("/admin/alerts/refresh")
@roles_required("admin")
def refresh_alerts():
    created = refresh_inventory_alerts()
    return success_response("Inventory alerts refreshed.", {"notifications_created": created})
