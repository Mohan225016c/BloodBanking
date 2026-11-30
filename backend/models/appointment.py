from ..extensions import db
from .base import TimestampMixin


class Appointment(TimestampMixin, db.Model):
    __tablename__ = "appointments"
    __table_args__ = (
        db.CheckConstraint("status IN ('pending', 'confirmed', 'cancelled', 'completed', 'rejected')", name="ck_appointments_status"),
        db.UniqueConstraint("donor_id", "appointment_date", "appointment_time", name="uq_donor_appointment_slot"),
    )

    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey("donors.id", ondelete="CASCADE"), nullable=False, index=True)
    appointment_date = db.Column(db.Date, nullable=False, index=True)
    appointment_time = db.Column(db.Time, nullable=False)
    donation_center = db.Column(db.String(160), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending", index=True)
    confirmed_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    notes = db.Column(db.String(500))

    donor = db.relationship("Donor", back_populates="appointments")
    confirmer = db.relationship("User", foreign_keys=[confirmed_by])
    donation = db.relationship("Donation", back_populates="appointment", uselist=False)

    def to_dict(self):
        return {
            "id": self.id,
            "donor_id": self.donor_id,
            "donor_name": self.donor.user.full_name,
            "blood_group": self.donor.blood_group,
            "appointment_date": self.appointment_date.isoformat(),
            "appointment_time": self.appointment_time.strftime("%H:%M"),
            "donation_center": self.donation_center,
            "status": self.status,
            "notes": self.notes,
            "created_at": self.created_at.isoformat(),
        }
