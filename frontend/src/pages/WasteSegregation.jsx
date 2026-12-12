
import { useEffect, useMemo, useState } from 'react'
import {
  Upload,
  Recycle,
  Image as ImageIcon,
  LoaderCircle,
  CheckCircle,
  AlertCircle,
  History,
  Sparkles,
  RefreshCw,
  Leaf,
  ShieldCheck
} from 'lucide-react'
import api from '../services/api'
import './WasteSegregation.css'

const categories = [
  'cardboard',
  'e_waste',
  'glass',
  'metal',
  'organic',
  'paper',
  'plastic',
  'textile',
  'trash'
]

const formatCategory = (category = '') => {
  const labels = {
    e_waste: 'E-waste'
  }

  return labels[category] ||
    category.charAt(0).toUpperCase() + category.slice(1)
}

function WasteSegregation() {
  const [selectedFile, setSelectedFile] = useState(null)
  const [result, setResult] = useState(null)
  const [history, setHistory] = useState([])
  const [confirmedCategory, setConfirmedCategory] = useState('')
  const [loading, setLoading] = useState(false)
  const [historyLoading, setHistoryLoading] = useState(true)
  const [confirming, setConfirming] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const preview = useMemo(
    () => (selectedFile ? URL.createObjectURL(selectedFile) : ''),
    [selectedFile]
  )

  useEffect(() => {
    let cancelled = false

    const loadInitialHistory = async () => {
      try {
        const response = await api.get('/api/waste/history')

        if (cancelled) return

        setHistory(
          Array.isArray(response.data) ? response.data : []
        )
      } catch (err) {
        console.error('History loading error:', err)

        if (!cancelled) {
          setError(
            err.response?.data?.detail ||
            'Unable to load classification history.'
          )
        }
      } finally {
        if (!cancelled) {
          setHistoryLoading(false)
        }
      }
    }

    loadInitialHistory()

    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    if (!preview) return

    return () => URL.revokeObjectURL(preview)
  }, [preview])

  const loadHistory = async () => {
    try {
      setHistoryLoading(true)

      const response = await api.get('/api/waste/history')

      setHistory(
        Array.isArray(response.data) ? response.data : []
      )
    } catch (err) {
      console.error('History loading error:', err)

      setError(
        err.response?.data?.detail ||
        'Unable to load classification history.'
      )
    } finally {
      setHistoryLoading(false)
    }
  }

  const handleFileChange = (event) => {
    const file = event.target.files?.[0]

    setError('')
    setMessage('')
    setResult(null)
    setConfirmedCategory('')

    if (!file) return

    const allowedTypes = [
      'image/jpeg',
      'image/png',
      'image/webp'
    ]

    if (!allowedTypes.includes(file.type)) {
      setError('Please select a JPG, PNG or WEBP image.')
      setSelectedFile(null)
      event.target.value = ''
      return
    }

    if (file.size > 5 * 1024 * 1024) {
      setError('Image size must not exceed 5 MB.')
      setSelectedFile(null)
      event.target.value = ''
      return
    }

    setSelectedFile(file)
  }

  const handleUpload = async () => {
    if (!selectedFile) {
      setError('Please select an image before classifying.')
      return
    }

    try {
      setLoading(true)
      setError('')
      setMessage('')
      setResult(null)

      const formData = new FormData()

      // The backend expects the field name "image".
      formData.append(
        'image',
        selectedFile,
        selectedFile.name
      )

      const response = await api.post(
        '/api/waste/upload',
        formData,
        {
          timeout: 120000,
          headers: {
            'Content-Type': 'multipart/form-data'
          }
        }
      )

      const data = response.data

      if (!data || !data.predicted_category) {
        throw new Error(
          'The server did not return a valid waste classification.'
        )
      }

      setResult(data)

      setConfirmedCategory(
        data.predicted_category || ''
      )

      setMessage(
        'Waste image classified successfully.'
      )

      await loadHistory()

    } catch (err) {
      console.error(
        'Waste classification error:',
        err
      )

      console.error(
        'Server response:',
        err.response?.data
      )

      const detail = err.response?.data?.detail

      let errorMessage

      if (err.code === 'ECONNABORTED') {
        errorMessage =
          'AI classification timed out. Please try again.'
      } else if (!err.response) {
        errorMessage =
          'Cannot connect to the backend. Check that the server is running.'
      } else if (Array.isArray(detail)) {
        errorMessage = detail
          .map((item) => {
            const field = item.loc?.join('.')
            return `${field}: ${item.msg}`
          })
          .join(', ')
      } else if (typeof detail === 'string') {
        errorMessage = detail
      } else {
        errorMessage =
          err.message ||
          'Image classification failed. Please try again.'
      }

      setError(errorMessage)

    } finally {
      setLoading(false)
    }
  }

  const handleConfirm = async () => {
    if (!result?.classification_id || !confirmedCategory) {
      setError('Please select a valid waste category.')
      return
    }

    try {
      setConfirming(true)
      setError('')
      setMessage('')

      const response = await api.post(
        `/api/waste/${result.classification_id}/confirm`,
        {
          confirmed_category: confirmedCategory
        }
      )

      setResult((previous) => ({
        ...previous,
        ...response.data
      }))

      setMessage(
        'Your waste category has been confirmed successfully.'
      )

      await loadHistory()

    } catch (err) {
      console.error(
        'Category confirmation error:',
        err
      )

      setError(
        err.response?.data?.detail ||
        'Unable to confirm the waste category.'
      )

    } finally {
      setConfirming(false)
    }
  }

  const getConfidence = (item) => {
    if (
      typeof item?.confidence_percentage === 'number'
    ) {
      return item.confidence_percentage
    }

    return (item?.confidence_score || 0) * 100
  }

  const formatDate = (date) => {
    if (!date) return 'Date unavailable'

    return new Date(date).toLocaleString()
  }

  const resetUpload = () => {
    setSelectedFile(null)
    setResult(null)
    setConfirmedCategory('')
    setMessage('')
    setError('')

    const input = document.getElementById(
      'waste-image-input'
    )

    if (input) {
      input.value = ''
    }
  }

  const confidence = result
    ? Math.min(
        100,
        Math.max(0, getConfidence(result))
      )
    : 0

  return (
    <div className="waste-page">

      <section className="waste-intro">
        <div>
          <div className="waste-eyebrow">
            <Sparkles size={15} />
            AI-POWERED WASTE MANAGEMENT
          </div>

          <h2>AI Smart Waste Segregation</h2>

          <p>
            Transform waste management with artificial
            intelligence. Upload an image to identify its
            waste category and receive practical disposal
            recommendations.
          </p>

          <div className="waste-intro-stats">
            <span>
              <ShieldCheck size={15} />
              AI-powered classification
            </span>

            <span>
              <Leaf size={15} />
              Sustainable disposal
            </span>
          </div>
        </div>

        <div className="waste-intro-icon">
          <Recycle size={42} />
        </div>
      </section>

      <div className="waste-category-strip">
        <div>
          <strong>9</strong>
          <span>Waste categories</span>
        </div>

        <div>
          <strong>AI</strong>
          <span>Image recognition</span>
        </div>

        <div>
          <strong>24/7</strong>
          <span>Smart segregation</span>
        </div>
      </div>

      <div className="waste-content-grid">

        <section className="waste-panel upload-panel">

          <div className="waste-panel-heading">
            <div>
              <h3>Upload waste image</h3>
              <p>
                Supported formats: JPG, PNG and WEBP ·
                Maximum 5 MB
              </p>
            </div>

            <div className="waste-heading-icon">
              <Upload size={20} />
            </div>
          </div>

          <label
            htmlFor="waste-image-input"
            className={`waste-dropzone ${
              preview ? 'has-preview' : ''
            }`}
          >
            {preview ? (
              <img
                src={preview}
                alt="Selected waste"
                className="waste-image-preview"
              />
            ) : (
              <>
                <div className="waste-upload-icon">
                  <ImageIcon size={31} />
                </div>

                <h4>Choose a waste image</h4>

                <p>
                  Click here to browse your device
                </p>

                <span className="waste-upload-hint">
                  Select an image of an individual waste item
                </span>
              </>
            )}
          </label>

          <input
            id="waste-image-input"
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={handleFileChange}
            hidden
          />

          {selectedFile && (
            <div className="waste-selected-file">
              <ImageIcon size={17} />
              <span>{selectedFile.name}</span>
            </div>
          )}

          <button
            className="waste-primary-button"
            onClick={handleUpload}
            disabled={!selectedFile || loading}
          >
            {loading ? (
              <>
                <LoaderCircle
                  className="waste-spin"
                  size={18}
                />
                Classifying image...
              </>
            ) : (
              <>
                <Sparkles size={18} />
                Classify Waste
              </>
            )}
          </button>

          <button
            className="waste-reset-button"
            onClick={resetUpload}
            disabled={loading || confirming}
          >
            <RefreshCw size={15} />
            Start another classification
          </button>

          <div className="waste-supported-info">
            <ShieldCheck size={16} />
            Your image is processed by the integrated AI model.
          </div>

        </section>

        <section className="waste-panel result-panel">

          <div className="waste-panel-heading">
            <div>
              <h3>AI classification result</h3>
              <p>
                Results generated by the waste classification model
              </p>
            </div>

            <div className="waste-heading-icon">
              <Recycle size={20} />
            </div>
          </div>

          {!result ? (
            <div className="waste-empty-result">
              <div className="waste-empty-icon">
                <Sparkles size={32} />
              </div>

              <h4>Waiting for image analysis</h4>

              <p>
                Upload an image and click Classify Waste
                to see the AI prediction here.
              </p>

              <div className="waste-empty-categories">
                {categories.map((category) => (
                  <span key={category}>
                    {formatCategory(category)}
                  </span>
                ))}
              </div>
            </div>
          ) : (
            <div className="waste-result-details">

              <div className="waste-result-status">
                <CheckCircle size={17} />
                Classification completed

                {result.needs_review && (
                  <span className="waste-review-badge">
                    <AlertCircle size={13} />
                    Check before recycling
                  </span>
                )}
              </div>

              <div className="waste-category-result">
                <span>Predicted category</span>

                <h2>
                  {formatCategory(
                    result.predicted_category
                  )}
                </h2>

                <span className="waste-category-label">
                  AI prediction
                </span>
              </div>

              <div className="waste-confidence">
                <div className="waste-confidence-heading">
                  <span>Model confidence</span>

                  <strong>
                    {confidence.toFixed(2)}%
                  </strong>
                </div>

                <div className="waste-progress-track">
                  <div
                    className="waste-progress-fill"
                    style={{
                      width: `${confidence}%`
                    }}
                  />
                </div>

                <p className="waste-confidence-note">
                  Confidence represents the model's prediction
                  score, not a guarantee of classification accuracy.
                </p>
              </div>

              {Array.isArray(result.warnings) &&
                result.warnings.length > 0 && (
                  <div className="waste-warning-box">
                    <h4>
                      <AlertCircle size={17} />
                      Improve this result
                    </h4>

                    <ul>
                      {result.warnings.map((warning) => (
                        <li key={warning}>{warning}</li>
                      ))}
                    </ul>
                  </div>
                )}

              {Array.isArray(result.top_predictions) &&
                result.top_predictions.length > 1 && (
                  <div className="waste-alternatives">
                    <h4>Other possible categories</h4>

                    <div className="waste-alternative-list">
                      {result.top_predictions
                        .slice(1)
                        .map((prediction) => (
                          <button
                            key={prediction.category}
                            type="button"
                            className="waste-alternative-chip"
                            onClick={() =>
                              setConfirmedCategory(
                                prediction.category
                              )
                            }
                            disabled={!!result.confirmed_category}
                          >
                            <strong>
                              {formatCategory(prediction.category)}
                            </strong>

                            <span>
                              {Number(
                                prediction.confidence_percentage || 0
                              ).toFixed(1)}
                              %
                            </span>
                          </button>
                        ))}
                    </div>
                  </div>
                )}

              <div className="waste-guidance">
                <h4>
                  <Recycle size={17} />
                  Disposal guidance
                </h4>

                <p>
                  {result.disposal_guidance}
                </p>
              </div>

              <div className="waste-confirm-section">

                <h4>Confirm or correct the prediction</h4>

                <p>
                  Select the correct category based on
                  the uploaded image.
                </p>

                <select
                  value={confirmedCategory}
                  onChange={(event) =>
                    setConfirmedCategory(event.target.value)
                  }
                  disabled={
                    confirming ||
                    !!result.confirmed_category
                  }
                >
                  <option value="">
                    Select category
                  </option>

                  {categories.map((category) => (
                    <option
                      key={category}
                      value={category}
                    >
                      {formatCategory(category)}
                    </option>
                  ))}
                </select>

                {result.confirmed_category ? (
                  <div className="waste-confirmed-label">
                    <CheckCircle size={16} />
                    Confirmed as{' '}
                    {formatCategory(
                      result.confirmed_category
                    )}
                  </div>
                ) : (
                  <button
                    className="waste-confirm-button"
                    onClick={handleConfirm}
                    disabled={
                      !confirmedCategory || confirming
                    }
                  >
                    {confirming ? (
                      <>
                        <LoaderCircle
                          className="waste-spin"
                          size={17}
                        />
                        Saving confirmation...
                      </>
                    ) : (
                      <>
                        <CheckCircle size={17} />
                        Confirm category
                      </>
                    )}
                  </button>
                )}

              </div>
            </div>
          )}

        </section>
      </div>

      {message && (
        <div className="waste-message success">
          <CheckCircle size={18} />
          {message}
        </div>
      )}

      {error && (
        <div className="waste-message error">
          <AlertCircle size={18} />
          {error}
        </div>
      )}

      <section className="waste-panel waste-history-panel">

        <div className="waste-panel-heading">
          <div>
            <h3>Classification history</h3>
            <p>
              Your previously analysed waste images
            </p>
          </div>

          <button
            className="waste-history-refresh"
            onClick={loadHistory}
            disabled={historyLoading}
            title="Refresh history"
          >
            <RefreshCw size={17} />
          </button>
        </div>

        {historyLoading ? (
          <div className="waste-history-empty">
            <LoaderCircle
              className="waste-spin"
              size={22}
            />
            Loading classification history...
          </div>
        ) : history.length === 0 ? (
          <div className="waste-history-empty">
            <History size={25} />
            No classification history available yet.
          </div>
        ) : (
          <div className="waste-history-list">

            {history.map((item) => (
              <div
                className="waste-history-item"
                key={item.id}
              >
                <div className="waste-history-icon">
                  <Recycle size={21} />
                </div>

                <div className="waste-history-info">
                  <strong>
                    {formatCategory(
                      item.predicted_category
                    )}
                  </strong>

                  <span>
                    Classification #{item.id} ·{' '}
                    {formatDate(item.created_at)}
                  </span>

                  {item.confirmed_category && (
                    <span className="waste-history-confirmed">
                      Confirmed:{' '}
                      {formatCategory(
                        item.confirmed_category
                      )}
                    </span>
                  )}
                </div>

                <div className="waste-history-confidence">
                  <strong>
                    {getConfidence(item).toFixed(1)}%
                  </strong>

                  <span>Confidence</span>
                </div>
              </div>
            ))}

          </div>
        )}

      </section>
    </div>
  )
}

export default WasteSegregation
