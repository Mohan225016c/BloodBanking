import json
import math
from functools import lru_cache
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import current_app


class LocationProviderError(Exception):
    pass


_LOCATION_TYPES = {
    "blood_bank": "Blood bank",
    "hospital": "Hospital",
    "donation_center": "Donation center",
    "emergency_center": "Emergency medical center",
}


def _http_json(url, params=None, *, form_data=None):
    headers = {
        "User-Agent": current_app.config["OSM_USER_AGENT"],
        "Accept": "application/json",
    }
    data = None
    if form_data is not None:
        data = urlencode(form_data).encode("utf-8")
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    elif params:
        url = f"{url}?{urlencode(params)}"

    request = Request(url, data=data, headers=headers)
    try:
        with urlopen(request, timeout=15) as response:
            if response.status != 200:
                raise LocationProviderError("The OpenStreetMap location service is unavailable.")
            return json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise LocationProviderError("The OpenStreetMap location service is unavailable. Please try again later.") from exc


def _radius_value(raw):
    try:
        radius = int(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError("radius must be one of 5, 10, 25, or 50 kilometres.") from exc
    if radius not in (5, 10, 25, 50):
        raise ValueError("radius must be one of 5, 10, 25, or 50 kilometres.")
    return radius


def _coordinates(latitude, longitude):
    try:
        lat, lon = float(latitude), float(longitude)
    except (TypeError, ValueError) as exc:
        raise ValueError("latitude and longitude must be valid decimal coordinates.") from exc
    if not math.isfinite(lat) or not math.isfinite(lon) or not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise ValueError("latitude or longitude is outside the valid range.")
    return lat, lon


def _distance_km(lat1, lon1, lat2, lon2):
    radius = 6371.0088
    lat1, lat2 = math.radians(lat1), math.radians(lat2)
    delta_lat = lat2 - lat1
    delta_lon = math.radians(lon2 - lon1)
    haversine = math.sin(delta_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(haversine))


def _place_type(tags):
    amenity = tags.get("amenity", "").lower()
    healthcare = tags.get("healthcare", "").lower()
    emergency = tags.get("emergency", "").lower()
    if amenity == "blood_bank" or healthcare == "blood_bank":
        return "blood_bank"
    if amenity in ("blood_donation",) or healthcare in ("blood_donation", "blood_donation_service"):
        return "donation_center"
    if amenity in ("hospital", "clinic") or healthcare in ("hospital", "clinic"):
        return "hospital"
    if amenity == "ambulance_station" or healthcare == "emergency" or emergency == "ambulance_station":
        return "emergency_center"
    return None


def _address(tags):
    full = tags.get("addr:full")
    if full:
        return full
    parts = [
        tags.get("addr:housenumber"),
        tags.get("addr:street"),
        tags.get("addr:suburb") or tags.get("addr:neighbourhood"),
    ]
    return ", ".join(part for part in parts if part) or None


def _to_location(element, origin_lat, origin_lon):
    tags = element.get("tags") or {}
    location_type = _place_type(tags)
    center = element.get("center") or {}
    latitude = element.get("lat", center.get("lat"))
    longitude = element.get("lon", center.get("lon"))
    if not location_type or latitude is None or longitude is None:
        return None
    lat, lon = _coordinates(latitude, longitude)
    distance = _distance_km(origin_lat, origin_lon, lat, lon)
    return {
        "id": int(element["id"]),
        "osm_type": element["type"],
        "name": tags.get("name") or tags.get("operator"),
        "type": location_type,
        "type_label": _LOCATION_TYPES[location_type],
        "address": _address(tags),
        "city": tags.get("addr:city") or tags.get("addr:town") or tags.get("addr:suburb"),
        "state": tags.get("addr:state"),
        "pincode": tags.get("addr:postcode"),
        "phone": tags.get("contact:phone") or tags.get("phone"),
        "latitude": lat,
        "longitude": lon,
        "distance_km": round(distance, 2),
        "verified": False,
        "available_blood_groups": [],
        "source": "OpenStreetMap",
    }


def _overpass_query(latitude, longitude, radius_km):
    radius_m = radius_km * 1000
    return (
        f"[out:json][timeout:15];"
        f"(nwr(around:{radius_m},{latitude},{longitude})[amenity~\"^(hospital|clinic|blood_bank|blood_donation|ambulance_station)$\"];"
        f"nwr(around:{radius_m},{latitude},{longitude})[healthcare~\"^(hospital|clinic|blood_bank|blood_donation|blood_donation_service|emergency)$\"];"
        f"nwr(around:{radius_m},{latitude},{longitude})[emergency=\"ambulance_station\"];);"
        "out center tags 100;"
    )


def nearby_locations(latitude, longitude, radius):
    lat, lon = _coordinates(latitude, longitude)
    radius_km = _radius_value(radius)
    overpass_url = current_app.config["OSM_OVERPASS_URL"]
    payload = _http_json(overpass_url, form_data={"data": _overpass_query(lat, lon, radius_km)})
    locations = []
    seen = set()
    for element in payload.get("elements", []):
        item = _to_location(element, lat, lon)
        if item is None:
            continue
        key = (item["osm_type"], item["id"])
        if key in seen:
            continue
        seen.add(key)
        locations.append(item)
    locations.sort(key=lambda item: item["distance_km"])
    return locations, radius_km


@lru_cache(maxsize=64)
def _geocode_city(query, nominatim_url, user_agent):
    payload = _http_json(
        f"{nominatim_url.rstrip('/')}/search",
        params={
            "q": query,
            "format": "jsonv2",
            "addressdetails": "1",
            "limit": "1",
        },
    )
    if not payload:
        return None
    result = payload[0]
    latitude, longitude = _coordinates(result.get("lat"), result.get("lon"))
    return {
        "latitude": latitude,
        "longitude": longitude,
        "display_name": result.get("display_name") or query,
    }


def search_city(city, pincode=None, radius=10):
    city = (city or "").strip()
    if not city or len(city) > 120:
        raise ValueError("Enter a city name (up to 120 characters).")
    radius_km = _radius_value(radius)
    query = " ".join(part for part in (city, (pincode or "").strip()) if part)
    if len(query) > 140:
        raise ValueError("City and PIN code are too long.")
    geocoded = _geocode_city(
        query,
        current_app.config["OSM_NOMINATIM_URL"],
        current_app.config["OSM_USER_AGENT"],
    )
    if geocoded is None:
        return None, [], radius_km
    locations, _radius = nearby_locations(geocoded["latitude"], geocoded["longitude"], radius_km)
    return geocoded, locations, radius_km


def location_details(osm_type, location_id):
    if osm_type not in ("node", "way", "relation"):
        raise ValueError("osm_type must be node, way, or relation.")
    try:
        osm_id = int(location_id)
    except (TypeError, ValueError) as exc:
        raise ValueError("Location id must be a positive integer.") from exc
    if osm_id <= 0:
        raise ValueError("Location id must be a positive integer.")
    query = f"[out:json][timeout:10];{osm_type}({osm_id});out center tags;"
    payload = _http_json(current_app.config["OSM_OVERPASS_URL"], form_data={"data": query})
    elements = payload.get("elements", [])
    if not elements:
        return None
    element = elements[0]
    tags = element.get("tags") or {}
    center = element.get("center") or {}
    latitude = element.get("lat", center.get("lat"))
    longitude = element.get("lon", center.get("lon"))
    if latitude is None or longitude is None:
        return None
    lat, lon = _coordinates(latitude, longitude)
    item = _to_location(element, lat, lon)
    return item
