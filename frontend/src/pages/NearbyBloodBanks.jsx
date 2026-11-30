import { useMemo, useState } from 'react'
import { AlertCircle, LocateFixed, MapPin, Search, ShieldCheck } from 'lucide-react'
import LoadingSpinner from '../components/LoadingSpinner.jsx'
import NearbyMap from '../components/NearbyMap.jsx'
import { searchLocationsByCity, searchNearbyLocations } from '../services/api.js'

const bloodGroups = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
const radiusOptions = [5, 10, 25, 50]
const locationTypes = [
  ['all', 'All locations'],
  ['blood_bank', 'Blood banks'],
  ['hospital', 'Hospitals & clinics'],
  ['donation_center', 'Donation centers'],
  ['emergency_center', 'Emergency medical centers'],
]

function currentCoordinates(position) {
  return {
    latitude: position.coords.latitude,
    longitude: position.coords.longitude,
    label: 'Your selected location',
  }
}

export default function NearbyBloodBanks() {
  const [city, setCity] = useState('Hyderabad, Telangana, India')
  const [pincode, setPincode] = useState('')
  const [radius, setRadius] = useState(10)
  const [category, setCategory] = useState('all')
  const [bloodGroup, setBloodGroup] = useState('')
  const [origin, setOrigin] = useState(null)
  const [places, setPlaces] = useState([])
  const [loading, setLoading] = useState(false)
  const [locating, setLocating] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [source, setSource] = useState('')

  async function loadNearby(latitude, longitude, label) {
    setLoading(true)
    setError('')
    setNotice('')
    try {
      const result = await searchNearbyLocations({ latitude, longitude, radius })
      setOrigin({ latitude, longitude, label })
      setPlaces(result.locations || [])
      setSource('coordinates')
      if (!result.locations?.length) setNotice('No matching OpenStreetMap locations were found in this radius. Try a wider distance or another search area.')
    } catch (requestError) {
      setError(requestError.response?.data?.message || 'Nearby locations could not be loaded. Try a manual city search.')
      setPlaces([])
    } finally {
      setLoading(false)
      setLocating(false)
    }
  }

  function useMyLocation() {
    setError('')
    setNotice('')
    if (!navigator.geolocation) {
      setError('This browser does not support location access. Search by city or PIN code instead.')
      return
    }
    setLocating(true)
    navigator.geolocation.getCurrentPosition(
      (position) => {
        const selected = currentCoordinates(position)
        loadNearby(selected.latitude, selected.longitude, selected.label)
      },
      (locationError) => {
        setLocating(false)
        setError(locationError.code === locationError.PERMISSION_DENIED
          ? 'Location permission was denied. Enter a city or PIN code to search manually.'
          : 'Your location could not be determined. Try a manual city search.')
      },
      { enableHighAccuracy: false, timeout: 12000, maximumAge: 300000 },
    )
  }

  async function searchManual(event) {
    event.preventDefault()
    setError('')
    setNotice('')
    setOrigin(null)
    setPlaces([])
    setLoading(true)
    try {
      const result = await searchLocationsByCity({ city, pincode, radius })
      if (!result.search_location) {
        setOrigin(null)
        setPlaces([])
        setNotice('No matching city was found. Check the spelling or add a PIN code.')
        return
      }
      setOrigin({ ...result.search_location, label: result.search_location.display_name })
      setPlaces(result.locations || [])
      setSource('city')
      if (!result.locations?.length) setNotice('The city was found, but no matching OpenStreetMap locations were found in this radius.')
    } catch (requestError) {
      setError(requestError.response?.data?.message || 'City search is unavailable. Try again later.')
    } finally {
      setLoading(false)
    }
  }

  async function changeRadius(event) {
    const nextRadius = Number(event.target.value)
    setRadius(nextRadius)
    if (!origin) return
    setLoading(true)
    setError('')
    setNotice('')
    try {
      const result = source === 'coordinates'
        ? await searchNearbyLocations({ latitude: origin.latitude, longitude: origin.longitude, radius: nextRadius })
        : await searchLocationsByCity({ city, pincode, radius: nextRadius })
      if (result.search_location === null) {
        setOrigin(null)
        setPlaces([])
        setNotice('No matching city was found. Check the spelling or add a PIN code.')
        return
      }
      if (result.search_location) {
        setOrigin({ ...result.search_location, label: result.search_location.display_name })
      }
      setPlaces(result.locations || [])
      if (!result.locations?.length) setNotice('No matching OpenStreetMap locations were found in this radius.')
    } catch (requestError) {
      setError(requestError.response?.data?.message || 'The selected search radius could not be loaded.')
      setPlaces([])
    } finally {
      setLoading(false)
    }
  }

  const filteredPlaces = useMemo(() => places.filter((place) => {
    const matchesType = category === 'all' || place.type === category
    const matchesBlood = !bloodGroup || place.available_blood_groups?.includes(bloodGroup)
    return matchesType && matchesBlood && place.distance_km <= radius
  }), [places, category, bloodGroup, radius])

  return <main className="nearby-page">
    <header className="nearby-heading">
      <span className="eyebrow-text">OPENSTREETMAP PLACE DIRECTORY</span>
      <h1>Find care <span>nearby.</span></h1>
      <p>Search blood banks, hospitals, donation centers, and emergency medical services. Listings are from OpenStreetMap and are not a confirmation of stock or clinical suitability.</p>
    </header>

    <section className="nearby-search glass-card">
      <div className="nearby-search-heading"><div><MapPin size={19} /><div><h2>Choose a search location</h2><p>Location is used only to return nearby results.</p></div></div><button type="button" className="button button-outline" onClick={useMyLocation} disabled={locating || loading}><LocateFixed size={16} />{locating ? 'Requesting permission…' : 'Use my location'}</button></div>
      <form className="nearby-location-form" onSubmit={searchManual}>
        <label>City or area<input value={city} onChange={(event) => setCity(event.target.value)} maxLength="120" required placeholder="e.g. Hyderabad, Telangana, India" /></label>
        <label>PIN code (optional)<input value={pincode} onChange={(event) => setPincode(event.target.value)} maxLength="12" placeholder="e.g. 500001" /></label>
        <label>Search radius<select value={radius} onChange={changeRadius}>{radiusOptions.map((distance) => <option key={distance} value={distance}>{distance} km</option>)}</select></label>
        <button className="button button-primary" type="submit" disabled={loading}><Search size={16} />Search area</button>
      </form>
      <p className="location-privacy-note"><ShieldCheck size={15} /> Browser location is requested only after you click “Use my location”. Coordinates are sent to this API and OpenStreetMap for this search, not saved to your account database. Network or proxy logs may retain request URLs.</p>
      {source === 'city' && <p className="location-mode-note">Manual city search shows an approximate city-area center, not your exact location.</p>}
      {error && <p className="form-error nearby-error" role="alert"><AlertCircle size={16} />{error}</p>}
      {notice && <p className="nearby-notice" role="status">{notice}</p>}
    </section>

    <section className="nearby-results">
      <div className="nearby-results-heading">
        <div><span className="eyebrow-text">NEARBY PLACES</span><h2>{origin ? origin.label : 'Search to see nearby locations'}</h2><p>{origin ? `${filteredPlaces.length} matching location(s) within ${radius} km` : 'Use your location or enter a city and optional PIN code.'}</p></div>
        <div className="nearby-filters">
          <label>Place type<select value={category} onChange={(event) => setCategory(event.target.value)}>{locationTypes.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
          <label>Blood group<select value={bloodGroup} onChange={(event) => setBloodGroup(event.target.value)}><option value="">Any group</option>{bloodGroups.map((group) => <option key={group}>{group}</option>)}</select></label>
        </div>
      </div>
      {bloodGroup && <p className="clinical-note"><ShieldCheck size={15} /> Blood-group filters only use availability verified and linked to a location in our own database. OpenStreetMap does not provide blood stock data.</p>}
      {loading && <LoadingSpinner label={locating ? 'Getting your location' : 'Searching nearby locations'} />}
      {origin && !loading && <div className="nearby-content">
        <NearbyMap origin={origin} locations={filteredPlaces} />
        <div className="nearby-place-list">
          {!filteredPlaces.length && <div className="nearby-empty"><MapPin size={24} /><b>No matching places</b><span>Adjust the filters or choose a wider search radius.</span></div>}
          {filteredPlaces.map((place) => <article className="nearby-place glass-card" key={`${place.osm_type}-${place.id}`}>
            <div className={`place-type-mark place-${place.type}`}><MapPin size={17} /></div>
            <div className="nearby-place-details">
              <span className="place-type-label">{place.type_label} · {place.distance_km} km</span>
              <h3>{place.name || 'Unnamed OpenStreetMap listing'}</h3>
              <p>{[place.address, place.city, place.state, place.pincode].filter(Boolean).join(', ') || 'Address not provided in OpenStreetMap'}</p>
              {place.phone && <a href={`tel:${place.phone}`}>{place.phone}</a>}
              <small>OpenStreetMap listing; confirm services and availability directly.</small>
            </div>
          </article>)}
        </div>
      </div>}
    </section>
  </main>
}
