import re
from datetime import date

from marshmallow import RAISE, Schema, ValidationError, fields, validate, validates_schema
from flask import request

from .responses import ApiError

BLOOD_GROUPS = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")
COMPONENTS = ("Whole Blood", "Packed Red Blood Cells", "Platelets", "Plasma")
ROLES = ("admin", "donor", "recipient", "hospital")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_PATTERN = re.compile(r"^\+?[0-9][0-9 ()-]{6,22}$")


def validate_email(value):
    if not EMAIL_PATTERN.fullmatch(value or ""):
        raise ValidationError("Enter a valid email address.")
    return value.strip().lower()


def validate_phone(value):
    if not PHONE_PATTERN.fullmatch(value or ""):
        raise ValidationError("Enter a valid phone number.")
    return value.strip()


def nonblank(max_length):
    return validate.Length(min=1, max=max_length, error=f"Must be between 1 and {max_length} characters.")


class StrictSchema(Schema):
    class Meta:
        unknown = RAISE


class RegisterSchema(StrictSchema):
    full_name = fields.String(required=True, validate=nonblank(120))
    email = fields.String(required=True, validate=validate_email)
    phone = fields.String(required=True, validate=validate_phone)
    password = fields.String(required=True, validate=validate.Length(min=8, max=72))
    confirm_password = fields.String(load_default=None, allow_none=True)
    role = fields.String(required=True, validate=validate.OneOf(ROLES))
    blood_group = fields.String(load_default=None, allow_none=True, validate=validate.OneOf(BLOOD_GROUPS))
    hospital_name = fields.String(load_default=None, allow_none=True, validate=nonblank(160))
    registration_number = fields.String(load_default=None, allow_none=True, validate=nonblank(80))
    contact_person = fields.String(load_default=None, allow_none=True, validate=nonblank(120))
    address = fields.String(load_default=None, allow_none=True, validate=nonblank(255))
    city = fields.String(load_default=None, allow_none=True, validate=nonblank(100))

    @validates_schema
    def validate_registration(self, data, **kwargs):
        if len(data["password"].encode("utf-8")) > 72:
            raise ValidationError({"password": ["Password cannot exceed 72 UTF-8 bytes."]})
        if data.get("confirm_password") is not None and data["password"] != data["confirm_password"]:
            raise ValidationError({"confirm_password": ["Passwords do not match."]})
        if data.get("role") == "donor" and not data.get("blood_group"):
            raise ValidationError({"blood_group": ["Blood group is required for donor registration."]})
        if data.get("role") == "hospital":
            required = ("hospital_name", "registration_number", "contact_person", "address", "city")
            missing = {key: ["This field is required for hospital registration."] for key in required if not data.get(key)}
            if missing:
                raise ValidationError(missing)


class ProfileUpdateSchema(StrictSchema):
    full_name = fields.String(validate=nonblank(120))
    phone = fields.String(validate=validate_phone)
    gender = fields.String(allow_none=True, validate=validate.OneOf(("female", "male", "non-binary", "other", "prefer_not_to_say")))
    date_of_birth = fields.Date(allow_none=True)
    address = fields.String(allow_none=True, validate=validate.Length(max=255))
    city = fields.String(allow_none=True, validate=validate.Length(max=100))
    state = fields.String(allow_none=True, validate=validate.Length(max=100))
    pincode = fields.String(allow_none=True, validate=validate.Regexp(r"^[A-Za-z0-9][A-Za-z0-9 -]{1,10}[A-Za-z0-9]$"))
    blood_group = fields.String(allow_none=True, validate=validate.OneOf(BLOOD_GROUPS))

    @validates_schema
    def validate_profile(self, data, **kwargs):
        if data.get("date_of_birth") and data["date_of_birth"] > date.today():
            raise ValidationError({"date_of_birth": ["Date of birth cannot be in the future."]})


class PasswordChangeSchema(StrictSchema):
    current_password = fields.String(required=True, validate=validate.Length(min=1, max=72))
    new_password = fields.String(required=True, validate=validate.Length(min=8, max=72))

    @validates_schema
    def validate_password_bytes(self, data, **kwargs):
        for field in ("current_password", "new_password"):
            if field in data and len(data[field].encode("utf-8")) > 72:
                raise ValidationError({field: ["Password cannot exceed 72 UTF-8 bytes."]})


class DonorSchema(StrictSchema):
    user_id = fields.Integer(strict=True, validate=validate.Range(min=1))
    blood_group = fields.String(required=True, validate=validate.OneOf(BLOOD_GROUPS))
    age = fields.Integer(allow_none=True, validate=validate.Range(min=18, max=100))
    gender = fields.String(allow_none=True, validate=validate.Length(max=32))
    address = fields.String(allow_none=True, validate=validate.Length(max=255))
    city = fields.String(allow_none=True, validate=validate.Length(max=100))


class DonorUpdateSchema(StrictSchema):
    blood_group = fields.String(validate=validate.OneOf(BLOOD_GROUPS))
    age = fields.Integer(allow_none=True, validate=validate.Range(min=18, max=100))
    gender = fields.String(allow_none=True, validate=validate.Length(max=32))
    address = fields.String(allow_none=True, validate=validate.Length(max=255))
    city = fields.String(allow_none=True, validate=validate.Length(max=100))


class RecipientSchema(StrictSchema):
    user_id = fields.Integer(strict=True, validate=validate.Range(min=1))
    address = fields.String(allow_none=True, validate=validate.Length(max=255))
    city = fields.String(allow_none=True, validate=validate.Length(max=100))


class RecipientUpdateSchema(StrictSchema):
    address = fields.String(allow_none=True, validate=validate.Length(max=255))
    city = fields.String(allow_none=True, validate=validate.Length(max=100))


class HospitalSchema(StrictSchema):
    hospital_name = fields.String(required=True, validate=nonblank(160))
    registration_number = fields.String(required=True, validate=nonblank(80))
    contact_person = fields.String(required=True, validate=nonblank(120))
    email = fields.String(required=True, validate=validate_email)
    phone = fields.String(required=True, validate=validate_phone)
    address = fields.String(required=True, validate=nonblank(255))
    city = fields.String(required=True, validate=nonblank(100))
    verification_status = fields.String(validate=validate.OneOf(("pending", "verified", "rejected")))


class HospitalUpdateSchema(StrictSchema):
    hospital_name = fields.String(validate=nonblank(160))
    registration_number = fields.String(validate=nonblank(80))
    contact_person = fields.String(validate=nonblank(120))
    email = fields.String(validate=validate_email)
    phone = fields.String(validate=validate_phone)
    address = fields.String(validate=nonblank(255))
    city = fields.String(validate=nonblank(100))
    verification_status = fields.String(validate=validate.OneOf(("pending", "verified", "rejected")))


class InventoryCreateSchema(StrictSchema):
    batch_id = fields.String(required=True, validate=nonblank(64))
    blood_group = fields.String(required=True, validate=validate.OneOf(BLOOD_GROUPS))
    component_type = fields.String(required=True, validate=validate.OneOf(COMPONENTS))
    units = fields.Integer(required=True, strict=True, validate=validate.Range(min=1, max=10000))
    collection_date = fields.Date(required=True)
    expiry_date = fields.Date(required=True)

    @validates_schema
    def validate_dates(self, data, **kwargs):
        if data.get("expiry_date") and data.get("collection_date") and data["expiry_date"] <= data["collection_date"]:
            raise ValidationError({"expiry_date": ["Expiry date must be after collection date."]})


class InventoryUpdateSchema(StrictSchema):
    screening_status = fields.String(validate=validate.OneOf(("pending", "approved", "rejected")))
    storage_status = fields.String(validate=validate.OneOf(("quarantined", "available", "discarded")))


class InventoryDiscardSchema(StrictSchema):
    units = fields.Integer(required=True, strict=True, validate=validate.Range(min=1, max=10000))
    reason = fields.String(required=True, validate=nonblank(500))


class DonationCreateSchema(StrictSchema):
    donor_id = fields.Integer(required=True, strict=True, validate=validate.Range(min=1))
    appointment_id = fields.Integer(allow_none=True, strict=True, validate=validate.Range(min=1))
    blood_group = fields.String(required=True, validate=validate.OneOf(BLOOD_GROUPS))
    component_type = fields.String(required=True, validate=validate.OneOf(COMPONENTS))
    units = fields.Integer(required=True, strict=True, validate=validate.Range(min=1, max=10))
    donation_date = fields.Date(required=True)
    notes = fields.String(allow_none=True, validate=validate.Length(max=1000))


class DonationReviewSchema(StrictSchema):
    screening_status = fields.String(validate=validate.OneOf(("approved", "rejected")))
    approval_status = fields.String(validate=validate.OneOf(("approved", "rejected")))
    expiry_date = fields.Date()
    notes = fields.String(allow_none=True, validate=validate.Length(max=1000))

    @validates_schema
    def validate_review(self, data, **kwargs):
        if data.get("approval_status") == "approved" and (data.get("screening_status") != "approved" or not data.get("expiry_date")):
            raise ValidationError({"approval_status": ["Approval requires approved screening and a staff-verified expiry date."]})


class BloodRequestCreateSchema(StrictSchema):
    hospital_id = fields.Integer(required=True, strict=True, validate=validate.Range(min=1))
    recipient_id = fields.Integer(allow_none=True, strict=True, validate=validate.Range(min=1))
    blood_group = fields.String(required=True, validate=validate.OneOf(BLOOD_GROUPS))
    component_type = fields.String(required=True, validate=validate.OneOf(COMPONENTS))
    required_units = fields.Integer(required=True, strict=True, validate=validate.Range(min=1, max=1000))
    priority = fields.String(load_default="routine", validate=validate.OneOf(("routine", "urgent", "emergency")))
    patient_reference = fields.String(required=True, validate=nonblank(80))
    reason = fields.String(allow_none=True, validate=validate.Length(max=500))


class RequestUpdateSchema(StrictSchema):
    blood_group = fields.String(validate=validate.OneOf(BLOOD_GROUPS))
    component_type = fields.String(validate=validate.OneOf(COMPONENTS))
    required_units = fields.Integer(strict=True, validate=validate.Range(min=1, max=1000))
    priority = fields.String(validate=validate.OneOf(("routine", "urgent", "emergency")))
    patient_reference = fields.String(validate=nonblank(80))
    reason = fields.String(allow_none=True, validate=validate.Length(max=500))


class RequestStatusSchema(StrictSchema):
    status = fields.String(required=True, validate=validate.OneOf(("under_review", "approved", "rejected")))
    decision_note = fields.String(allow_none=True, validate=validate.Length(max=500))


class ReleaseSchema(StrictSchema):
    compatibility_confirmed = fields.Boolean(required=True, truthy={True}, falsy={False})
    crossmatch_confirmed = fields.Boolean(required=True, truthy={True}, falsy={False})
    physical_release_confirmed = fields.Boolean(required=True, truthy={True}, falsy={False})


class AppointmentCreateSchema(StrictSchema):
    donor_id = fields.Integer(strict=True, validate=validate.Range(min=1))
    appointment_date = fields.Date(required=True)
    appointment_time = fields.Time(required=True)
    donation_center = fields.String(required=True, validate=nonblank(160))
    notes = fields.String(allow_none=True, validate=validate.Length(max=500))

    @validates_schema
    def validate_date(self, data, **kwargs):
        if data.get("appointment_date") and data["appointment_date"] < date.today():
            raise ValidationError({"appointment_date": ["Appointment date cannot be in the past."]})


class AppointmentUpdateSchema(StrictSchema):
    appointment_date = fields.Date()
    appointment_time = fields.Time()
    donation_center = fields.String(validate=nonblank(160))
    status = fields.String(validate=validate.OneOf(("confirmed", "cancelled", "rejected")))
    notes = fields.String(allow_none=True, validate=validate.Length(max=500))


class NotificationReadSchema(StrictSchema):
    is_read = fields.Boolean(required=True)


def parse_body(schema):
    if not request.is_json:
        raise ApiError("Content-Type must be application/json.", 400)
    try:
        return schema().load(request.get_json())
    except ValidationError as exc:
        raise ApiError("Request validation failed.", 422, exc.messages) from exc
