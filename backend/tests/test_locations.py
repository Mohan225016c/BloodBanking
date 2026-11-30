from .helpers import login, register


def test_nearby_locations_returns_real_provider_fields_without_inventory_claims(client, monkeypatch):
    from backend.services import location_service

    monkeypatch.setattr(location_service, "_http_json", lambda *args, **kwargs: {
        "elements": [
            {
                "type": "node",
                "id": 101,
                "lat": 17.3900,
                "lon": 78.4900,
                "tags": {
                    "name": "Open Map Blood Bank",
                    "amenity": "blood_bank",
                    "addr:street": "Market Road",
                    "addr:city": "Hyderabad",
                    "phone": "+91 40 0000 0000",
                },
            },
            {
                "type": "way",
                "id": 102,
                "center": {"lat": 17.4000, "lon": 78.5000},
                "tags": {"name": "Open Map Hospital", "healthcare": "hospital"},
            },
        ],
    })
    response = client.get("/api/locations/nearby?latitude=17.385&longitude=78.4867&radius=10")
    assert response.status_code == 200
    places = response.json["data"]["locations"]
    assert [place["type"] for place in places] == ["blood_bank", "hospital"]
    assert places[0]["name"] == "Open Map Blood Bank"
    assert places[0]["phone"] == "+91 40 0000 0000"
    assert places[0]["distance_km"] > 0
    assert places[0]["verified"] is False
    assert places[0]["available_blood_groups"] == []


def test_nearby_location_validation_and_provider_errors_are_explicit(client, monkeypatch):
    from backend.services import location_service

    invalid = client.get("/api/locations/nearby?latitude=999&longitude=78.4&radius=10")
    assert invalid.status_code == 422

    def unavailable(*_args, **_kwargs):
        raise location_service.LocationProviderError("Provider unavailable.")

    monkeypatch.setattr(location_service, "_http_json", unavailable)
    response = client.get("/api/locations/nearby?latitude=17.3&longitude=78.4&radius=10")
    assert response.status_code == 502
    assert response.json["message"] == "Provider unavailable."


def test_city_search_uses_manual_city_and_optional_pincode(client, monkeypatch):
    from backend.services import location_service

    requested = []

    def geocode_and_search(url, params=None, form_data=None):
        requested.append((url, params, form_data))
        if url.endswith("/search"):
            return [{
                "lat": "17.3850",
                "lon": "78.4867",
                "display_name": "Hyderabad, Telangana, India",
            }]
        return {"elements": []}

    monkeypatch.setattr(location_service, "_http_json", geocode_and_search)
    response = client.get("/api/locations/search?city=Hyderabad%2C%20Telangana%2C%20India&pincode=500001&radius=25")
    assert response.status_code == 200
    result = response.json["data"]
    assert result["search_location"]["display_name"] == "Hyderabad, Telangana, India"
    assert result["radius_km"] == 25
    assert result["locations"] == []
    assert "Hyderabad, Telangana, India 500001" in requested[0][1]["q"]


def test_location_details_reads_openstreetmap_element(client, monkeypatch):
    from backend.services import location_service

    monkeypatch.setattr(location_service, "_http_json", lambda *args, **kwargs: {
        "elements": [{
            "type": "node",
            "id": 44,
            "lat": 17.4,
            "lon": 78.5,
            "tags": {"name": "Mapped Hospital", "amenity": "hospital"},
        }],
    })
    response = client.get("/api/locations/44?osm_type=node")
    assert response.status_code == 200
    assert response.json["data"]["name"] == "Mapped Hospital"


def test_profile_route_remains_authenticated_after_location_routes_are_added(client):
    assert client.get("/api/auth/profile").status_code == 401
    register(client, "location-user@example.test")
    headers = login(client, "location-user@example.test")
    assert client.get("/api/auth/profile", headers=headers).status_code == 200
