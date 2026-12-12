
import { useState } from 'react'
import { Leaf, Mail, Lock, User, ArrowRight, Sprout, Eye, EyeOff } from 'lucide-react'
import api from '../services/api'
import './Auth.css'

function Auth({ onAuthenticated }) {
  const [isRegister, setIsRegister] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    role: 'household'
  })

  const updateField = (event) => {
    setForm({
      ...form,
      [event.target.name]: event.target.value
    })
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')
    setLoading(true)

    try {
      if (isRegister) {
        await api.post('/api/auth/register', {
          full_name: form.full_name,
          email: form.email,
          password: form.password,
          role: form.role
        })
      }

      const loginResponse = await api.post('/api/auth/login', {
        email: form.email,
        password: form.password
      })

      const token = loginResponse.data.access_token

      localStorage.setItem('circuvia_token', token)

      const profileResponse = await api.get('/api/auth/me')

      if (onAuthenticated) {
        onAuthenticated(profileResponse.data)
      }
    } catch (err) {
      localStorage.removeItem('circuvia_token')

      const detail = err.response?.data?.detail

      setError(
        typeof detail === 'string'
          ? detail
          : 'Unable to authenticate. Please check your details and try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  const switchMode = () => {
    setIsRegister(!isRegister)
    setError('')
    setForm({
      full_name: '',
      email: '',
      password: '',
      role: 'household'
    })
  }

  return (
    <div className="auth-page">
      <section className="auth-brand-panel">
        <div className="auth-brand">
          <div className="auth-brand-icon">
            <Sprout size={27} />
          </div>
          <div>
            <h2>CIRCUVIA <span>AI</span></h2>
            <p>COMMUNITY CIRCULAR ECOSYSTEM</p>
          </div>
        </div>

        <div className="auth-hero">
          <div className="auth-hero-label">
            <Leaf size={16} />
            A SMARTER, GREENER TOMORROW
          </div>

          <h1>Let's build a<br />circular future<br />together.</h1>

          <p>
            Transform waste into resources, rescue surplus food,
            conserve water and empower your community with AI.
          </p>

          <div className="auth-feature-list">
            <div><Leaf size={17} /> Intelligent waste management</div>
            <div><Sprout size={17} /> Sustainable community exchange</div>
            <div><Lock size={17} /> Secure community accounts</div>
          </div>
        </div>

        <div className="auth-brand-footer">
          Turning resources into opportunities.
        </div>

        <div className="auth-decoration decoration-one" />
        <div className="auth-decoration decoration-two" />
      </section>

      <section className="auth-form-panel">
        <div className="auth-form-container">
          <div className="auth-mobile-logo">
            <div className="auth-brand-icon">
              <Sprout size={24} />
            </div>
            <h2>CIRCUVIA <span>AI</span></h2>
          </div>

          <div className="auth-heading">
            <div className="auth-welcome-tag">
              <Leaf size={14} />
              WELCOME TO CIRCUVIA AI
            </div>

            <h2>{isRegister ? 'Create your account' : 'Welcome back!'}</h2>

            <p>
              {isRegister
                ? 'Join your community and start making a difference.'
                : 'Sign in to continue your sustainability journey.'}
            </p>
          </div>

          <form onSubmit={handleSubmit} className="auth-form">
            {isRegister && (
              <>
                <label htmlFor="full_name">Full name</label>
                <div className="auth-input-wrap">
                  <User size={18} />
                  <input
                    id="full_name"
                    name="full_name"
                    type="text"
                    placeholder="Enter your full name"
                    value={form.full_name}
                    onChange={updateField}
                    minLength={2}
                    maxLength={100}
                    required
                  />
                </div>
              </>
            )}

            <label htmlFor="email">Email address</label>
            <div className="auth-input-wrap">
              <Mail size={18} />
              <input
                id="email"
                name="email"
                type="email"
                placeholder="you@example.com"
                value={form.email}
                onChange={updateField}
                required
              />
            </div>

            <label htmlFor="password">Password</label>
            <div className="auth-input-wrap">
              <Lock size={18} />
              <input
                id="password"
                name="password"
                type={showPassword ? 'text' : 'password'}
                placeholder="Enter your password"
                value={form.password}
                onChange={updateField}
                minLength={isRegister ? 8 : undefined}
                maxLength={128}
                required
              />
              <button
                type="button"
                className="password-toggle"
                onClick={() => setShowPassword(!showPassword)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>

            {isRegister && (
              <>
                <label htmlFor="role">Account type</label>
                <select
                  id="role"
                  name="role"
                  value={form.role}
                  onChange={updateField}
                  className="auth-select"
                >
                  <option value="household">Household</option>
                  <option value="business">Business</option>
                  <option value="ngo">NGO</option>
                  <option value="recycler">Recycler</option>
                </select>
              </>
            )}

            {error && (
              <div className="auth-error" role="alert">
                {error}
              </div>
            )}

            <button
              type="submit"
              className="auth-submit"
              disabled={loading}
            >
              {loading
                ? 'Please wait...'
                : isRegister
                  ? 'Create account'
                  : 'Sign in'}
              {!loading && <ArrowRight size={18} />}
            </button>
          </form>

          <div className="auth-switch">
            {isRegister
              ? 'Already have an account?'
              : "Don't have an account?"}

            <button type="button" onClick={switchMode}>
              {isRegister ? 'Sign in' : 'Create account'}
            </button>
          </div>

          <div className="auth-security">
            <Lock size={13} />
            Secure authentication powered by CIRCUVIA AI
          </div>
        </div>
      </section>
    </div>
  )
}

export default Auth
