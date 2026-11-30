from datetime import date

from flask import Blueprint, current_app, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy import func

from ..extensions import db
from ..models import BloodInventory, InventoryTransaction, User
from ..services.inventory_service import issueable_query, receive_batch, review_batch
from ..utils.decorators import clinical_staff_required, roles_required
from ..utils.helpers import audit, current_user, commit_or_conflict
from ..utils.responses import ApiError, success_response
from ..utils.validators import InventoryCreateSchema, InventoryDiscardSchema, InventoryUpdateSchema, parse_body

bp = Blueprint("inventory", __name__)


@bp.get("/blood")
@jwt_required(optional=True)
def list_blood():
    include_unavailable = request.args.get("include_unavailable", "").lower() == "true"
    if include_unavailable:
        identity = get_jwt_identity()
        user = db.session.get(User, int(identity)) if identity else None
        if user is None or user.role != "admin":
            raise ApiError("Only administrators can view quarantined or expired stock.", 403)
        query = BloodInventory.query
    else:
        query = issueable_query()
    blood_group = request.args.get("blood_group")
    component = request.args.get("component_type") or request.args.get("component")
    if blood_group:
        query = query.filter(BloodInventory.blood_group == blood_group.upper())
    if component:
        query = query.filter(BloodInventory.component_type == component)
    batches = query.order_by(BloodInventory.expiry_date, BloodInventory.id).limit(500).all()
    return success_response("Blood inventory loaded.", [batch.to_dict() for batch in batches])


@bp.get("/blood/availability")
def blood_availability():
    query = db.session.query(
        BloodInventory.blood_group,
        BloodInventory.component_type,
        func.sum(BloodInventory.units).label("units"),
    ).filter(
        BloodInventory.screening_status == "approved",
        BloodInventory.storage_status == "available",
        BloodInventory.expiry_date >= date.today(),
        BloodInventory.units > 0,
    )
    blood_group = request.args.get("blood_group")
    component = request.args.get("component_type") or request.args.get("component")
    if blood_group:
        query = query.filter(BloodInventory.blood_group == blood_group.strip().upper())
    if component:
        query = query.filter(BloodInventory.component_type == component)
    rows = query.group_by(BloodInventory.blood_group, BloodInventory.component_type).all()
    return success_response("Current screened availability loaded.", [
        {"blood_group": row.blood_group, "component_type": row.component_type, "units": int(row.units)}
        for row in rows
    ])


@bp.get("/blood/low-stock")
@roles_required("admin")
def low_stock():
    threshold_value = request.args.get("threshold")
    try:
        threshold = int(threshold_value) if threshold_value is not None else current_app.config["LOW_STOCK_THRESHOLD"]
    except ValueError as exc:
        raise ApiError("threshold must be a positive integer.", 422) from exc
    if threshold <= 0:
        raise ApiError("threshold must be a positive integer.", 422)
    rows = db.session.query(
        BloodInventory.blood_group,
        BloodInventory.component_type,
        func.sum(BloodInventory.units).label("units"),
    ).filter(
        BloodInventory.screening_status == "approved",
        BloodInventory.storage_status == "available",
        BloodInventory.expiry_date >= date.today(),
    ).group_by(BloodInventory.blood_group, BloodInventory.component_type).having(
        func.sum(BloodInventory.units) <= threshold
    ).all()
    return success_response("Low-stock summary loaded.", [
        {"blood_group": row.blood_group, "component_type": row.component_type, "units": int(row.units), "threshold": threshold}
        for row in rows
    ])


@bp.get("/blood/expired")
@roles_required("admin")
def expired_stock():
    batches = BloodInventory.query.filter(BloodInventory.expiry_date < date.today()).order_by(BloodInventory.expiry_date).all()
    return success_response("Expired stock loaded.", [batch.to_dict() for batch in batches])


@bp.get("/blood/<int:batch_id>")
@jwt_required(optional=True)
def get_blood_batch(batch_id):
    batch = db.session.get(BloodInventory, batch_id)
    if batch is None:
        raise ApiError("Blood batch not found.", 404)
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity)) if identity else None
    if batch.issueable_units <= 0 and (user is None or user.role != "admin"):
        raise ApiError("This batch is not available for public lookup.", 404)
    return success_response("Blood batch loaded.", batch.to_dict())


@bp.post("/blood")
@roles_required("admin")
def add_blood_batch():
    data = parse_body(InventoryCreateSchema)
    batch = receive_batch(data, current_user().id)
    commit_or_conflict()
    return success_response("Blood batch received into quarantine pending qualified screening.", batch.to_dict(), 201)


@bp.put("/blood/<int:batch_id>")
@clinical_staff_required
def update_blood_batch(batch_id):
    batch = db.session.get(BloodInventory, batch_id)
    if batch is None:
        raise ApiError("Blood batch not found.", 404)
    data = parse_body(InventoryUpdateSchema)
    if not data:
        raise ApiError("Provide screening_status or storage_status.", 422)
    review_batch(batch, **data)
    commit_or_conflict()
    return success_response("Blood batch review updated.", batch.to_dict())


@bp.delete("/blood/<int:batch_id>")
@clinical_staff_required
def delete_blood_batch(batch_id):
    batch = db.session.get(BloodInventory, batch_id)
    if batch is None:
        raise ApiError("Blood batch not found.", 404)
    raise ApiError("Inventory batches are immutable audit records; discard units rather than deleting the batch.", 409)


@bp.post("/blood/<int:batch_id>/discard")
@clinical_staff_required
def discard_blood_units(batch_id):
    batch = db.session.execute(
        db.select(BloodInventory).where(BloodInventory.id == batch_id).with_for_update()
    ).scalar_one_or_none()
    if batch is None:
        raise ApiError("Blood batch not found.", 404)
    data = parse_body(InventoryDiscardSchema)
    if data["units"] > batch.units:
        raise ApiError("Discard quantity exceeds the batch balance.", 409)
    batch.units -= data["units"]
    if batch.units == 0:
        batch.storage_status = "discarded"
    db.session.add(InventoryTransaction(
        batch_id=batch.id,
        actor_id=current_user().id,
        transaction_type="discard",
        units=data["units"],
        balance_after=batch.units,
        reason=data["reason"].strip(),
    ))
    audit("inventory_units_discarded", "blood_inventory", batch.id, {
        "batch_id": batch.batch_id,
        "units": data["units"],
        "balance_after": batch.units,
    })
    db.session.commit()
    return success_response("Discard recorded.", batch.to_dict())
