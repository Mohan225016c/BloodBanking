from ..extensions import db
from .base import TimestampMixin


class Notification(TimestampMixin, db.Model):
    __tablename__ = "notifications"
    __table_args__ = (
        db.CheckConstraint(
            "notification_type IN ('donation_confirmation', 'appointment_reminder', 'request_confirmation', "
            "'request_approval', 'request_rejection', 'stock_alert', 'expiry_alert', 'general')",
            name="ck_notifications_type",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    notification_type = db.Column(db.String(32), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    message = db.Column(db.String(1000), nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    related_type = db.Column(db.String(32))
    related_id = db.Column(db.Integer)
    read_at = db.Column(db.DateTime(timezone=True))

    user = db.relationship("User")

    def to_dict(self):
        return {
            "id": self.id,
            "notification_type": self.notification_type,
            "title": self.title,
            "message": self.message,
            "is_read": self.is_read,
            "related_type": self.related_type,
            "related_id": self.related_id,
            "created_at": self.created_at.isoformat(),
            "read_at": self.read_at.isoformat() if self.read_at else None,
        }
