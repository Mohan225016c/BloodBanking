from ..extensions import db
from .base import TimestampMixin


class Hospital(TimestampMixin, db.Model):
    __tablename__ = "hospitals"
    __table_args__ = (
        db.CheckConstraint("verification_status IN ('pending', 'verified', 'rejected')", name="ck_hospitals_verification"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    hospital_name = db.Column(db.String(160), nullable=False)
    registration_number = db.Column(db.String(80), nullable=False, unique=True)
    contact_person = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(254), nullable=False, unique=True)
    phone = db.Column(db.String(24), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(100), nullable=False, index=True)
    verification_status = db.Column(db.String(20), nullable=False, default="pending", index=True)
    verified_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    verified_at = db.Column(db.DateTime(timezone=True))

    user = db.relationship("User", back_populates="hospital", foreign_keys=[user_id])
    verifier = db.relationship("User", foreign_keys=[verified_by])
    requests = db.relationship("BloodRequest", back_populates="hospital")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "hospital_name": self.hospital_name,
            "registration_number": self.registration_number,
            "contact_person": self.contact_person,
            "email": self.email,
            "phone": self.phone,
            "address": self.address,
            "city": self.city,
            "verification_status": self.verification_status,
            "created_at": self.created_at.isoformat(),
        }
