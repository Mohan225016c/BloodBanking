from datetime import date, timedelta

from .helpers import create_admin, login, register


def test_donor_appointment_booking_and_duplicate_slot_validation(client):
    register(client, "appointment@example.test", blood_group="AB+")
    donor_headers = login(client, "appointment@example.test")
    payload = {
        "appointment_date": (date.today() + timedelta(days=2)).isoformat(),
        "appointment_time": "10:30:00",
        "donation_center": "Central Blood Center",
    }
    assert client.post("/api/appointments", json=payload, headers=donor_headers).status_code == 201
    duplicate = client.post("/api/appointments", json=payload, headers=donor_headers)
    assert duplicate.status_code == 409
    assert len(client.get("/api/appointments", headers=donor_headers).json["data"]) == 1


def test_donation_is_not_inventory_until_staff_approves_screening(client, app):
    create_admin(app)
    admin_headers = login(client, "admin@example.test", "AdminPass!234")
    register(client, "donation@example.test", blood_group="B-")
    donor_headers = login(client, "donation@example.test")
    donor_profile = client.get("/api/auth/profile", headers=donor_headers)
    donor_id = donor_profile.json["data"]["donor"]["id"]

    donation = client.post("/api/donations", json={
        "donor_id": donor_id,
        "blood_group": "B-",
        "component_type": "Whole Blood",
        "units": 1,
        "donation_date": date.today().isoformat(),
    }, headers=admin_headers)
    assert donation.status_code == 201
    donation_id = donation.json["data"]["id"]
    assert client.get("/api/blood/availability?blood_group=B-&component=Whole%20Blood").json["data"] == []

    reviewed = client.put(f"/api/donations/{donation_id}", json={
        "screening_status": "approved",
        "approval_status": "approved",
        "expiry_date": (date.today() + timedelta(days=20)).isoformat(),
    }, headers=admin_headers)
    assert reviewed.status_code == 200
    inventory = client.get("/api/blood/availability?blood_group=B-&component=Whole%20Blood")
    assert inventory.json["data"][0]["units"] == 1
