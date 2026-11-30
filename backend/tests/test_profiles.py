from datetime import date, timedelta
from io import BytesIO

from PIL import Image

from backend.extensions import db
from backend.models import Donor, Hospital, Recipient, User
from .helpers import login, register


def test_donor_can_edit_profile_without_changing_role_or_email(client, app):
    register(client, "editable-donor@example.test", role="donor")
    headers = login(client, "editable-donor@example.test")
    response = client.put("/api/auth/profile", json={
        "full_name": "Updated Donor",
        "phone": "+1 555 555 0180",
        "gender": "prefer_not_to_say",
        "date_of_birth": "1994-06-10",
        "address": "10 Sample Avenue",
        "city": "Hyderabad",
        "state": "Telangana",
        "pincode": "500001",
        "blood_group": "B+",
    }, headers=headers)
    assert response.status_code == 200
    profile = client.get("/api/auth/profile", headers=headers).json["data"]
    assert profile["full_name"] == "Updated Donor"
    assert profile["email"] == "editable-donor@example.test"
    assert profile["role"] == "donor"
    assert profile["gender"] == "prefer_not_to_say"
    assert profile["date_of_birth"] == "1994-06-10"
    assert profile["city"] == "Hyderabad"
    assert profile["blood_group"] == "B+"

    role_change = client.put("/api/auth/profile", json={"role": "admin"}, headers=headers)
    email_change = client.put("/api/auth/profile", json={"email": "new@example.test"}, headers=headers)
    future_dob = client.put("/api/auth/profile", json={
        "date_of_birth": (date.today() + timedelta(days=1)).isoformat(),
    }, headers=headers)
    assert role_change.status_code == 422
    assert email_change.status_code == 422
    assert future_dob.status_code == 422

    with app.app_context():
        user = User.query.filter_by(email="editable-donor@example.test").one()
        donor = Donor.query.filter_by(user_id=user.id).one()
        assert user.city == "Hyderabad"
        assert user.state == "Telangana"
        assert donor.city == "Hyderabad"
        assert donor.blood_group == "B+"


def test_recipient_and_hospital_profile_fields_sync_to_existing_role_records(client, app):
    register(client, "editable-recipient@example.test", role="recipient")
    recipient_headers = login(client, "editable-recipient@example.test")
    recipient_update = client.put("/api/auth/profile", json={
        "address": "1 Care Road",
        "city": "Hyderabad",
        "state": "Telangana",
        "pincode": "500002",
    }, headers=recipient_headers)
    assert recipient_update.status_code == 200

    register(
        client,
        "editable-hospital@example.test",
        role="hospital",
        hospital_name="Existing Hospital",
        registration_number="EDITABLE-001",
        contact_person="Hospital Contact",
        address="2 Care Road",
        city="Hyderabad",
    )
    hospital_headers = login(client, "editable-hospital@example.test")
    hospital_update = client.put("/api/auth/profile", json={
        "phone": "+1 555 555 0181",
        "address": "3 Care Road",
        "city": "Secunderabad",
        "state": "Telangana",
        "pincode": "500003",
    }, headers=hospital_headers)
    assert hospital_update.status_code == 200

    with app.app_context():
        recipient_user = User.query.filter_by(email="editable-recipient@example.test").one()
        hospital_user = User.query.filter_by(email="editable-hospital@example.test").one()
        recipient = Recipient.query.filter_by(user_id=recipient_user.id).one()
        hospital = Hospital.query.filter_by(user_id=hospital_user.id).one()
        assert recipient.city == "Hyderabad"
        assert hospital.city == "Secunderabad"
        assert hospital.phone == "+1 555 555 0181"
        assert hospital.address == "3 Care Road"


def test_profile_photo_upload_validates_contents_and_replaces_previous_file(client, app, tmp_path):
    register(client, "photo-donor@example.test", role="donor")
    headers = login(client, "photo-donor@example.test")
    app.config["PROFILE_UPLOAD_FOLDER"] = str(tmp_path)

    def jpeg_upload(color):
        image_buffer = BytesIO()
        Image.new("RGB", (48, 48), color).save(image_buffer, format="JPEG")
        image_buffer.seek(0)
        return image_buffer

    first = client.post(
        "/api/auth/profile/photo",
        data={"photo": (jpeg_upload("red"), "profile.jpg")},
        headers=headers,
        content_type="multipart/form-data",
    )
    assert first.status_code == 200
    first_path = first.json["data"]["profile_photo"]
    first_file = tmp_path / first_path.rsplit("/", 1)[-1]
    assert first_file.is_file()
    assert client.get(first_path).status_code == 200

    invalid = client.post(
        "/api/auth/profile/photo",
        data={"photo": (BytesIO(b"not an image"), "fake.jpg")},
        headers=headers,
        content_type="multipart/form-data",
    )
    assert invalid.status_code == 422

    second = client.post(
        "/api/auth/profile/photo",
        data={"photo": (jpeg_upload("blue"), "new-photo.jpg")},
        headers=headers,
        content_type="multipart/form-data",
    )
    assert second.status_code == 200
    assert second.json["data"]["profile_photo"] != first_path
    assert not first_file.exists()

    with app.app_context():
        user = User.query.filter_by(email="photo-donor@example.test").one()
        assert user.profile_photo == second.json["data"]["profile_photo"]


def test_profile_photo_requires_authentication(client):
    response = client.post(
        "/api/auth/profile/photo",
        data={"photo": (BytesIO(b"not an image"), "profile.jpg")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 401
