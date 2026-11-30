from datetime import date, timedelta

from .helpers import create_admin, login


def _create_batch(client, headers, batch_id, expiry_date):
    return client.post("/api/blood", json={
        "batch_id": batch_id,
        "blood_group": "O+",
        "component_type": "Packed Red Blood Cells",
        "units": 3,
        "collection_date": date.today().isoformat(),
        "expiry_date": expiry_date.isoformat(),
    }, headers=headers)


def test_admin_alert_refresh_is_role_restricted_and_deduplicates_unread_alerts(client, app):
    create_admin(app)
    admin_headers = login(client, "admin@example.test", "AdminPass!234")

    issueable = _create_batch(client, admin_headers, "LOW-STOCK-ALERT", date.today() + timedelta(days=30))
    assert issueable.status_code == 201
    assert client.put(f"/api/blood/{issueable.json['data']['id']}", json={
        "screening_status": "approved",
        "storage_status": "available",
    }, headers=admin_headers).status_code == 200

    quarantined = _create_batch(client, admin_headers, "EXPIRY-ALERT", date.today() + timedelta(days=3))
    assert quarantined.status_code == 201

    assert client.post("/api/admin/alerts/refresh").status_code == 401
    first_refresh = client.post("/api/admin/alerts/refresh", headers=admin_headers)
    assert first_refresh.status_code == 200
    assert first_refresh.json["data"]["notifications_created"] == 2

    second_refresh = client.post("/api/admin/alerts/refresh", headers=admin_headers)
    assert second_refresh.status_code == 200
    assert second_refresh.json["data"]["notifications_created"] == 0

    notifications = client.get("/api/notifications", headers=admin_headers)
    assert notifications.status_code == 200
    assert {item["notification_type"] for item in notifications.json["data"]} == {
        "stock_alert",
        "expiry_alert",
    }
