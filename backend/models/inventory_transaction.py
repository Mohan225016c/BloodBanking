from ..extensions import db
from .base import TimestampMixin


class InventoryTransaction(TimestampMixin, db.Model):
    __tablename__ = "inventory_transactions"
    __table_args__ = (
        db.CheckConstraint("transaction_type IN ('receipt', 'issue', 'adjustment', 'discard')", name="ck_inventory_tx_type"),
        db.CheckConstraint("units > 0", name="ck_inventory_tx_units"),
    )

    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(db.Integer, db.ForeignKey("blood_inventory.id"), nullable=False, index=True)
    request_id = db.Column(db.Integer, db.ForeignKey("blood_requests.id"), nullable=True, index=True)
    donation_id = db.Column(db.Integer, db.ForeignKey("donations.id"), nullable=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)
    units = db.Column(db.Integer, nullable=False)
    balance_after = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(500), nullable=False)

    batch = db.relationship("BloodInventory", back_populates="transactions")
    blood_request = db.relationship("BloodRequest", back_populates="transactions")
    actor = db.relationship("User")
