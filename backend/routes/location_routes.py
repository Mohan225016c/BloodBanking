from flask import Blueprint, request

from ..extensions import limiter
from ..services.location_service import (
    LocationProviderError,
    location_details,
    nearby_locations,
    search_city,
)
from ..utils.responses import ApiError, success_response

bp = Blueprint("locations", __name__)


@bp.get("/locations/nearby")
@limiter.limit("10 per minute")
def get_nearby_locations():
    try:
        latitude = request.args.get("latitude")
        longitude = request.args.get("longitude")
        locations, radius_km = nearby_locations(
            latitude,
            longitude,
            request.args.get("radius", "10"),
        )
    except ValueError as exc:
        raise ApiError(str(exc), 422) from exc
    except LocationProviderError as exc:
        raise ApiError(str(exc), 502) from exc
    return success_response("Nearby OpenStreetMap locations loaded.", {
        "search_location": {
            "latitude": float(latitude),
            "longitude": float(longitude),
            "label": "Selected location",
        },
        "radius_km": radius_km,
        "locations": locations,
    })


@bp.get("/locations/search")
@limiter.limit("6 per minute")
def search_locations():
    try:
        search_location, locations, radius_km = search_city(
            request.args.get("city"),
            request.args.get("pincode"),
            request.args.get("radius", "10"),
        )
    except ValueError as exc:
        raise ApiError(str(exc), 422) from exc
    except LocationProviderError as exc:
        raise ApiError(str(exc), 502) from exc
    if search_location is None:
        return success_response("No matching city was found.", {
            "search_location": None,
            "radius_km": radius_km,
            "locations": [],
        })
    return success_response("Nearby locations for the selected city loaded.", {
        "search_location": search_location,
        "radius_km": radius_km,
        "locations": locations,
    })


@bp.get("/locations/<int:location_id>")
@limiter.limit("10 per minute")
def get_location(location_id):
    osm_type = request.args.get("osm_type", "node")
    try:
        location = location_details(osm_type, location_id)
    except ValueError as exc:
        raise ApiError(str(exc), 422) from exc
    except LocationProviderError as exc:
        raise ApiError(str(exc), 502) from exc
    if location is None:
        raise ApiError("Location was not found in OpenStreetMap.", 404)
    return success_response("OpenStreetMap location loaded.", location)
