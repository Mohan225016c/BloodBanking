from datetime import date, timedelta

from backend.extensions import db
from backend.models import BloodInventory, Donor, TokenBlocklist, User
from .helpers import create_admin, login, register


def test_registration_hashes_password_and_login_returns_frontend_token(client, app):
    response = register(client, "donor@example.test")
    assert response.status_code == 201
    assert response.json["success"] is True

    with app.app_context():
        user = User.query.filter_by(email="donor@example.test").one()
        assert user.password_hash != "StrongPass!234"
        assert user.role == "donor"
        assert Donor.query.filter_by(user_id=user.id).one().blood_group == "O+"

    headers = login(client, "donor@example.test")
    profile = client.get("/api/auth/profile", headers=headers)
    assert profile.status_code == 200
    assert profile.json["data"]["role"] == "donor"


def test_duplicate_registration_and_password_confirmation_are_rejected(client):
    assert register(client, "duplicate@example.test").status_code == 201
    duplicate = register(client, "duplicate@example.test")
    assert duplicate.status_code == 409
    mismatch = client.post("/api/auth/register", json={
        "full_name": "Another User",
        "email": "another@example.test",
        "phone": "+1 555 555 0100",
        "password": "StrongPass!234",
        "confirm_password": "OtherPass!234",
        "role": "donor",
    })
    assert mismatch.status_code == 422


def test_donor_registration_requires_blood_group(client):
    payload = {
        "full_name": "Missing Blood Group",
        "email": "missing-group@example.test",
        "phone": "+1 555 555 0100",
        "password": "StrongPass!234",
        "role": "donor",
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 422
    assert "blood_group" in response.json["errors"]


def test_logout_revokes_access_token(client, app):
    register(client, "logout@example.test")
    headers = login(client, "logout@example.test")
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/profile", headers=headers).status_code == 401
    with app.app_context():
        assert TokenBlocklist.query.count() == 1


def test_password_change_requires_current_password_and_updates_login(client):
    register(client, "password-change@example.test")
    headers = login(client, "password-change@example.test")
    changed = client.put(
        "/api/auth/change-password",
        json={"current_password": "StrongPass!234", "new_password": "AnotherStrong!567"},
        headers=headers,
    )
    assert changed.status_code == 200
    assert client.post("/api/auth/login", json={
        "email": "password-change@example.test",
        "password": "StrongPass!234",
    }).status_code == 401
    assert client.post("/api/auth/login", json={
        "email": "password-change@example.test",
        "password": "AnotherStrong!567",
    }).status_code == 200


def test_admin_registration_is_forbidden_and_roles_are_loaded_from_database(client, app):
    payload = {
        "full_name": "Fake Admin",
        "email": "fake-admin@example.test",
        "phone": "+1 555 555 0100",
        "password": "StrongPass!234",
        "role": "admin",
    }
    assert client.post("/api/auth/register", json=payload).status_code == 403
    admin_id = create_admin(app, clinical=False)
    with app.app_context():
        db.session.add(BloodInventory(
            batch_id="ADMIN-DASHBOARD-ALERT",
            blood_group="A+",
            component_type="Plasma",
            units=app.config["LOW_STOCK_THRESHOLD"],
            collection_date=date.today(),
            expiry_date=date.today() + timedelta(days=3),
            screening_status="approved",
            storage_status="available",
            created_by=admin_id,
        ))
        db.session.commit()
    headers = login(client, "admin@example.test", "AdminPass!234")
    profile = client.get("/api/auth/profile", headers=headers)
    assert profile.status_code == 200
    assert profile.json["data"]["is_clinical_staff"] is False
    dashboard = client.get("/api/admin/dashboard", headers=headers)
    assert dashboard.status_code == 200
    assert dashboard.json["data"]["total_users"] == 1
    assert dashboard.json["data"]["total_units"] == app.config["LOW_STOCK_THRESHOLD"]
    assert dashboard.json["data"]["low_stock_alerts"][0]["blood_group"] == "A+"
    assert dashboard.json["data"]["expiring_batches"][0]["batch_id"] == "ADMIN-DASHBOARD-ALERT"
    report = client.get(
        f"/api/admin/reports?start_date={date.today().isoformat()}&end_date={date.today().isoformat()}",
        headers=headers,
    )
    assert report.status_code == 200
    assert report.json["data"]["donations"] == 0
    assert report.json["data"]["requests"] == 0
    assert report.json["data"]["requests_by_status"] == []


def test_hospital_registration_creates_pending_profile_and_dashboard(client):
    response = register(
        client,
        "hospital-user@example.test",
        role="hospital",
        hospital_name="Example Hospital",
        registration_number="EXAMPLE-001",
        contact_person="Hospital Contact",
        address="1 Main Street",
        city="Example City",
    )
    assert response.status_code == 201
    headers = login(client, "hospital-user@example.test")
    profile = client.get("/api/auth/profile", headers=headers)
    assert profile.status_code == 200
    assert profile.json["data"]["hospital"]["verification_status"] == "pending"
    dashboard = client.get("/api/dashboard/hospital", headers=headers)
    assert dashboard.status_code == 200
    assert dashboard.json["data"]["total_requests"] == 0
