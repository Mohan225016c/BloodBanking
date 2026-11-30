import logging
import os

from flask import Flask
from flask_cors import CORS
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException

from .config import Config
from .extensions import bcrypt, db, jwt, limiter, ma, migrate
from .models import TokenBlocklist
from .routes.admin_routes import bp as admin_bp
from .routes.appointment_routes import bp as appointment_bp
from .routes.auth_routes import bp as auth_bp
from .routes.donation_routes import bp as donation_bp
from .routes.donor_routes import bp as donor_bp
from .routes.hospital_routes import bp as hospital_bp
from .routes.inventory_routes import bp as inventory_bp
from .routes.location_routes import bp as location_bp
from .routes.notification_routes import bp as notification_bp
from .routes.recipient_routes import bp as recipient_bp
from .routes.request_routes import bp as request_bp
from .utils.responses import ApiError, error_response, success_response


def create_app(config_object=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_object:
        app.config.from_object(config_object)

    db.init_app(app)
    jwt.init_app(app)
    bcrypt.init_app(app)
    ma.init_app(app)
    migrate.init_app(app, db)
    limiter.init_app(app)

    origins = [
        origin.strip()
        for origin in os.getenv("FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
        if origin.strip()
    ]
    CORS(app, resources={r"/api/*": {"origins": origins}}, allow_headers=["Content-Type", "Authorization"])

    @jwt.token_in_blocklist_loader
    def is_token_revoked(_jwt_header, jwt_payload):
        return db.session.get(TokenBlocklist, jwt_payload["jti"]) is not None

    @jwt.unauthorized_loader
    def missing_token(_reason):
        return error_response("Authentication is required.", 401)

    @jwt.invalid_token_loader
    def invalid_token(_reason):
        return error_response("Invalid authentication token.", 401)

    @jwt.expired_token_loader
    def expired_token(_jwt_header, _jwt_payload):
        return error_response("Authentication token has expired.", 401)

    @jwt.revoked_token_loader
    def revoked_token(_jwt_header, _jwt_payload):
        return error_response("Authentication token has been revoked.", 401)

    @app.errorhandler(ApiError)
    def handle_api_error(exc):
        return error_response(exc.message, exc.status_code, exc.errors)

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(exc):
        db.session.rollback()
        app.logger.info("Database constraint rejected a request: %s", exc.__class__.__name__)
        return error_response("The operation conflicts with an existing record or database constraint.", 409)

    @app.errorhandler(HTTPException)
    def handle_http_error(exc):
        return error_response(exc.description, exc.code or 500)

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc):
        db.session.rollback()
        app.logger.exception("Unhandled API error", exc_info=exc)
        return error_response("An unexpected server error occurred.", 500)

    @app.get("/api/health")
    def health():
        return success_response("Blood bank API is running.", {"status": "ok"})

    for blueprint in (
        auth_bp,
        donor_bp,
        recipient_bp,
        hospital_bp,
        inventory_bp,
        location_bp,
        donation_bp,
        request_bp,
        appointment_bp,
        notification_bp,
        admin_bp,
    ):
        app.register_blueprint(blueprint, url_prefix="/api")

    if not app.testing:
        logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
