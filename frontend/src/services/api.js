
import axios from 'axios'

const api = axios.create({
  baseURL: 'http://127.0.0.1:8000',
  headers: {
    'Content-Type': 'application/json'
  },

  // Allow enough time for the AI model to load and classify an image.
  timeout: 120000
})

// Attach the saved authentication token to API requests.
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('circuvia_token')

    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }

    return config
  },
  (error) => Promise.reject(error)
)

// Handle expired or invalid authentication.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('circuvia_token')
    }

    return Promise.reject(error)
  }
)

export default api
