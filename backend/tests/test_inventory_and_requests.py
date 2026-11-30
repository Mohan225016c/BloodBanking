from datetime import date, timedelta

from backend.extensions import db
from backend.models import BloodInventory, InventoryTransaction
from .helpers import create_admin, create_verified_hospital, login, register


def _new_batch(client, admin_headers, units=3, group="O+", component="Packed Red Blood Cells"):
    return client.post("/api/blood", json={
        "batch_id": f"TEST-BATCH-{group}-{component.replace(' ', '')}",
        "blood_group": group,
        "component_type": component,
        "units": units,
        "collection_date": date.today().isoformat(),
        "expiry_date": (date.today() + timedelta(days=30)).isoformat(),
    }, headers=admin_headers)


def test_inventory_stays_quarantined_until_staff_screening_and_release_is_transactional(client, app):
    create_admin(app)
    admin_headers = login(client, "admin@example.test", "AdminPass!234")
    hospital_id = create_verified_hospital(client, admin_headers)
    register(client, "recipient@example.test", role="recipient")
    recipient_headers = login(client, "recipient@example.test")

    batch_response = _new_batch(client, admin_headers)
    assert batch_response.status_code == 201
    batch_id = batch_response.json["data"]["id"]
    assert batch_response.json["data"]["available_units"] == 0
    assert client.get("/api/blood/availability?blood_group=O%2B&component=Packed%20Red%20Blood%20Cells").json["data"] == []

    screened = client.put(f"/api/blood/{batch_id}", json={
        "screening_status": "approved",
        "storage_status": "available",
    }, headers=admin_headers)
    assert screened.status_code == 200
    assert screened.json["data"]["available_units"] == 3

    request_response = client.post("/api/requests", json={
        "hospital_id": hospital_id,
        "blood_group": "O+",
        "component_type": "Packed Red Blood Cells",
        "required_units": 2,
        "patient_reference": "CASE-TEST-2",
    }, headers=recipient_headers)
    assert request_response.status_code == 201
    request_id = request_response.json["data"]["id"]
    assert client.put(f"/api/requests/{request_id}/status", json={"status": "approved"}, headers=admin_headers).status_code == 200

    released = client.post(f"/api/requests/{request_id}/release", json={
        "compatibility_confirmed": True,
        "crossmatch_confirmed": True,
        "physical_release_confirmed": True,
    }, headers=admin_headers)
    assert released.status_code == 200
    assert released.json["data"]["status"] == "fulfilled"
    assert client.post(f"/api/requests/{request_id}/release", json={
        "compatibility_confirmed": True,
        "crossmatch_confirmed": True,
        "physical_release_confirmed": True,
    }, headers=admin_headers).status_code == 409

    with app.app_context():
        db_batch = BloodInventory.query.filter_by(id=batch_id).one()
        assert db_batch.units == 1
        issue_transactions = InventoryTransaction.query.filter_by(request_id=request_id, transaction_type="issue").all()
        assert sum(item.units for item in issue_transactions) == 2


def test_approval_and_release_require_clinical_admin(client, app):
    create_admin(app, clinical=False)
    regular_admin = login(client, "admin@example.test", "AdminPass!234")
    batch = _new_batch(client, regular_admin)
    assert batch.status_code == 201
    assert client.put(f"/api/blood/{batch.json['data']['id']}", json={
        "screening_status": "approved",
        "storage_status": "available",
    }, headers=regular_admin).status_code == 403


def test_blood_groups_and_components_are_never_combined(client, app):
    create_admin(app)
    headers = login(client, "admin@example.test", "AdminPass!234")
    assert _new_batch(client, headers, group="A+", component="Plasma").status_code == 201
    availability = client.get("/api/blood/availability?blood_group=A%2B&component=Platelets")
    assert availability.status_code == 200
    assert availability.json["data"] == []
