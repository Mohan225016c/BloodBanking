from backend.extensions import bcrypt, db
from backend.models import Donor, Hospital, Recipient, User


def register(client, email, role="donor", **extra):
    payload = {
        "full_name": "Test User",
        "email": email,
        "phone": "+1 555 555 0100",
        "password": "StrongPass!234",
        "confirm_password": "StrongPass!234",
        "role": role,
        "blood_group": "O+" if role == "donor" else None,
    }
    payload.update(extra)
    return client.post("/api/auth/register", json=payload)


def login(client, email, password="StrongPass!234"):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json['access_token']}"}


def create_admin(app, email="admin@example.test", clinical=True):
    with app.app_context():
        user = User(
            full_name="Development Admin",
            email=email,
            phone="+1 555 555 0101",
            password_hash=bcrypt.generate_password_hash("AdminPass!234").decode(),
            role="admin",
            is_clinical_staff=clinical,
        )
        db.session.add(user)
        db.session.commit()
        return user.id


def create_donor_profile(client, headers, blood_group="O+"):
    return client.post("/api/donors", json={"blood_group": blood_group, "city": "Example City"}, headers=headers)


def create_verified_hospital(client, admin_headers):
    response = client.post("/api/hospitals", json={
        "hospital_name": "Example General Hospital",
        "registration_number": "TEST-HOSP-001",
        "contact_person": "Alex Example",
        "email": "hospital@example.test",
        "phone": "+1 555 555 0102",
        "address": "1 Test Street",
        "city": "Example City",
    }, headers=admin_headers)
    assert response.status_code == 201
    hospital_id = response.json["data"]["id"]
    verified = client.put(
        f"/api/hospitals/{hospital_id}",
        json={"verification_status": "verified"},
        headers=admin_headers,
    )
    assert verified.status_code == 200
    return hospital_id
