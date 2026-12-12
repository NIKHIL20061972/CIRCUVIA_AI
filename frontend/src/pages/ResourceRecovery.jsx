
import { useEffect, useState } from 'react'
import {
  Building2,
  MapPin,
  Recycle,
  Search,
  RefreshCw,
  CheckCircle,
  AlertTriangle,
  LoaderCircle,
  Package,
  Plus,
  Navigation,
  Factory
} from 'lucide-react'

import api from '../services/api'
import './ResourceRecovery.css'

const categories = [
  'cardboard',
  'paper',
  'plastic',
  'glass',
  'metal',
  'trash'
]

const initialFacilityForm = {
  facility_name: '',
  facility_type: 'recycling',
  accepted_categories: ['cardboard', 'paper', 'plastic'],
  processing_capacity_kg: '',
  available_capacity_kg: '',
  city: 'Bengaluru',
  address: '',
  latitude: '12.9716',
  longitude: '77.5946'
}

const getErrorMessage = (error) => {
  const detail = error.response?.data?.detail

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join(', ')
  }

  return detail || error.message || 'Something went wrong.'
}

function ResourceRecovery({ user }) {
  const [facilities, setFacilities] = useState([])
  const [matches, setMatches] = useState(null)
  const [form, setForm] = useState({
    waste_category: 'cardboard',
    quantity_kg: '50',
    user_latitude: '12.9716',
    user_longitude: '77.5946'
  })
  const [facilityForm, setFacilityForm] = useState(initialFacilityForm)
  const [loading, setLoading] = useState(true)
  const [matching, setMatching] = useState(false)
  const [saving, setSaving] = useState(false)
  const [showFacilityForm, setShowFacilityForm] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const canRegisterFacility =
    user?.role === 'business' || user?.role === 'recycler'

  const loadFacilities = async () => {
    try {
      setLoading(true)
      setError('')
      const response = await api.get('/api/resources/facilities/')
      setFacilities(response.data)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let cancelled = false

    const loadInitialFacilities = async () => {
      try {
        const response = await api.get('/api/resources/facilities/')

        if (!cancelled) {
          setFacilities(response.data)
        }
      } catch (err) {
        if (!cancelled) {
          setError(getErrorMessage(err))
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    loadInitialFacilities()

    return () => {
      cancelled = true
    }
  }, [])

  const handleMatchChange = (event) => {
    const { name, value } = event.target
    setForm((previous) => ({
      ...previous,
      [name]: value
    }))
  }

  const handleFacilityChange = (event) => {
    const { name, value } = event.target
    setFacilityForm((previous) => ({
      ...previous,
      [name]: value
    }))
  }

  const toggleCategory = (category) => {
    setFacilityForm((previous) => ({
      ...previous,
      accepted_categories: previous.accepted_categories.includes(category)
        ? previous.accepted_categories.filter((item) => item !== category)
        : [...previous.accepted_categories, category]
    }))
  }

  const handleMatch = async (event) => {
    event.preventDefault()
    setMatching(true)
    setError('')
    setSuccess('')
    setMatches(null)

    try {
      const response = await api.post('/api/resources/match', {
        waste_category: form.waste_category,
        quantity_kg: Number(form.quantity_kg),
        user_latitude: form.user_latitude === ''
          ? null
          : Number(form.user_latitude),
        user_longitude: form.user_longitude === ''
          ? null
          : Number(form.user_longitude)
      })

      setMatches(response.data)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setMatching(false)
    }
  }

  const handleFacilitySubmit = async (event) => {
    event.preventDefault()
    setSaving(true)
    setError('')
    setSuccess('')

    if (facilityForm.accepted_categories.length === 0) {
      setError('Select at least one accepted waste category.')
      setSaving(false)
      return
    }

    try {
      const payload = {
        ...facilityForm,
        processing_capacity_kg: Number(facilityForm.processing_capacity_kg),
        available_capacity_kg: Number(facilityForm.available_capacity_kg),
        latitude: facilityForm.latitude === ''
          ? null
          : Number(facilityForm.latitude),
        longitude: facilityForm.longitude === ''
          ? null
          : Number(facilityForm.longitude)
      }

      await api.post('/api/resources/facilities/', payload)

      setSuccess('Recovery facility registered successfully!')
      setFacilityForm(initialFacilityForm)
      setShowFacilityForm(false)
      await loadFacilities()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const renderFacility = (facility) => {
    const accepted = typeof facility.accepted_categories === 'string'
      ? facility.accepted_categories.split(',').map((item) => item.trim())
      : facility.accepted_categories || []

    return (
      <article className="resource-facility-card" key={facility.id}>
        <div className="resource-facility-top">
          <div className="resource-facility-icon">
            <Building2 size={23} />
          </div>
          <span className={facility.is_available ? 'resource-available' : 'resource-unavailable'}>
            {facility.is_available ? 'Available' : 'Unavailable'}
          </span>
        </div>

        <h3>{facility.facility_name}</h3>
        <p className="resource-facility-type">
          <Factory size={14} />
          {facility.facility_type}
        </p>

        <p className="resource-facility-location">
          <MapPin size={15} />
          {facility.city}
        </p>

        <div className="resource-capacity">
          <div>
            <span>Available Capacity</span>
            <strong>{facility.available_capacity_kg} kg</strong>
          </div>
          <div>
            <span>Total Capacity</span>
            <strong>{facility.processing_capacity_kg} kg</strong>
          </div>
        </div>

        <div className="resource-category-section">
          <span>Accepted Materials</span>
          <div className="resource-category-tags">
            {accepted.map((category) => (
              <span key={category}>{category}</span>
            ))}
          </div>
        </div>

        <p className="resource-address">{facility.address}</p>
      </article>
    )
  }

  return (
    <div className="resource-page">
      <div className="resource-heading">
        <div>
          <div className="resource-eyebrow">
            <Recycle size={15} />
            CIRCULAR RESOURCE NETWORK
          </div>
          <h1>Intelligent Resource Recovery</h1>
          <p>
            Connect recyclable materials with suitable recovery facilities
            using category, capacity and location matching.
          </p>
        </div>

        <button className="resource-refresh" onClick={loadFacilities} disabled={loading}>
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      <div className="resource-summary">
        <div className="resource-summary-card">
          <div className="resource-summary-icon blue">
            <Building2 size={21} />
          </div>
          <div>
            <span>Registered Facilities</span>
            <strong>{facilities.length}</strong>
          </div>
        </div>

        <div className="resource-summary-card">
          <div className="resource-summary-icon green">
            <CheckCircle size={21} />
          </div>
          <div>
            <span>Available Facilities</span>
            <strong>{facilities.filter((item) => item.is_available).length}</strong>
          </div>
        </div>

        <div className="resource-summary-card">
          <div className="resource-summary-icon orange">
            <Package size={21} />
          </div>
          <div>
            <span>Matching Categories</span>
            <strong>{categories.length}</strong>
          </div>
        </div>
      </div>

      {error && (
        <div className="resource-message error">
          <AlertTriangle size={18} />
          {error}
        </div>
      )}

      {success && (
        <div className="resource-message success">
          <CheckCircle size={18} />
          {success}
        </div>
      )}

      <section className="resource-panel">
        <div className="resource-panel-heading">
          <div className="resource-panel-icon">
            <Search size={20} />
          </div>
          <div>
            <h2>Find a Recovery Facility</h2>
            <p>Enter your material and quantity to find suitable facilities.</p>
          </div>
        </div>

        <form className="resource-match-form" onSubmit={handleMatch}>
          <div className="resource-field">
            <label>Waste Category</label>
            <select
              name="waste_category"
              value={form.waste_category}
              onChange={handleMatchChange}
              required
            >
              {categories.map((category) => (
                <option value={category} key={category}>
                  {category.charAt(0).toUpperCase() + category.slice(1)}
                </option>
              ))}
            </select>
          </div>

          <div className="resource-field">
            <label>Quantity (kg)</label>
            <input
              type="number"
              name="quantity_kg"
              min="0.01"
              max="100000"
              step="0.01"
              value={form.quantity_kg}
              onChange={handleMatchChange}
              required
            />
          </div>

          <div className="resource-field">
            <label>Your Latitude</label>
            <input
              type="number"
              name="user_latitude"
              min="-90"
              max="90"
              step="any"
              value={form.user_latitude}
              onChange={handleMatchChange}
            />
          </div>

          <div className="resource-field">
            <label>Your Longitude</label>
            <input
              type="number"
              name="user_longitude"
              min="-180"
              max="180"
              step="any"
              value={form.user_longitude}
              onChange={handleMatchChange}
            />
          </div>

          <button className="resource-match-button" type="submit" disabled={matching}>
            {matching
              ? <><LoaderCircle size={17} className="resource-spinner" /> Finding...</>
              : <><Search size={17} /> Find Facilities</>}
          </button>
        </form>
      </section>

      {matches && (
        <section className="resource-panel resource-results">
          <div className="resource-panel-heading">
            <div className="resource-panel-icon">
              <Navigation size={20} />
            </div>
            <div>
              <h2>Recommended Facilities</h2>
              <p>
                {matches.total_matching_facilities} matching facilities for{' '}
                {matches.requested_quantity_kg} kg of {matches.waste_category}.
              </p>
            </div>
          </div>

          {matches.recommended_facility && (
            <div className="resource-recommended">
              <div className="resource-recommended-label">
                <CheckCircle size={17} />
                Recommended Facility
              </div>
              <h3>{matches.recommended_facility.facility_name}</h3>
              <p>
                {matches.recommended_facility.city} ·{' '}
                {matches.recommended_facility.available_capacity_kg} kg available
              </p>
              <span>
                Distance:{' '}
                {matches.recommended_facility.distance_km == null
                  ? 'Not available'
                  : `${matches.recommended_facility.distance_km} km`}
              </span>
            </div>
          )}

          {matches.all_matching_facilities?.length > 0 ? (
            <div className="resource-match-list">
              {matches.all_matching_facilities.map((item) => (
                <div className="resource-match-item" key={item.facility_id}>
                  <div>
                    <h3>{item.facility_name}</h3>
                    <p><MapPin size={14} />{item.city}</p>
                  </div>
                  <div className="resource-match-capacity">
                    <strong>{item.available_capacity_kg} kg</strong>
                    <span>Available</span>
                  </div>
                  <div className="resource-match-distance">
                    {item.distance_km == null
                      ? 'Distance unavailable'
                      : `${item.distance_km} km away`}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="resource-empty">
              <AlertTriangle size={25} />
              <h3>No matching facilities found</h3>
              <p>Try another waste category or a smaller quantity.</p>
            </div>
          )}

          {matches.message && <p className="resource-match-message">{matches.message}</p>}
        </section>
      )}

      <section className="resource-panel">
        <div className="resource-panel-heading resource-facilities-heading">
          <div className="resource-panel-icon">
            <Building2 size={20} />
          </div>
          <div>
            <h2>Recovery Facilities</h2>
            <p>Registered facilities in the resource recovery network.</p>
          </div>

          {canRegisterFacility && (
            <button
              className="resource-add-button"
              onClick={() => setShowFacilityForm((value) => !value)}
              type="button"
            >
              <Plus size={17} />
              Register Facility
            </button>
          )}
        </div>

        {showFacilityForm && canRegisterFacility && (
          <form className="resource-facility-form" onSubmit={handleFacilitySubmit}>
            <h3>Register a Recovery Facility</h3>

            <div className="resource-form-grid">
              <div className="resource-field">
                <label>Facility Name *</label>
                <input name="facility_name" value={facilityForm.facility_name} onChange={handleFacilityChange} minLength="2" required />
              </div>

              <div className="resource-field">
                <label>Facility Type *</label>
                <select name="facility_type" value={facilityForm.facility_type} onChange={handleFacilityChange}>
                  <option value="recycling">Recycling</option>
                  <option value="recovery">Resource Recovery</option>
                  <option value="composting">Composting</option>
                  <option value="reuse">Reuse</option>
                </select>
              </div>

              <div className="resource-field">
                <label>Processing Capacity (kg) *</label>
                <input type="number" name="processing_capacity_kg" min="0.01" step="0.01" value={facilityForm.processing_capacity_kg} onChange={handleFacilityChange} required />
              </div>

              <div className="resource-field">
                <label>Available Capacity (kg) *</label>
                <input type="number" name="available_capacity_kg" min="0" step="0.01" value={facilityForm.available_capacity_kg} onChange={handleFacilityChange} required />
              </div>

              <div className="resource-field">
                <label>City *</label>
                <input name="city" value={facilityForm.city} onChange={handleFacilityChange} required />
              </div>

              <div className="resource-field">
                <label>Address *</label>
                <input name="address" value={facilityForm.address} onChange={handleFacilityChange} required />
              </div>

              <div className="resource-field">
                <label>Latitude</label>
                <input type="number" name="latitude" step="any" min="-90" max="90" value={facilityForm.latitude} onChange={handleFacilityChange} />
              </div>

              <div className="resource-field">
                <label>Longitude</label>
                <input type="number" name="longitude" step="any" min="-180" max="180" value={facilityForm.longitude} onChange={handleFacilityChange} />
              </div>
            </div>

            <div className="resource-field resource-category-picker">
              <label>Accepted Waste Categories *</label>
              <div className="resource-checkboxes">
                {categories.map((category) => (
                  <label key={category}>
                    <input
                      type="checkbox"
                      checked={facilityForm.accepted_categories.includes(category)}
                      onChange={() => toggleCategory(category)}
                    />
                    {category}
                  </label>
                ))}
              </div>
            </div>

            <div className="resource-form-actions">
              <button type="button" className="resource-cancel-button" onClick={() => setShowFacilityForm(false)}>
                Cancel
              </button>
              <button type="submit" className="resource-match-button" disabled={saving}>
                {saving
                  ? <><LoaderCircle size={17} className="resource-spinner" /> Saving...</>
                  : <><Plus size={17} /> Register Facility</>}
              </button>
            </div>
          </form>
        )}

        {loading ? (
          <div className="resource-empty">
            <LoaderCircle size={28} className="resource-spinner" />
            <p>Loading facilities...</p>
          </div>
        ) : facilities.length === 0 ? (
          <div className="resource-empty">
            <Building2 size={32} />
            <h3>No facilities registered yet</h3>
            <p>Recovery facilities will appear here when registered.</p>
          </div>
        ) : (
          <div className="resource-facility-grid">
            {facilities.map(renderFacility)}
          </div>
        )}
      </section>

      <div className="resource-footer-note">
        <Recycle size={16} />
        Facility recommendations are based on registered categories, available capacity and the location coordinates entered.
      </div>
    </div>
  )
}

export default ResourceRecovery
