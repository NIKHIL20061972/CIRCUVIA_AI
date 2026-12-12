
import { useEffect, useState } from 'react'
import {
  Utensils,
  PlusCircle,
  Clock,
  MapPin,
  Package,
  RefreshCw,
  CalendarDays
} from 'lucide-react'
import api from '../services/api'
import './FoodRescue.css'

function getErrorMessage(error) {
  const detail = error.response?.data?.detail

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg || 'Validation error').join(', ')
  }

  if (typeof detail === 'string') return detail

  return error.response?.data?.message ||
    error.message ||
    'Something went wrong. Please try again.'
}

function formatDate(value) {
  if (!value) return 'Not available'

  return new Date(value).toLocaleString()
}

function FoodRescue() {
  const [profile, setProfile] = useState(null)
  const [listings, setListings] = useState([])
  const [reservations, setReservations] = useState([])
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [reservationQuantities, setReservationQuantities] = useState({})

  const [form, setForm] = useState({
    food_name: '',
    description: '',
    food_category: 'prepared_food',
    quantity_available: 1,
    quantity_unit: 'servings',
    original_price: 0,
    expiry_at: '',
    pickup_start: '',
    pickup_end: '',
    city: '',
    pickup_address: ''
  })

  const isBusiness = profile?.role === 'business'
  const canReserve = ['household', 'ngo'].includes(profile?.role)

  async function fetchFoodData() {
    const [profileResponse, listingResponse, reservationResponse] =
      await Promise.all([
        api.get('/api/auth/me'),
        api.get('/api/food/listings'),
        api.get('/api/food/reservations/my-reservations')
      ])

    return {
      profile: profileResponse.data,
      listings: Array.isArray(listingResponse.data) ? listingResponse.data : [],
      reservations: Array.isArray(reservationResponse.data)
        ? reservationResponse.data
        : []
    }
  }

  async function loadData() {
    setLoading(true)
    setError('')

    try {
      const data = await fetchFoodData()

      setProfile(data.profile)
      setListings(data.listings)
      setReservations(data.reservations)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let cancelled = false

    const loadInitialData = async () => {
      try {
        const data = await fetchFoodData()

        if (cancelled) return

        setProfile(data.profile)
        setListings(data.listings)
        setReservations(data.reservations)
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

    loadInitialData()

    return () => {
      cancelled = true
    }
  }, [])

  function handleFormChange(event) {
    const { name, value } = event.target

    setForm((previous) => ({
      ...previous,
      [name]: value
    }))
  }

  async function createListing(event) {
    event.preventDefault()
    setError('')
    setSuccess('')

    if (
      !form.food_name.trim() ||
      !form.city.trim() ||
      !form.pickup_address.trim()
    ) {
      setError('Please complete all required fields.')
      return
    }

    if (
      new Date(form.expiry_at) <= new Date() ||
      new Date(form.pickup_start) >= new Date(form.pickup_end)
    ) {
      setError('Check the expiry and pickup dates. Pickup end must be after pickup start.')
      return
    }

    setSubmitting(true)

    try {
      const payload = {
        ...form,
        food_name: form.food_name.trim(),
        description: form.description.trim(),
        quantity_available: Number(form.quantity_available),
        original_price: Number(form.original_price),
        expiry_at: new Date(form.expiry_at).toISOString(),
        pickup_start: new Date(form.pickup_start).toISOString(),
        pickup_end: new Date(form.pickup_end).toISOString(),
        city: form.city.trim(),
        pickup_address: form.pickup_address.trim()
      }

      await api.post('/api/food/listings', payload)

      setSuccess('Surplus food listing created successfully!')

      setForm({
        food_name: '',
        description: '',
        food_category: 'prepared_food',
        quantity_available: 1,
        quantity_unit: 'servings',
        original_price: 0,
        expiry_at: '',
        pickup_start: '',
        pickup_end: '',
        city: '',
        pickup_address: ''
      })

      await loadData()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  async function reserveFood(listing) {
    setError('')
    setSuccess('')

    const quantity = Number(reservationQuantities[listing.id] || 1)
    const available = Number(listing.quantity_available)

    if (!Number.isInteger(quantity) || quantity < 1 || quantity > available) {
      setError(`Enter a valid quantity between 1 and ${available}.`)
      return
    }

    setSubmitting(true)

    try {
      await api.post('/api/food/reservations/', {
        listing_id: listing.id,
        quantity_reserved: quantity
      })

      setSuccess(`Successfully reserved ${quantity} ${listing.quantity_unit}.`)
      await loadData()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  async function confirmCollection(reservationId) {
    setError('')
    setSuccess('')
    setSubmitting(true)

    try {
      await api.post(`/api/food/reservations/${reservationId}/collect`)

      setSuccess('Food collection confirmed successfully!')
      await loadData()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return (
      <div className="food-loading">
        <RefreshCw className="food-spin" size={28} />
        <p>Loading surplus food data...</p>
      </div>
    )
  }

  return (
    <div className="food-rescue-page">
      <div className="food-page-heading">
        <div>
          <span className="food-eyebrow">CIRCULAR FOOD ECONOMY</span>
          <h1>Surplus Food Rescue</h1>
          <p>Connect surplus food with people who need it and reduce food waste.</p>
        </div>

        <button className="food-refresh-button" onClick={loadData}>
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      {error && <div className="food-alert food-alert-error">{error}</div>}
      {success && <div className="food-alert food-alert-success">{success}</div>}

      {isBusiness && (
        <section className="food-panel">
          <div className="food-section-heading">
            <PlusCircle size={21} />
            <div>
              <h2>Add Surplus Food</h2>
              <p>Share available surplus food with your community.</p>
            </div>
          </div>

          <form className="food-form" onSubmit={createListing}>
            <div className="food-form-grid">
              <label>
                Food name *
                <input
                  name="food_name"
                  value={form.food_name}
                  onChange={handleFormChange}
                  placeholder="e.g. Fresh vegetable meal boxes"
                  required
                />
              </label>

              <label>
                Food category *
                <select
                  name="food_category"
                  value={form.food_category}
                  onChange={handleFormChange}
                >
                  <option value="prepared_food">Prepared food</option>
                  <option value="fruits">Fruits</option>
                  <option value="vegetables">Vegetables</option>
                  <option value="bakery">Bakery</option>
                  <option value="dairy">Dairy</option>
                  <option value="packaged_food">Packaged food</option>
                </select>
              </label>

              <label className="food-full-width">
                Description
                <textarea
                  name="description"
                  value={form.description}
                  onChange={handleFormChange}
                  placeholder="Describe the food and its condition"
                  rows="3"
                />
              </label>

              <label>
                Available quantity *
                <input
                  type="number"
                  name="quantity_available"
                  min="1"
                  step="1"
                  value={form.quantity_available}
                  onChange={handleFormChange}
                  required
                />
              </label>

              <label>
                Quantity unit *
                <select
                  name="quantity_unit"
                  value={form.quantity_unit}
                  onChange={handleFormChange}
                >
                  <option value="servings">Servings</option>
                  <option value="kg">Kilograms</option>
                  <option value="items">Items</option>
                  <option value="boxes">Boxes</option>
                </select>
              </label>

              <label>
                Original price (₹) *
                <input
                  type="number"
                  name="original_price"
                  min="0"
                  step="0.01"
                  value={form.original_price}
                  onChange={handleFormChange}
                  required
                />
              </label>

              <label>
                Expiry date and time *
                <input
                  type="datetime-local"
                  name="expiry_at"
                  value={form.expiry_at}
                  onChange={handleFormChange}
                  required
                />
              </label>

              <label>
                Pickup starts *
                <input
                  type="datetime-local"
                  name="pickup_start"
                  value={form.pickup_start}
                  onChange={handleFormChange}
                  required
                />
              </label>

              <label>
                Pickup ends *
                <input
                  type="datetime-local"
                  name="pickup_end"
                  value={form.pickup_end}
                  onChange={handleFormChange}
                  required
                />
              </label>

              <label>
                City *
                <input
                  name="city"
                  value={form.city}
                  onChange={handleFormChange}
                  placeholder="e.g. Bengaluru"
                  required
                />
              </label>

              <label className="food-full-width">
                Pickup address *
                <input
                  name="pickup_address"
                  value={form.pickup_address}
                  onChange={handleFormChange}
                  placeholder="Enter complete pickup address"
                  required
                />
              </label>
            </div>

            <button className="food-primary-button" type="submit" disabled={submitting}>
              <PlusCircle size={17} />
              {submitting ? 'Creating listing...' : 'Publish Food Listing'}
            </button>
          </form>
        </section>
      )}

      <section className="food-listings-section">
        <div className="food-section-heading">
          <Utensils size={21} />
          <div>
            <h2>Available Food Listings</h2>
            <p>{listings.length} listing(s) found</p>
          </div>
        </div>

        {listings.length === 0 ? (
          <div className="food-empty-state">
            <Package size={36} />
            <h3>No food listings available</h3>
            <p>New surplus food listings will appear here.</p>
          </div>
        ) : (
          <div className="food-listing-grid">
            {listings.map((listing) => (
              <article className="food-listing-card" key={listing.id}>
                <div className="food-card-top">
                  <span className="food-category-label">
                    {String(listing.food_category || 'Food').replaceAll('_', ' ')}
                  </span>
                  <span className={`food-status ${listing.status === 'available' ? 'available' : ''}`}>
                    {listing.status}
                  </span>
                </div>

                <h3>{listing.food_name}</h3>
                <p className="food-description">
                  {listing.description || 'No description provided.'}
                </p>

                <div className="food-price-row">
                  <strong>
                    ₹{(
                      Number(listing.original_price) *
                      (1 - Number(listing.discount_percentage) / 100)
                    ).toFixed(2)}
                  </strong>
                  <span className="food-original-price">
                    ₹{Number(listing.original_price).toFixed(2)}
                  </span>
                  <span className="food-discount">
                    {Number(listing.discount_percentage)}% OFF
                  </span>
                </div>

                <div className="food-card-details">
                  <span><Package size={15} /> {listing.quantity_available} {listing.quantity_unit} available</span>
                  <span><MapPin size={15} /> {listing.city}</span>
                  <span><MapPin size={15} /> {listing.pickup_address}</span>
                  <span><Clock size={15} /> Pickup: {formatDate(listing.pickup_start)}</span>
                  <span><CalendarDays size={15} /> Expires: {formatDate(listing.expiry_at)}</span>
                </div>

                {canReserve && listing.is_active && listing.status === 'available' && (
                  <div className="food-reserve-controls">
                    <label>
                      Quantity
                      <input
                        type="number"
                        min="1"
                        max={Math.floor(Number(listing.quantity_available))}
                        value={reservationQuantities[listing.id] || 1}
                        onChange={(event) =>
                          setReservationQuantities((previous) => ({
                            ...previous,
                            [listing.id]: event.target.value
                          }))
                        }
                      />
                    </label>

                    <button
                      className="food-primary-button"
                      disabled={submitting}
                      onClick={() => reserveFood(listing)}
                    >
                      Reserve Food
                    </button>
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="food-panel food-reservations-section">
        <div className="food-section-heading">
          <CalendarDays size={21} />
          <div>
            <h2>My Reservations</h2>
            <p>Track your food reservation activity.</p>
          </div>
        </div>

        {reservations.length === 0 ? (
          <div className="food-empty-state">
            <Package size={32} />
            <p>No reservations found for this account.</p>
          </div>
        ) : (
          <div className="food-reservation-list">
            {reservations.map((reservation) => (
              <div className="food-reservation-item" key={reservation.id}>
                <div>
                  <strong>Reservation #{reservation.id}</strong>
                  <p>Food listing #{reservation.listing_id}</p>
                  <p>Quantity: {reservation.quantity_reserved}</p>
                  <p>Reserved: {formatDate(reservation.reserved_at)}</p>
                  {reservation.collected_at && (
                    <p>Collected: {formatDate(reservation.collected_at)}</p>
                  )}
                </div>

                <div className="food-reservation-actions">
                  <span className="food-status">{reservation.status}</span>
                  {isBusiness && reservation.status === 'reserved' && (
                    <button
                      className="food-primary-button"
                      disabled={submitting}
                      onClick={() => confirmCollection(reservation.id)}
                    >
                      Confirm Collection
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

export default FoodRescue
