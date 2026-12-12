
import { useEffect, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  CheckCircle,
  Clock,
  Droplets,
  FlaskConical,
  Gauge,
  History,
  LoaderCircle,
  MapPin,
  Plus,
  RefreshCw,
  ShieldAlert,
  Thermometer,
  Waves
} from 'lucide-react'

import api from '../services/api'
import './WaterLoop.css'

const initialForm = {
  location_name: '',
  water_source: 'storage_tank',
  ph_value: '',
  turbidity_ntu: '',
  conductivity_us_cm: '',
  temperature_c: '',
  water_level_cm: '',
  reading_source: 'manual',
  notes: '',
  recorded_at: new Date().toISOString().slice(0, 16)
}

const getErrorMessage = (error) => {
  const detail = error.response?.data?.detail

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join(', ')
  }

  return detail || error.message || 'Something went wrong.'
}

const formatDate = (value) => {
  if (!value) return 'Not available'

  return new Date(value).toLocaleString()
}

function WaterLoop() {
  const [form, setForm] = useState(initialForm)
  const [readings, setReadings] = useState([])
  const [analyses, setAnalyses] = useState({})
  const [selectedAnalysis, setSelectedAnalysis] = useState(null)

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [analyzingId, setAnalyzingId] = useState(null)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const loadReadings = async () => {
    try {
      setLoading(true)
      setError('')

      const response = await api.get('/api/water/readings')
      setReadings(response.data)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let cancelled = false

    const loadInitialReadings = async () => {
      try {
        const response = await api.get('/api/water/readings')

        if (!cancelled) {
          setReadings(response.data)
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

    loadInitialReadings()

    return () => {
      cancelled = true
    }
  }, [])

  const handleChange = (event) => {
    const { name, value } = event.target

    setForm((previous) => ({
      ...previous,
      [name]: value
    }))
  }

  const handleSubmit = async (event) => {
    event.preventDefault()

    setSaving(true)
    setError('')
    setSuccess('')
    setSelectedAnalysis(null)

    const measurementFields = [
      'ph_value',
      'turbidity_ntu',
      'conductivity_us_cm',
      'temperature_c',
      'water_level_cm'
    ]

    const hasMeasurement = measurementFields.some(
      (field) => form[field] !== ''
    )

    if (!hasMeasurement) {
      setError('Enter at least one water measurement.')
      setSaving(false)
      return
    }

    const payload = {
      location_name: form.location_name.trim(),
      water_source: form.water_source,
      reading_source: form.reading_source,
      recorded_at: new Date(form.recorded_at).toISOString(),
      notes: form.notes.trim() || null
    }

    measurementFields.forEach((field) => {
      payload[field] =
        form[field] === '' ? null : Number(form[field])
    })

    try {
      await api.post('/api/water/readings', payload)

      setSuccess('Water reading saved successfully!')
      setForm({
        ...initialForm,
        recorded_at: new Date().toISOString().slice(0, 16)
      })

      await loadReadings()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const handleAnalyze = async (readingId) => {
    try {
      setAnalyzingId(readingId)
      setError('')

      const response = await api.get(
        `/api/water/readings/${readingId}/analysis`
      )

      setAnalyses((previous) => ({
        ...previous,
        [readingId]: response.data
      }))

      setSelectedAnalysis(response.data)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setAnalyzingId(null)
    }
  }

  const normalCount = Object.values(analyses).filter(
    (item) => item.monitoring_status === 'normal'
  ).length

  const attentionCount = Object.values(analyses).filter(
    (item) => item.monitoring_status === 'attention_required'
  ).length

  return (
    <div className="water-page">
      <div className="water-heading">
        <div>
          <div className="water-eyebrow">
            <Droplets size={15} />
            WATER RESOURCE MONITORING
          </div>

          <h1>WaterLoop AI</h1>

          <p>
            Monitor water measurements, identify unusual readings
            and support responsible water management.
          </p>
        </div>

        <button
          className="water-refresh"
          onClick={loadReadings}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      <div className="water-stats">
        <div className="water-stat-card">
          <div className="water-stat-icon blue">
            <Waves size={21} />
          </div>
          <div>
            <span>Total Readings</span>
            <strong>{readings.length}</strong>
          </div>
        </div>

        <div className="water-stat-card">
          <div className="water-stat-icon green">
            <CheckCircle size={21} />
          </div>
          <div>
            <span>Normal Analyses</span>
            <strong>{normalCount}</strong>
          </div>
        </div>

        <div className="water-stat-card">
          <div className="water-stat-icon orange">
            <AlertTriangle size={21} />
          </div>
          <div>
            <span>Attention Required</span>
            <strong>{attentionCount}</strong>
          </div>
        </div>
      </div>

      {error && (
        <div className="water-message error">
          <AlertTriangle size={18} />
          {error}
        </div>
      )}

      {success && (
        <div className="water-message success">
          <CheckCircle size={18} />
          {success}
        </div>
      )}

      <div className="water-main-grid">
        <section className="water-panel">
          <div className="water-panel-heading">
            <div className="water-panel-icon">
              <Plus size={20} />
            </div>
            <div>
              <h2>Add Water Reading</h2>
              <p>Enter manual or sample measurements</p>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="water-form">
            <div className="water-field">
              <label>Location Name *</label>
              <input
                type="text"
                name="location_name"
                value={form.location_name}
                onChange={handleChange}
                placeholder="e.g. Community Water Tank"
                minLength={2}
                maxLength={150}
                required
              />
            </div>

            <div className="water-field">
              <label>Water Source *</label>
              <select
                name="water_source"
                value={form.water_source}
                onChange={handleChange}
                required
              >
                <option value="storage_tank">Storage Tank</option>
                <option value="tap">Tap Water</option>
                <option value="borewell">Borewell</option>
                <option value="rainwater">Rainwater</option>
                <option value="lake">Lake</option>
                <option value="river">River</option>
                <option value="other">Other</option>
              </select>
            </div>

            <div className="water-form-divider">
              <FlaskConical size={17} />
              Water Measurements
            </div>

            <div className="water-measurement-grid">
              <div className="water-field">
                <label>pH Value</label>
                <input
                  type="number"
                  name="ph_value"
                  value={form.ph_value}
                  onChange={handleChange}
                  placeholder="0–14"
                  min="0"
                  max="14"
                  step="0.01"
                />
              </div>

              <div className="water-field">
                <label>Turbidity (NTU)</label>
                <input
                  type="number"
                  name="turbidity_ntu"
                  value={form.turbidity_ntu}
                  onChange={handleChange}
                  placeholder="e.g. 2.5"
                  min="0"
                  step="0.01"
                />
              </div>

              <div className="water-field">
                <label>Conductivity (µS/cm)</label>
                <input
                  type="number"
                  name="conductivity_us_cm"
                  value={form.conductivity_us_cm}
                  onChange={handleChange}
                  placeholder="e.g. 450"
                  min="0"
                  step="0.01"
                />
              </div>

              <div className="water-field">
                <label>Temperature (°C)</label>
                <input
                  type="number"
                  name="temperature_c"
                  value={form.temperature_c}
                  onChange={handleChange}
                  placeholder="e.g. 25"
                  min="-10"
                  max="100"
                  step="0.1"
                />
              </div>

              <div className="water-field">
                <label>Water Level (cm)</label>
                <input
                  type="number"
                  name="water_level_cm"
                  value={form.water_level_cm}
                  onChange={handleChange}
                  placeholder="e.g. 80"
                  min="0"
                  step="0.1"
                />
              </div>
            </div>

            <div className="water-field">
              <label>Reading Source</label>
              <select
                name="reading_source"
                value={form.reading_source}
                onChange={handleChange}
              >
                <option value="manual">Manual Reading</option>
                <option value="sample">Sample Data</option>
              </select>
            </div>

            <div className="water-field">
              <label>Recorded At *</label>
              <input
                type="datetime-local"
                name="recorded_at"
                value={form.recorded_at}
                onChange={handleChange}
                required
              />
            </div>

            <div className="water-field">
              <label>Notes</label>
              <textarea
                name="notes"
                value={form.notes}
                onChange={handleChange}
                placeholder="Optional observations..."
                rows="3"
              />
            </div>

            <button
              type="submit"
              className="water-submit"
              disabled={saving}
            >
              {saving ? (
                <>
                  <LoaderCircle size={17} className="water-spinner" />
                  Saving Reading...
                </>
              ) : (
                <>
                  <Plus size={17} />
                  Save Water Reading
                </>
              )}
            </button>
          </form>
        </section>

        <section className="water-panel water-history-panel">
          <div className="water-panel-heading">
            <div className="water-panel-icon">
              <History size={20} />
            </div>
            <div>
              <h2>Reading History</h2>
              <p>Your previously recorded water readings</p>
            </div>
          </div>

          {loading ? (
            <div className="water-empty">
              <LoaderCircle className="water-spinner" size={28} />
              <p>Loading readings...</p>
            </div>
          ) : readings.length === 0 ? (
            <div className="water-empty">
              <Droplets size={34} />
              <h3>No readings yet</h3>
              <p>Add your first water reading using the form.</p>
            </div>
          ) : (
            <div className="water-reading-list">
              {readings.map((reading) => {
                const analysis = analyses[reading.id]

                return (
                  <div className="water-reading-card" key={reading.id}>
                    <div className="water-reading-top">
                      <div>
                        <h3>{reading.location_name}</h3>
                        <span className="water-reading-date">
                          <Clock size={13} />
                          {formatDate(reading.recorded_at)}
                        </span>
                      </div>

                      <span className="water-source-tag">
                        {reading.reading_source}
                      </span>
                    </div>

                    <div className="water-reading-details">
                      {reading.ph_value !== null && (
                        <span>
                          <Gauge size={14} />
                          pH: {reading.ph_value}
                        </span>
                      )}

                      {reading.turbidity_ntu !== null && (
                        <span>
                          <Waves size={14} />
                          Turbidity: {reading.turbidity_ntu} NTU
                        </span>
                      )}

                      {reading.conductivity_us_cm !== null && (
                        <span>
                          <Activity size={14} />
                          Conductivity: {reading.conductivity_us_cm}
                        </span>
                      )}

                      {reading.temperature_c !== null && (
                        <span>
                          <Thermometer size={14} />
                          Temperature: {reading.temperature_c} °C
                        </span>
                      )}

                      {reading.water_level_cm !== null && (
                        <span>
                          <Droplets size={14} />
                          Level: {reading.water_level_cm} cm
                        </span>
                      )}
                    </div>

                    <div className="water-reading-bottom">
                      {analysis && (
                        <span
                          className={
                            analysis.monitoring_status === 'normal'
                              ? 'water-status normal'
                              : 'water-status attention'
                          }
                        >
                          {analysis.monitoring_status === 'normal' ? (
                            <CheckCircle size={14} />
                          ) : (
                            <AlertTriangle size={14} />
                          )}
                          {analysis.monitoring_status === 'normal'
                            ? 'Normal'
                            : 'Attention Required'}
                        </span>
                      )}

                      <button
                        className="water-analyze-button"
                        onClick={() => handleAnalyze(reading.id)}
                        disabled={analyzingId === reading.id}
                      >
                        {analyzingId === reading.id ? (
                          <LoaderCircle
                            size={15}
                            className="water-spinner"
                          />
                        ) : (
                          <Activity size={15} />
                        )}
                        Analyze
                      </button>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </section>
      </div>

      {selectedAnalysis && (
        <section className="water-panel water-analysis-panel">
          <div className="water-panel-heading">
            <div className="water-panel-icon">
              <ShieldAlert size={20} />
            </div>
            <div>
              <h2>Water Monitoring Analysis</h2>
              <p>{selectedAnalysis.location_name}</p>
            </div>
          </div>

          <div
            className={
              selectedAnalysis.monitoring_status === 'normal'
                ? 'water-analysis-status normal'
                : 'water-analysis-status attention'
            }
          >
            {selectedAnalysis.monitoring_status === 'normal' ? (
              <CheckCircle size={22} />
            ) : (
              <AlertTriangle size={22} />
            )}

            <div>
              <strong>
                {selectedAnalysis.monitoring_status === 'normal'
                  ? 'Normal Monitoring Status'
                  : 'Attention Required'}
              </strong>
              <p>
                {selectedAnalysis.monitoring_status === 'normal'
                  ? 'No unusual measurements were identified by the configured rules.'
                  : 'One or more measurements triggered monitoring alerts.'}
              </p>
            </div>
          </div>

          <div className="water-analysis-columns">
            <div>
              <h3>Alerts</h3>

              {selectedAnalysis.alerts.length === 0 ? (
                <p className="water-no-alerts">
                  <CheckCircle size={16} />
                  No unusual measurements detected.
                </p>
              ) : (
                <ul className="water-alert-list">
                  {selectedAnalysis.alerts.map((alert, index) => (
                    <li key={index}>
                      <AlertTriangle size={16} />
                      {alert}
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div>
              <h3>Recommendations</h3>
              <ul className="water-recommendation-list">
                {selectedAnalysis.recommendations.map(
                  (recommendation, index) => (
                    <li key={index}>{recommendation}</li>
                  )
                )}
              </ul>
            </div>
          </div>

          <div className="water-disclaimer">
            <ShieldAlert size={17} />
            {selectedAnalysis.disclaimer}
          </div>
        </section>
      )}

      <div className="water-footer-note">
        <MapPin size={16} />
        WaterLoop AI uses manual and sample readings for preliminary
        monitoring. Laboratory testing is required to assess drinking-water
        safety.
      </div>
    </div>
  )
}

export default WaterLoop
