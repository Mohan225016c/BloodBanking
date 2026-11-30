from ..extensions import db
from .base import TimestampMixin


class BloodInventory(TimestampMixin, db.Model):
    __tablename__ = "blood_inventory"
    __table_args__ = (
        db.CheckConstraint("blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')", name="ck_inventory_blood_group"),
        db.CheckConstraint("component_type IN ('Whole Blood', 'Packed Red Blood Cells', 'Platelets', 'Plasma')", name="ck_inventory_component"),
        db.CheckConstraint("units >= 0", name="ck_inventory_units"),
        db.CheckConstraint("screening_status IN ('pending', 'approved', 'rejected')", name="ck_inventory_screening"),
        db.CheckConstraint("storage_status IN ('quarantined', 'available', 'discarded')", name="ck_inventory_storage"),
        db.UniqueConstraint("donation_id", name="uq_inventory_donation"),
        db.Index("ix_inventory_lookup", "blood_group", "component_type", "expiry_date"),
    )

    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(db.String(64), nullable=False, unique=True, index=True)
    donation_id = db.Column(db.Integer, db.ForeignKey("donations.id"), nullable=True)
    blood_group = db.Column(db.String(3), nullable=False)
    component_type = db.Column(db.String(40), nullable=False)
    units = db.Column(db.Integer, nullable=False)
    collection_date = db.Column(db.Date, nullable=False)
    expiry_date = db.Column(db.Date, nullable=False, index=True)
    screening_status = db.Column(db.String(20), nullable=False, default="pending")
    storage_status = db.Column(db.String(20), nullable=False, default="quarantined")
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    donation = db.relationship("Donation", back_populates="inventory_batch")
    transactions = db.relationship("InventoryTransaction", back_populates="batch")
    creator = db.relationship("User", foreign_keys=[created_by])

    @property
    def issueable_units(self):
        from datetime import date

        if self.screening_status != "approved" or self.storage_status != "available" or self.expiry_date < date.today():
            return 0
        return self.units

    def to_dict(self):
        return {
            "id": self.id,
            "batch_id": self.batch_id,
            "blood_group": self.blood_group,
            "component_type": self.component_type,
            "units": self.units,
            "available_units": self.issueable_units,
            "collection_date": self.collection_date.isoformat(),
            "expiry_date": self.expiry_date.isoformat(),
            "screening_status": self.screening_status,
            "storage_status": self.storage_status,
            "availability_status": "available" if self.issueable_units else "unavailable",
            "created_at": self.created_at.isoformat(),
        }
