import os
from datetime import date, datetime, time, timedelta, timezone

from .app import app
from .extensions import bcrypt, db
from .models import (
    Appointment,
    BloodInventory,
    BloodRequest,
    Donation,
    Donor,
    Hospital,
    InventoryTransaction,
    Recipient,
    User,
)

def _user(name, email, phone, role, password, clinical=False):
    user = User.query.filter_by(email=email).first()
    if user:
        return user
    user = User(
        full_name=name,
        email=email,
        phone=phone,
        password_hash=bcrypt.generate_password_hash(password).decode("utf-8"),
        role=role,
        is_clinical_staff=clinical,
    )
    db.session.add(user)
    db.session.flush()
    return user


def seed():
    environment = (os.getenv("APP_ENV") or os.getenv("FLASK_ENV") or "development").lower()
    if environment in ("prod", "production"):
        raise RuntimeError("The development seed is disabled in production.")
    if os.getenv("ALLOW_DEV_SEED") != "1":
        raise RuntimeError("Set ALLOW_DEV_SEED=1 explicitly to run the development seed.")
    password = os.getenv("DEV_SEED_PASSWORD", "")
    if len(password.encode("utf-8")) < 16 or len(password.encode("utf-8")) > 72:
        raise RuntimeError("DEV_SEED_PASSWORD must be a private password between 16 and 72 UTF-8 bytes.")
    admin_email = os.getenv("DEV_ADMIN_EMAIL", "admin@bloodbank.local").strip().lower()

    with app.app_context():
        admin = _user("Development Administrator", admin_email, "+1 555 010 1000", "admin", password, True)

        donor_records = [
            ("Jordan Rivera", "donor1@bloodbank.local", "+1 555 010 1001", "O+", "North District"),
            ("Morgan Chen", "donor2@bloodbank.local", "+1 555 010 1002", "A-", "Central District"),
            ("Samira Khan", "donor3@bloodbank.local", "+1 555 010 1003", "B+", "North District"),
        ]
        donors = []
        for name, email, phone, group, city in donor_records:
            user = _user(name, email, phone, "donor", password)
            donor = Donor.query.filter_by(user_id=user.id).first()
            if donor is None:
                donor = Donor(user_id=user.id, blood_group=group, city=city)
                db.session.add(donor)
                db.session.flush()
            donors.append(donor)

        recipient_user = _user("Taylor Patient", "recipient@bloodbank.local", "+1 555 010 1004", "recipient", password)
        recipient = Recipient.query.filter_by(user_id=recipient_user.id).first()
        if recipient is None:
            recipient = Recipient(user_id=recipient_user.id, address="Development sample address", city="Central District")
            db.session.add(recipient)
            db.session.flush()

        hospital = Hospital.query.filter_by(registration_number="DEV-HOSP-001").first()
        if hospital is None:
            hospital = Hospital(
                hospital_name="Development General Hospital",
                registration_number="DEV-HOSP-001",
                contact_person="Development Coordinator",
                email="hospital@bloodbank.local",
                phone="+1 555 010 1005",
                address="100 Sample Road",
                city="Central District",
                verification_status="pending",
            )
            db.session.add(hospital)
            db.session.flush()

        appointment = Appointment.query.filter_by(donor_id=donors[0].id).first()
        if appointment is None:
            appointment = Appointment(
                donor_id=donors[0].id,
                appointment_date=date.today() + timedelta(days=7),
                appointment_time=time(10, 30),
                donation_center="Development Donation Center",
                status="pending",
            )
            db.session.add(appointment)
            db.session.flush()

        donation = Donation.query.filter_by(appointment_id=appointment.id).first()
        if donation is None:
            donation = Donation(
                donor_id=donors[0].id,
                appointment_id=appointment.id,
                blood_group=donors[0].blood_group,
                component_type="Whole Blood",
                units=1,
                donation_date=date.today(),
                screening_status="pending",
                approval_status="pending",
                notes="Fictional development fixture; not a medical record.",
                recorded_by=admin.id,
            )
            db.session.add(donation)
            db.session.flush()

        request_record = BloodRequest.query.filter_by(reference="BR-DEV-0001").first()
        if request_record is None:
            request_record = BloodRequest(
                reference="BR-DEV-0001",
                recipient_id=recipient.id,
                requested_by=recipient_user.id,
                hospital_id=hospital.id,
                blood_group="O+",
                component_type="Packed Red Blood Cells",
                required_units=1,
                priority="routine",
                patient_reference="DEV-CASE-001",
                reason="Fictional development fixture only.",
                request_date=date.today(),
                status="pending",
            )
            db.session.add(request_record)

        sample_batches = [
            ("DEV-A-P-RBC", "A+", "Packed Red Blood Cells"),
            ("DEV-B-PLT", "B+", "Platelets"),
            ("DEV-AB-PLASMA", "AB+", "Plasma"),
            ("DEV-O-WB", "O+", "Whole Blood"),
        ]
        for batch_id, group, component in sample_batches:
            batch = BloodInventory.query.filter_by(batch_id=batch_id).first()
            if batch is None:
                batch = BloodInventory(
                    batch_id=batch_id,
                    blood_group=group,
                    component_type=component,
                    units=1,
                    collection_date=date.today(),
                    expiry_date=date.today() + timedelta(days=30),
                    screening_status="pending",
                    storage_status="quarantined",
                    created_by=admin.id,
                )
                db.session.add(batch)
                db.session.flush()
                db.session.add(InventoryTransaction(
                    batch_id=batch.id,
                    actor_id=admin.id,
                    transaction_type="receipt",
                    units=1,
                    balance_after=1,
                    reason="Fictional development fixture; quarantined and not issueable.",
                ))

        db.session.commit()
        print("Development seed complete.")
        print(f"Development admin email: {admin_email}")
        print("Use the private DEV_SEED_PASSWORD value to sign in.")
        print("All sample stock is fictional, quarantined, and unavailable for clinical issue.")


if __name__ == "__main__":
    seed()
