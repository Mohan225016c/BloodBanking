from datetime import date

from sqlalchemy import func

from ..extensions import db
from ..models import BloodInventory
from ..utils.helpers import audit
from ..utils.responses import ApiError


def issueable_query():
    return BloodInventory.query.filter(
        BloodInventory.screening_status == "approved",
        BloodInventory.storage_status == "available",
        BloodInventory.expiry_date >= date.today(),
        BloodInventory.units > 0,
    )


def stock_by_group_component():
    rows = db.session.query(
        BloodInventory.blood_group,
        BloodInventory.component_type,
        func.sum(BloodInventory.units).label("units"),
    ).filter(
        BloodInventory.screening_status == "approved",
        BloodInventory.storage_status == "available",
        BloodInventory.expiry_date >= date.today(),
        BloodInventory.units > 0,
    ).group_by(BloodInventory.blood_group, BloodInventory.component_type).all()
    return [
        {"blood_group": row.blood_group, "component_type": row.component_type, "units": int(row.units)}
        for row in rows
    ]


def receive_batch(data, actor_id, donation_id=None, pre_screened=False):
    if data["expiry_date"] <= date.today():
        raise ApiError("Expired blood cannot be received into inventory.", 422, {"expiry_date": ["Expiry date must be in the future."]})
    if data["expiry_date"] <= data["collection_date"]:
        raise ApiError("Expiry date must be after collection date.", 422)

    batch = BloodInventory(
        batch_id=data["batch_id"].strip(),
        donation_id=donation_id,
        blood_group=data["blood_group"],
        component_type=data["component_type"],
        units=data["units"],
        collection_date=data["collection_date"],
        expiry_date=data["expiry_date"],
        screening_status="approved" if pre_screened else "pending",
        storage_status="available" if pre_screened else "quarantined",
        created_by=actor_id,
    )
    db.session.add(batch)
    db.session.flush()
    from ..models import InventoryTransaction
    db.session.add(InventoryTransaction(
        batch_id=batch.id,
        donation_id=donation_id,
        actor_id=actor_id,
        transaction_type="receipt",
        units=batch.units,
        balance_after=batch.units,
        reason="Donation batch received; pending qualified screening." if not pre_screened else "Qualified donation approved and received.",
    ))
    audit("inventory_batch_received", "blood_inventory", batch.id, {
        "batch_id": batch.batch_id,
        "blood_group": batch.blood_group,
        "component_type": batch.component_type,
        "units": batch.units,
        "screening_status": batch.screening_status,
    })
    return batch


def review_batch(batch, screening_status=None, storage_status=None):
    if screening_status is not None:
        batch.screening_status = screening_status
        if screening_status != "approved" and batch.storage_status == "available":
            batch.storage_status = "quarantined"
    if storage_status is not None:
        if storage_status == "available" and batch.screening_status != "approved":
            raise ApiError("A batch must pass screening before becoming available.", 409)
        if storage_status == "available" and batch.expiry_date < date.today():
            raise ApiError("Expired blood cannot be made available.", 409)
        if storage_status == "discarded" and batch.units > 0:
            raise ApiError("Discard remaining units through a recorded discard transaction first.", 409)
        batch.storage_status = storage_status
    audit("inventory_batch_reviewed", "blood_inventory", batch.id, {
        "screening_status": batch.screening_status,
        "storage_status": batch.storage_status,
    })
    return batch
