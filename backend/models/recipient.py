from ..extensions import db
from .base import TimestampMixin


class Recipient(TimestampMixin, db.Model):
    __tablename__ = "recipients"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    address = db.Column(db.String(255))
    city = db.Column(db.String(100), index=True)

    user = db.relationship("User", back_populates="recipient")
    requests = db.relationship("BloodRequest", back_populates="recipient")

    def to_dict(self, include_contact=False):
        result = {
            "id": self.id,
            "user_id": self.user_id,
            "full_name": self.user.full_name,
            "city": self.city,
            "created_at": self.created_at.isoformat(),
        }
        if include_contact:
            result.update({"phone": self.user.phone, "email": self.user.email, "address": self.address})
        return result
