from .helpers import login, register


def test_admin_endpoints_require_admin_role(client):
    register(client, "not-admin@example.test")
    headers = login(client, "not-admin@example.test")
    assert client.get("/api/admin/dashboard").status_code == 401
    assert client.get("/api/admin/dashboard", headers=headers).status_code == 403


def test_notification_is_private_to_its_owner(client, app):
    from backend.extensions import db
    from backend.models import Notification, User

    register(client, "owner@example.test")
    owner_headers = login(client, "owner@example.test")
    register(client, "visitor@example.test")
    visitor_headers = login(client, "visitor@example.test")
    with app.app_context():
        owner = User.query.filter_by(email="owner@example.test").one()
        notification = Notification(
            user_id=owner.id,
            notification_type="general",
            title="Private",
            message="Private test notice",
        )
        db.session.add(notification)
        db.session.commit()
        notification_id = notification.id
    assert client.put(f"/api/notifications/{notification_id}/read", headers=visitor_headers).status_code == 403
    assert client.put(f"/api/notifications/{notification_id}/read", headers=owner_headers).status_code == 200


def test_verified_hospital_directory_exposes_only_verified_public_fields(client, app):
    from backend.extensions import db
    from backend.models import Hospital
    from .helpers import create_admin, create_verified_hospital

    create_admin(app)
    admin_headers = login(client, "admin@example.test", "AdminPass!234")
    verified_id = create_verified_hospital(client, admin_headers)
    pending = client.post("/api/hospitals", json={
        "hospital_name": "Pending Hospital",
        "registration_number": "PENDING-001",
        "contact_person": "Private Contact",
        "email": "pending-hospital@example.test",
        "phone": "+1 555 555 0110",
        "address": "2 Test Road",
        "city": "Example City",
    }, headers=admin_headers)
    assert pending.status_code == 201

    response = client.get("/api/hospitals/verified")
    assert response.status_code == 200
    assert [hospital["id"] for hospital in response.json["data"]] == [verified_id]
    assert set(response.json["data"][0]) == {"id", "hospital_name", "city"}
