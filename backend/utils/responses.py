from flask import jsonify


class ApiError(Exception):
    def __init__(self, message, status_code=400, errors=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.errors = errors or {}


def success_response(message, data=None, status_code=200, **exposed_fields):
    payload = {
        "success": True,
        "message": message,
        "data": data if data is not None else {},
    }
    payload.update(exposed_fields)
    return jsonify(payload), status_code


def error_response(message, status_code=400, errors=None):
    return jsonify({
        "success": False,
        "message": message,
        "errors": errors or {},
    }), status_code
