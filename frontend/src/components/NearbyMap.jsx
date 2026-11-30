import { useMemo } from 'react'
import { CircleMarker, MapContainer, Marker, Popup, TileLayer } from 'react-leaflet'
import L from 'leaflet'

const markerColors = {
  blood_bank: '#c62828',
  hospital: '#3969c8',
  donation_center: '#2c986b',
  emergency_center: '#da8b20',
}

function directionsUrl(origin, location) {
  const url = new URL('https://www.openstreetmap.org/directions')
  url.searchParams.set('engine', 'fossgis_osrm_car')
  url.searchParams.set('route', `${origin.latitude},${origin.longitude};${location.latitude},${location.longitude}`)
  return url.toString()
}

export default function NearbyMap({ origin, locations }) {
  const icons = useMemo(() => Object.fromEntries(
    Object.entries(markerColors).map(([type, color]) => [
      type,
      L.divIcon({
        className: 'nearby-marker',
        html: `<span style="--marker-color:${color}" aria-hidden="true"></span>`,
        iconSize: [24, 32],
        iconAnchor: [12, 30],
        popupAnchor: [0, -28],
      }),
    ]),
  ), [])

  return <div className="nearby-map-frame">
    <MapContainer center={[origin.latitude, origin.longitude]} zoom={13} scrollWheelZoom={false} className="nearby-map">
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <CircleMarker center={[origin.latitude, origin.longitude]} radius={8} pathOptions={{ color: '#fff', fillColor: '#c62828', fillOpacity: 1, weight: 3 }}>
        <Popup>Your selected search location</Popup>
      </CircleMarker>
      {locations.map((location) => <Marker
        key={`${location.osm_type}-${location.id}`}
        position={[location.latitude, location.longitude]}
        icon={icons[location.type]}
      >
        <Popup>
          <div className="map-popup">
            <strong>{location.name || 'Unnamed OpenStreetMap listing'}</strong>
            <span>{location.type_label} · {location.distance_km} km</span>
            {location.address && <span>{location.address}</span>}
            {location.city && <span>{[location.city, location.state, location.pincode].filter(Boolean).join(', ')}</span>}
            {location.phone && <a href={`tel:${location.phone}`}>{location.phone}</a>}
            <small>OpenStreetMap listing; call to confirm services and availability.</small>
            <a href={directionsUrl(origin, location)} target="_blank" rel="noreferrer">Get directions</a>
          </div>
        </Popup>
      </Marker>)}
    </MapContainer>
  </div>
}
