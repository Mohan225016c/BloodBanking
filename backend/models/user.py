from ..extensions import db
from .base import TimestampMixin


class User(TimestampMixin, db.Model):
    __tablename__ = "users"
    __table_args__ = (
        db.CheckConstraint("role IN ('admin', 'donor', 'recipient', 'hospital')", name="ck_users_role"),
    )

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(254), nullable=False, unique=True, index=True)
    phone = db.Column(db.String(24), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    is_clinical_staff = db.Column(db.Boolean, nullable=False, default=False)
    profile_photo = db.Column(db.String(255))
    gender = db.Column(db.String(32))
    date_of_birth = db.Column(db.Date)
    address = db.Column(db.String(255))
    city = db.Column(db.String(100))
    state = db.Column(db.String(100))
    pincode = db.Column(db.String(12))

    donor = db.relationship("Donor", back_populates="user", uselist=False, cascade="all, delete-orphan")
    recipient = db.relationship("Recipient", back_populates="user", uselist=False, cascade="all, delete-orphan")
    hospital = db.relationship(
        "Hospital",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        foreign_keys="Hospital.user_id",
    )

    def to_dict(self):
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "role": self.role,
            "is_active": self.is_active,
            "profile_photo": self.profile_photo,
            "gender": self.gender,
            "date_of_birth": self.date_of_birth.isoformat() if self.date_of_birth else None,
            "address": self.address,
            "city": self.city,
            "state": self.state,
            "pincode": self.pincode,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
