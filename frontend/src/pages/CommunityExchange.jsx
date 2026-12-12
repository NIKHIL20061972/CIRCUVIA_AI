
import { useCallback, useEffect, useState } from 'react'
import {
  ArrowLeftRight,
  RefreshCw,
  Plus,
  Search,
  Package,
  MapPin,
  Clock,
  CheckCircle,
  Handshake,
  Send,
  X,
  LoaderCircle,
  Recycle
} from 'lucide-react'
import api from '../services/api'
import './CommunityExchange.css'

const categories = [
  'paper', 'cardboard', 'plastic', 'metal', 'glass',
  'textiles', 'electronics', 'furniture', 'wood',
  'organic', 'other'
]

const conditions = ['new', 'usable', 'repairable', 'recyclable']
const preferences = ['free', 'swap', 'sale']

const emptyForm = {
  title: '',
  description: '',
  resource_category: 'paper',
  listing_type: 'offer',
  quantity: '',
  quantity_unit: 'kg',
  item_condition: 'usable',
  exchange_preference: 'free',
  city: '',
  address: '',
  community_id: ''
}

function CommunityExchange({ user }) {
  const [listings, setListings] = useState([])
  const [transactions, setTransactions] = useState([])
  const [form, setForm] = useState(emptyForm)
  const [showForm, setShowForm] = useState(false)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [actionId, setActionId] = useState(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [activeTab, setActiveTab] = useState('listings')
  const [filter, setFilter] = useState('all')
  const [matches, setMatches] = useState({})
  const [matchingId, setMatchingId] = useState(null)
  const [selectedListing, setSelectedListing] = useState(null)
  const [quantityToExchange, setQuantityToExchange] = useState('')
  const [transactionNotes, setTransactionNotes] = useState('')

  const currentUserId = Number(user?.id)

  const getError = (err) => {
    const detail = err.response?.data?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      return detail.map(item => item.msg).join(', ')
    }
    return err.message || 'Something went wrong. Please try again.'
  }

  const fetchExchangeData = useCallback(async () => {
    const [listingResponse, transactionResponse] = await Promise.all([
      api.get('/api/exchange/listings'),
      api.get('/api/exchange/transactions/my-transactions')
    ])

    return {
      listings: Array.isArray(listingResponse.data) ? listingResponse.data : [],
      transactions: Array.isArray(transactionResponse.data) ? transactionResponse.data : []
    }
  }, [])

  const loadData = useCallback(async () => {
    setLoading(true)
    setError('')

    try {
      const data = await fetchExchangeData()

      setListings(data.listings)
      setTransactions(data.transactions)
    } catch (err) {
      setError(getError(err))
    } finally {
      setLoading(false)
    }
  }, [fetchExchangeData])

  useEffect(() => {
    let cancelled = false

    const loadInitialData = async () => {
      try {
        const data = await fetchExchangeData()

        if (cancelled) return

        setListings(data.listings)
        setTransactions(data.transactions)
      } catch (err) {
        if (!cancelled) {
          setError(getError(err))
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
  }, [fetchExchangeData])

  const updateForm = (event) => {
    const { name, value } = event.target
    setForm(previous => ({ ...previous, [name]: value }))
  }

  const createListing = async (event) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    setMessage('')

    const payload = {
      title: form.title.trim(),
      description: form.description.trim() || null,
      resource_category: form.resource_category,
      listing_type: form.listing_type,
      quantity: Number(form.quantity),
      quantity_unit: form.quantity_unit.trim().toLowerCase(),
      item_condition: form.item_condition,
      exchange_preference: form.exchange_preference,
      city: form.city.trim(),
      address: form.address.trim(),
      community_id: form.community_id ? Number(form.community_id) : null
    }

    try {
      await api.post('/api/exchange/listings', payload)
      setMessage('Your resource listing was created successfully!')
      setForm(emptyForm)
      setShowForm(false)
      setActiveTab('listings')
      await loadData()
    } catch (err) {
      setError(getError(err))
    } finally {
      setSubmitting(false)
    }
  }

  const findMatches = async (listing) => {
    setMatchingId(listing.id)
    setError('')
    setMessage('')
    setActiveTab('matches')

    try {
      const response = await api.get(
        `/api/exchange/listings/${listing.id}/matches`
      )

      setMatches(previous => ({
        ...previous,
        [listing.id]: response.data
      }))
    } catch (err) {
      setError(getError(err))
    } finally {
      setMatchingId(null)
    }
  }

  const openTransaction = (listing) => {
    setSelectedListing(listing)
    setQuantityToExchange(
      String(Math.min(
        Number(listing.quantity_available),
        Number(listing.quantity_requested)
      ))
    )
    setTransactionNotes('')
    setError('')
  }

  const createTransaction = async (event) => {
    event.preventDefault()

    if (!selectedListing) return

    const requestListingId = selectedListing.request_listing_id
    if (!requestListingId) {
      setError('Request listing information is missing. Please find matches again.')
      return
    }

    setSubmitting(true)
    setError('')
    setMessage('')

    try {
      await api.post('/api/exchange/transactions/', {
        offer_listing_id: selectedListing.listing_id,
        request_listing_id: requestListingId,
        quantity: Number(quantityToExchange),
        notes: transactionNotes.trim() || null
      })

      setSelectedListing(null)
      setMessage('Exchange request sent successfully!')
      setActiveTab('transactions')
      await loadData()
    } catch (err) {
      setError(getError(err))
    } finally {
      setSubmitting(false)
    }
  }

  const performTransactionAction = async (transaction, action) => {
    setActionId(transaction.id)
    setError('')
    setMessage('')

    try {
      if (action === 'accept') {
        await api.post(`/api/exchange/transactions/${transaction.id}/accept`)
        setMessage('Exchange request accepted successfully!')
      } else {
        await api.post(`/api/exchange/transactions/${transaction.id}/confirm`)
        setMessage('Exchange handover confirmed successfully!')
      }

      await loadData()
    } catch (err) {
      setError(getError(err))
    } finally {
      setActionId(null)
    }
  }

  const filteredListings = listings.filter(listing => {
    if (filter === 'all') return true
    return listing.listing_type === filter
  })

  const isProvider = transaction => Number(transaction.provider_id) === currentUserId
  const isRequester = transaction => Number(transaction.requester_id) === currentUserId

  const getStatusColor = (status) => {
    if (status === 'completed') return 'success'
    if (status === 'accepted') return 'info'
    if (status === 'pending') return 'warning'
    return 'neutral'
  }

  return (
    <div className="exchange-page">
      <div className="exchange-header">
        <div>
          <div className="exchange-eyebrow">
            <Recycle size={15} /> COMMUNITY RESOURCE SHARING
          </div>
          <h1>Community Circular Exchange</h1>
          <p>Share useful resources, discover what your community needs, and reduce waste together.</p>
        </div>

        <button className="exchange-primary-btn" onClick={() => {
          setShowForm(true)
          setError('')
          setMessage('')
        }}>
          <Plus size={18} /> Create Listing
        </button>
      </div>

      {message && (
        <div className="exchange-alert exchange-alert-success">
          <CheckCircle size={18} /> {message}
          <button onClick={() => setMessage('')} aria-label="Close message"><X size={16} /></button>
        </div>
      )}

      {error && (
        <div className="exchange-alert exchange-alert-error">
          {error}
          <button onClick={() => setError('')} aria-label="Close error"><X size={16} /></button>
        </div>
      )}

      <div className="exchange-stats">
        <div className="exchange-stat-card">
          <span className="exchange-stat-icon"><Package /></span>
          <div><strong>{listings.length}</strong><span>Available Listings</span></div>
        </div>
        <div className="exchange-stat-card">
          <span className="exchange-stat-icon"><ArrowLeftRight /></span>
          <div><strong>{transactions.length}</strong><span>My Transactions</span></div>
        </div>
        <div className="exchange-stat-card">
          <span className="exchange-stat-icon"><Handshake /></span>
          <div><strong>{transactions.filter(item => item.status === 'completed').length}</strong><span>Completed Exchanges</span></div>
        </div>
      </div>

      <div className="exchange-tabs">
        <button className={activeTab === 'listings' ? 'active' : ''} onClick={() => setActiveTab('listings')}>
          <Package size={17} /> Browse Listings
        </button>
        <button className={activeTab === 'matches' ? 'active' : ''} onClick={() => setActiveTab('matches')}>
          <Search size={17} /> Resource Matches
        </button>
        <button className={activeTab === 'transactions' ? 'active' : ''} onClick={() => setActiveTab('transactions')}>
          <ArrowLeftRight size={17} /> My Transactions
        </button>
      </div>

      {loading ? (
        <div className="exchange-loading"><LoaderCircle className="exchange-spin" /> Loading community exchange...</div>
      ) : (
        <>
          {activeTab === 'listings' && (
            <section className="exchange-section">
              <div className="exchange-section-heading">
                <div>
                  <h2>Available Community Resources</h2>
                  <p>Browse resources offered or requested by community members.</p>
                </div>
                <button className="exchange-refresh-btn" onClick={loadData}><RefreshCw size={16} /> Refresh</button>
              </div>

              <div className="exchange-filters">
                {['all', 'offer', 'request'].map(item => (
                  <button key={item} className={filter === item ? 'selected' : ''} onClick={() => setFilter(item)}>
                    {item === 'all' ? 'All Listings' : item === 'offer' ? 'Offers' : 'Requests'}
                  </button>
                ))}
              </div>

              {filteredListings.length === 0 ? (
                <div className="exchange-empty">
                  <Package size={38} />
                  <h3>No listings found</h3>
                  <p>Create the first resource offer or request for your community.</p>
                </div>
              ) : (
                <div className="exchange-listing-grid">
                  {filteredListings.map(listing => (
                    <article className="exchange-listing-card" key={listing.id}>
                      <div className="exchange-card-top">
                        <span className={`exchange-type-badge ${listing.listing_type}`}>
                          {listing.listing_type === 'offer' ? 'OFFER' : 'REQUEST'}
                        </span>
                        <span className="exchange-category">{listing.resource_category}</span>
                      </div>

                      <h3>{listing.title}</h3>
                      <p className="exchange-description">{listing.description || 'No additional description provided.'}</p>

                      <div className="exchange-quantity">
                        <strong>{Number(listing.quantity).toLocaleString()} {listing.quantity_unit}</strong>
                        <span>{listing.listing_type === 'offer' ? 'Available' : 'Requested'}</span>
                      </div>

                      <div className="exchange-details">
                        <span><MapPin size={15} /> {listing.city}</span>
                        <span><Package size={15} /> {listing.item_condition}</span>
                        <span><Handshake size={15} /> {listing.exchange_preference}</span>
                        <span><Clock size={15} /> {new Date(listing.created_at).toLocaleDateString()}</span>
                      </div>

                      {Number(listing.user_id) === currentUserId ? (
                        <div className="exchange-own-label">Your listing</div>
                      ) : listing.listing_type === 'offer' ? (
                        <div className="exchange-own-label">Available to community members</div>
                      ) : (
                        <div className="exchange-own-label">Community request</div>
                      )}

                      {listing.listing_type === 'request' && Number(listing.user_id) === currentUserId && (
                        <button className="exchange-match-btn" onClick={() => findMatches(listing)} disabled={matchingId === listing.id}>
                          {matchingId === listing.id ? <LoaderCircle className="exchange-spin" size={16} /> : <Search size={16} />}
                          Find Matching Offers
                        </button>
                      )}
                    </article>
                  ))}
                </div>
              )}
            </section>
          )}

          {activeTab === 'matches' && (
            <section className="exchange-section">
              <div className="exchange-section-heading">
                <div>
                  <h2>Intelligent Resource Matching</h2>
                  <p>Find suitable offers for your resource requests.</p>
                </div>
              </div>

              {Object.keys(matches).length === 0 ? (
                <div className="exchange-empty">
                  <Search size={38} />
                  <h3>No matching results yet</h3>
                  <p>Go to Browse Listings and select Find Matching Offers on one of your requests.</p>
                  <button className="exchange-primary-btn" onClick={() => setActiveTab('listings')}>Browse Listings</button>
                </div>
              ) : (
                Object.entries(matches).map(([requestId, result]) => (
                  <div className="exchange-match-group" key={requestId}>
                    <div className="exchange-match-summary">
                      <div>
                        <span className="exchange-category">{result.resource_category}</span>
                        <h3>Request #{result.request_listing_id}</h3>
                        <p>{result.requested_quantity} {result.matching_offers?.[0]?.quantity_unit || 'units'} requested</p>
                      </div>
                      <strong>{result.total_matching_offers} matches</strong>
                    </div>

                    {result.matching_offers?.length ? (
                      <div className="exchange-listing-grid">
                        {result.matching_offers.map(offer => (
                          <article className="exchange-listing-card" key={offer.listing_id}>
                            <div className="exchange-card-top">
                              <span className="exchange-type-badge offer">MATCHED OFFER</span>
                              <span className="exchange-category">{offer.resource_category}</span>
                            </div>
                            <h3>{offer.title}</h3>
                            <div className="exchange-quantity">
                              <strong>{offer.quantity_available} {offer.quantity_unit}</strong>
                              <span>Available</span>
                            </div>
                            <div className="exchange-details">
                              <span><MapPin size={15} /> {offer.city}</span>
                              <span><Package size={15} /> {offer.item_condition}</span>
                              <span><Handshake size={15} /> {offer.exchange_preference}</span>
                            </div>
                            <button className="exchange-match-btn" onClick={() => openTransaction({
                              ...offer,
                              request_listing_id: Number(requestId)
                            })}>
                              <Send size={16} /> Send Exchange Request
                            </button>
                          </article>
                        ))}
                      </div>
                    ) : (
                      <div className="exchange-empty compact">
                        <p>{result.message || 'No suitable offers found.'}</p>
                      </div>
                    )}
                  </div>
                ))
              )}
            </section>
          )}

          {activeTab === 'transactions' && (
            <section className="exchange-section">
              <div className="exchange-section-heading">
                <div>
                  <h2>My Exchange Transactions</h2>
                  <p>Track requests, acceptances, and confirmed handovers.</p>
                </div>
                <button className="exchange-refresh-btn" onClick={loadData}><RefreshCw size={16} /> Refresh</button>
              </div>

              {transactions.length === 0 ? (
                <div className="exchange-empty">
                  <ArrowLeftRight size={38} />
                  <h3>No transactions yet</h3>
                  <p>Your exchange requests will appear here.</p>
                </div>
              ) : (
                <div className="exchange-transaction-list">
                  {transactions.map(transaction => (
                    <article className="exchange-transaction-card" key={transaction.id}>
                      <div className="exchange-transaction-heading">
                        <div>
                          <span className="exchange-transaction-id">TRANSACTION #{transaction.id}</span>
                          <h3>{transaction.quantity} {transaction.quantity_unit}</h3>
                        </div>
                        <span className={`exchange-status ${getStatusColor(transaction.status)}`}>{transaction.status}</span>
                      </div>

                      <div className="exchange-transaction-details">
                        <span>Offer listing: #{transaction.offer_listing_id}</span>
                        <span>Request listing: #{transaction.request_listing_id}</span>
                        <span>{isRequester(transaction) ? 'You are the requester' : 'You are the provider'}</span>
                        <span>{new Date(transaction.created_at).toLocaleString()}</span>
                      </div>

                      {transaction.notes && <p className="exchange-description">Note: {transaction.notes}</p>}

                      <div className="exchange-transaction-actions">
                        {transaction.status === 'pending' && isProvider(transaction) && (
                          <button className="exchange-primary-btn" disabled={actionId === transaction.id} onClick={() => performTransactionAction(transaction, 'accept')}>
                            {actionId === transaction.id ? <LoaderCircle className="exchange-spin" size={16} /> : <CheckCircle size={16} />}
                            Accept Request
                          </button>
                        )}

                        {transaction.status === 'accepted' && (isProvider(transaction) || isRequester(transaction)) && (
                          <button className="exchange-match-btn" disabled={actionId === transaction.id} onClick={() => performTransactionAction(transaction, 'confirm')}>
                            {actionId === transaction.id ? <LoaderCircle className="exchange-spin" size={16} /> : <Handshake size={16} />}
                            Confirm Handover
                          </button>
                        )}

                        {transaction.status === 'completed' && (
                          <span className="exchange-completed-label"><CheckCircle size={16} /> Exchange completed</span>
                        )}
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </section>
          )}
        </>
      )}

      {showForm && (
        <div className="exchange-modal-backdrop" onClick={() => setShowForm(false)}>
          <div className="exchange-modal" onClick={event => event.stopPropagation()}>
            <div className="exchange-modal-heading">
              <div>
                <span className="exchange-eyebrow">COMMUNITY EXCHANGE</span>
                <h2>Create Resource Listing</h2>
              </div>
              <button className="exchange-close-btn" onClick={() => setShowForm(false)} aria-label="Close"><X /></button>
            </div>

            <form onSubmit={createListing}>
              <div className="exchange-form-grid">
                <label className="exchange-form-full">
                  Listing title *
                  <input name="title" value={form.title} onChange={updateForm} placeholder="e.g. Reusable cardboard boxes" minLength="2" maxLength="150" required />
                </label>

                <label>
                  Listing type *
                  <select name="listing_type" value={form.listing_type} onChange={updateForm}>
                    <option value="offer">Offer a resource</option>
                    <option value="request">Request a resource</option>
                  </select>
                </label>

                <label>
                  Resource category *
                  <select name="resource_category" value={form.resource_category} onChange={updateForm}>
                    {categories.map(category => <option key={category} value={category}>{category}</option>)}
                  </select>
                </label>

                <label>
                  Quantity *
                  <input name="quantity" type="number" min="0.01" step="0.01" value={form.quantity} onChange={updateForm} placeholder="e.g. 20" required />
                </label>

                <label>
                  Unit *
                  <input name="quantity_unit" value={form.quantity_unit} onChange={updateForm} placeholder="kg, pieces, boxes..." maxLength="30" required />
                </label>

                <label>
                  Item condition *
                  <select name="item_condition" value={form.item_condition} onChange={updateForm}>
                    {conditions.map(item => <option key={item} value={item}>{item}</option>)}
                  </select>
                </label>

                <label>
                  Exchange preference *
                  <select name="exchange_preference" value={form.exchange_preference} onChange={updateForm}>
                    {preferences.map(item => <option key={item} value={item}>{item}</option>)}
                  </select>
                </label>

                <label>
                  City *
                  <input name="city" value={form.city} onChange={updateForm} placeholder="e.g. Bengaluru" minLength="2" required />
                </label>

                <label>
                  Address *
                  <input name="address" value={form.address} onChange={updateForm} placeholder="Area, street or locality" minLength="5" required />
                </label>

                <label className="exchange-form-full">
                  Community ID (optional)
                  <input name="community_id" type="number" min="1" value={form.community_id} onChange={updateForm} placeholder="Leave blank if not applicable" />
                </label>

                <label className="exchange-form-full">
                  Description
                  <textarea name="description" value={form.description} onChange={updateForm} rows="3" placeholder="Describe the resource and any useful details..." />
                </label>
              </div>

              <div className="exchange-modal-actions">
                <button type="button" className="exchange-cancel-btn" onClick={() => setShowForm(false)}>Cancel</button>
                <button type="submit" className="exchange-primary-btn" disabled={submitting}>
                  {submitting ? <LoaderCircle className="exchange-spin" size={16} /> : <Plus size={16} />}
                  Create Listing
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {selectedListing && (
        <div className="exchange-modal-backdrop" onClick={() => setSelectedListing(null)}>
          <div className="exchange-modal exchange-small-modal" onClick={event => event.stopPropagation()}>
            <div className="exchange-modal-heading">
              <div>
                <span className="exchange-eyebrow">RESOURCE EXCHANGE</span>
                <h2>Send Exchange Request</h2>
              </div>
              <button className="exchange-close-btn" onClick={() => setSelectedListing(null)} aria-label="Close"><X /></button>
            </div>

            <div className="exchange-selected-resource">
              <strong>{selectedListing.title}</strong>
              <span>{selectedListing.quantity_available} {selectedListing.quantity_unit} available</span>
              <span>{selectedListing.city} · {selectedListing.resource_category}</span>
            </div>

            <form onSubmit={createTransaction}>
              <label className="exchange-form-full">
                Quantity to exchange *
                <input type="number" min="0.01" max={Math.min(Number(selectedListing.quantity_available), Number(selectedListing.quantity_requested))} step="0.01" value={quantityToExchange} onChange={event => setQuantityToExchange(event.target.value)} required />
              </label>

              <label className="exchange-form-full">
                Notes (optional)
                <textarea value={transactionNotes} onChange={event => setTransactionNotes(event.target.value)} rows="3" placeholder="Add a message to the resource provider..." />
              </label>

              <div className="exchange-modal-actions">
                <button type="button" className="exchange-cancel-btn" onClick={() => setSelectedListing(null)}>Cancel</button>
                <button type="submit" className="exchange-primary-btn" disabled={submitting || Number(quantityToExchange) <= 0 || Number(quantityToExchange) > Number(selectedListing.quantity_available) || Number(quantityToExchange) > Number(selectedListing.quantity_requested)}>
                  {submitting ? <LoaderCircle className="exchange-spin" size={16} /> : <Send size={16} />}
                  Send Request
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

export default CommunityExchange
