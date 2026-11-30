from ..extensions import db
from .base import TimestampMixin


class BloodRequest(TimestampMixin, db.Model):
    __tablename__ = "blood_requests"
    __table_args__ = (
        db.CheckConstraint("blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')", name="ck_requests_blood_group"),
        db.CheckConstraint("component_type IN ('Whole Blood', 'Packed Red Blood Cells', 'Platelets', 'Plasma')", name="ck_requests_component"),
        db.CheckConstraint("required_units > 0", name="ck_requests_units"),
        db.CheckConstraint("priority IN ('routine', 'urgent', 'emergency')", name="ck_requests_priority"),
        db.CheckConstraint("status IN ('pending', 'under_review', 'approved', 'rejected', 'fulfilled')", name="ck_requests_status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(24), nullable=False, unique=True, index=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey("recipients.id"), nullable=True, index=True)
    requested_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    hospital_id = db.Column(db.Integer, db.ForeignKey("hospitals.id"), nullable=False, index=True)
    blood_group = db.Column(db.String(3), nullable=False)
    component_type = db.Column(db.String(40), nullable=False)
    required_units = db.Column(db.Integer, nullable=False)
    priority = db.Column(db.String(16), nullable=False, default="routine")
    patient_reference = db.Column(db.String(80), nullable=False)
    reason = db.Column(db.String(500))
    request_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending", index=True)
    approved_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    compatibility_verified_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    crossmatch_verified_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    released_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    released_at = db.Column(db.DateTime(timezone=True))
    decision_note = db.Column(db.String(500))

    recipient = db.relationship("Recipient", back_populates="requests")
    requester = db.relationship("User", foreign_keys=[requested_by])
    hospital = db.relationship("Hospital", back_populates="requests")
    approver = db.relationship("User", foreign_keys=[approved_by])
    releaser = db.relationship("User", foreign_keys=[released_by])
    transactions = db.relationship("InventoryTransaction", back_populates="blood_request")

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "recipient_id": self.recipient_id,
            "requested_by": self.requested_by,
            "hospital_id": self.hospital_id,
            "hospital_name": self.hospital.hospital_name,
            "blood_group": self.blood_group,
            "component_type": self.component_type,
            "required_units": self.required_units,
            "priority": self.priority,
            "patient_reference": self.patient_reference,
            "reason": self.reason,
            "request_date": self.request_date.isoformat(),
            "status": self.status,
            "decision_note": self.decision_note,
            "released_at": self.released_at.isoformat() if self.released_at else None,
            "created_at": self.created_at.isoformat(),
        }
