from .helpers import create_admin, create_verified_hospital, login, register


def test_donor_can_manage_own_profile_but_not_other_donor_contacts(client):
    register(client, "first@example.test", blood_group="A+")
    first_headers = login(client, "first@example.test")
    first = client.get("/api/auth/profile", headers=first_headers)
    assert first.status_code == 200

    register(client, "second@example.test", blood_group="O-")
    second_headers = login(client, "second@example.test")
    second = client.get("/api/auth/profile", headers=second_headers)
    assert second.status_code == 200
    second_id = second.json["data"]["donor"]["id"]

    denied = client.get(f"/api/donors/{second_id}", headers=first_headers)
    assert denied.status_code == 403
    reassignment = client.put(
        f"/api/donors/{first.json['data']['donor']['id']}",
        json={"user_id": second.json["data"]["id"], "blood_group": "B+"},
        headers=first_headers,
    )
    assert reassignment.status_code == 422
    updated = client.put(
        f"/api/donors/{first.json['data']['donor']['id']}",
        json={"blood_group": "B+", "city": "New City"},
        headers=first_headers,
    )
    assert updated.status_code == 200
    assert updated.json["data"]["blood_group"] == "B+"


def test_recipient_update_cannot_reassign_profile_owner(client):
    register(client, "recipient-first@example.test", role="recipient")
    first_headers = login(client, "recipient-first@example.test")
    first = client.get("/api/auth/profile", headers=first_headers).json["data"]

    register(client, "recipient-second@example.test", role="recipient")
    second_headers = login(client, "recipient-second@example.test")
    second = client.get("/api/auth/profile", headers=second_headers).json["data"]

    response = client.put(
        f"/api/recipients/{first['recipient']['id']}",
        json={"user_id": second["id"], "city": "Changed City"},
        headers=first_headers,
    )
    assert response.status_code == 422
    own_profile = client.get(f"/api/recipients/{first['recipient']['id']}", headers=first_headers)
    assert own_profile.status_code == 200
    assert own_profile.json["data"]["user_id"] == first["id"]


def test_hospital_must_be_verified_before_request_workflow(client, app):
    admin_id = create_admin(app)
    admin_headers = login(client, "admin@example.test", "AdminPass!234")
    hospital_id = create_verified_hospital(client, admin_headers)
    assert client.get("/api/hospitals", headers=admin_headers).status_code == 200
    hospital = client.get(f"/api/hospitals/{hospital_id}", headers=admin_headers)
    assert hospital.json["data"]["verification_status"] == "verified"

    register(client, "recipient@example.test", role="recipient")
    recipient_headers = login(client, "recipient@example.test")
    response = client.post("/api/requests", json={
        "hospital_id": hospital_id,
        "blood_group": "O+",
        "component_type": "Packed Red Blood Cells",
        "required_units": 1,
        "priority": "routine",
        "patient_reference": "CASE-TEST-1",
    }, headers=recipient_headers)
    assert response.status_code == 201
    assert response.json["data"]["requested_by"] != admin_id


def test_unverified_hospital_cannot_submit_blood_request(client, app):
    create_admin(app)
    admin_headers = login(client, "admin@example.test", "AdminPass!234")
    pending = client.post("/api/hospitals", json={
        "hospital_name": "Pending Hospital",
        "registration_number": "TEST-HOSP-PENDING",
        "contact_person": "Coordinator",
        "email": "pending-hospital@example.test",
        "phone": "+1 555 555 0199",
        "address": "2 Test Street",
        "city": "Example City",
    }, headers=admin_headers)
    assert pending.status_code == 201
    register(client, "pending-recipient@example.test", role="recipient")
    recipient_headers = login(client, "pending-recipient@example.test")
    response = client.post("/api/requests", json={
        "hospital_id": pending.json["data"]["id"],
        "blood_group": "O+",
        "component_type": "Plasma",
        "required_units": 1,
        "patient_reference": "CASE-PENDING-1",
    }, headers=recipient_headers)
    assert response.status_code == 403
