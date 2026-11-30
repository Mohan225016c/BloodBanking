from ..extensions import db
from .base import TimestampMixin


class Donor(TimestampMixin, db.Model):
    __tablename__ = "donors"
    __table_args__ = (
        db.CheckConstraint("blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')", name="ck_donors_blood_group"),
        db.CheckConstraint("age IS NULL OR (age >= 18 AND age <= 100)", name="ck_donors_age"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    blood_group = db.Column(db.String(3), nullable=False, index=True)
    age = db.Column(db.SmallInteger)
    gender = db.Column(db.String(32))
    address = db.Column(db.String(255))
    city = db.Column(db.String(100), index=True)
    last_donation_date = db.Column(db.Date, nullable=True)

    user = db.relationship("User", back_populates="donor")
    donations = db.relationship("Donation", back_populates="donor")
    appointments = db.relationship("Appointment", back_populates="donor")

    def to_dict(self, include_contact=False):
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "full_name": self.user.full_name,
            "blood_group": self.blood_group,
            "city": self.city,
            "last_donation_date": self.last_donation_date.isoformat() if self.last_donation_date else None,
        }
        if include_contact:
            data.update({
                "phone": self.user.phone,
                "email": self.user.email,
                "age": self.age,
                "gender": self.gender,
                "address": self.address,
                "created_at": self.created_at.isoformat(),
            })
        return data
