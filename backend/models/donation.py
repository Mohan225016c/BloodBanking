from ..extensions import db
from .base import TimestampMixin


class Donation(TimestampMixin, db.Model):
    __tablename__ = "donations"
    __table_args__ = (
        db.CheckConstraint("blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')", name="ck_donations_blood_group"),
        db.CheckConstraint("units > 0", name="ck_donations_units"),
        db.CheckConstraint("screening_status IN ('pending', 'approved', 'rejected')", name="ck_donations_screening"),
        db.CheckConstraint("approval_status IN ('pending', 'approved', 'rejected')", name="ck_donations_approval"),
        db.CheckConstraint("component_type IN ('Whole Blood', 'Packed Red Blood Cells', 'Platelets', 'Plasma')", name="ck_donations_component"),
    )

    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey("donors.id"), nullable=False, index=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id"), nullable=True, unique=True)
    blood_group = db.Column(db.String(3), nullable=False)
    component_type = db.Column(db.String(40), nullable=False)
    units = db.Column(db.Integer, nullable=False)
    donation_date = db.Column(db.Date, nullable=False)
    screening_status = db.Column(db.String(20), nullable=False, default="pending")
    approval_status = db.Column(db.String(20), nullable=False, default="pending")
    notes = db.Column(db.String(1000))
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    screened_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    approved_by = db.Column(db.Integer, db.ForeignKey("users.id"))

    donor = db.relationship("Donor", back_populates="donations")
    appointment = db.relationship("Appointment", back_populates="donation")
    inventory_batch = db.relationship("BloodInventory", back_populates="donation", uselist=False)
    recorder = db.relationship("User", foreign_keys=[recorded_by])
    screener = db.relationship("User", foreign_keys=[screened_by])
    approver = db.relationship("User", foreign_keys=[approved_by])

    def to_dict(self):
        return {
            "id": self.id,
            "donor_id": self.donor_id,
            "donor_name": self.donor.user.full_name,
            "appointment_id": self.appointment_id,
            "blood_group": self.blood_group,
            "component_type": self.component_type,
            "units": self.units,
            "donation_date": self.donation_date.isoformat(),
            "screening_status": self.screening_status,
            "approval_status": self.approval_status,
            "notes": self.notes,
            "created_at": self.created_at.isoformat(),
        }
