
import { useEffect, useState } from 'react'
import api from './services/api'
import {
  LayoutDashboard,
  Recycle,
  Utensils,
  Droplets,
  Building2,
  ArrowLeftRight,
  Trophy,
  Leaf,
  Bell,
  Search,
  ChevronRight,
  Menu,
  X,
  Sparkles,
  TrendingUp,
  Package,
  Activity,
  Clock,
  Plus,
  ArrowUpRight,
  Sprout,
  LogOut
} from 'lucide-react'

import Auth from './pages/Auth'
import WasteSegregation from './pages/WasteSegregation'
import FoodRescue from './pages/FoodRescue'
import WaterLoop from './pages/WaterLoop'
import ResourceRecovery from './pages/ResourceRecovery'
import CommunityExchange from './pages/CommunityExchange'

import './App.css'

const navigation = [
  { title: 'Overview', icon: LayoutDashboard },
  { title: 'AI Waste Segregation', icon: Recycle },
  { title: 'Surplus Food Rescue', icon: Utensils },
  { title: 'WaterLoop AI', icon: Droplets },
  { title: 'Resource Recovery', icon: Building2 },
  { title: 'Community Exchange', icon: ArrowLeftRight },
  { title: 'Green Points', icon: Trophy },
  { title: 'Environmental Impact', icon: Leaf }
]

const modules = [
  {
    title: 'AI Waste Segregation',
    description: 'Identify, classify and find the right way to process waste.',
    icon: Recycle,
    color: 'green',
    tag: 'AI Powered'
  },
  {
    title: 'Surplus Food Rescue',
    description: 'Connect surplus food with people and communities in need.',
    icon: Utensils,
    color: 'orange',
    tag: 'Food Rescue'
  },
  {
    title: 'WaterLoop AI',
    description: 'Monitor water resources and identify unusual readings.',
    icon: Droplets,
    color: 'blue',
    tag: 'Smart Monitoring'
  },
  {
    title: 'Resource Recovery',
    description: 'Match recyclable materials with suitable recovery facilities.',
    icon: Building2,
    color: 'purple',
    tag: 'Smart Matching'
  },
  {
    title: 'Community Exchange',
    description: 'Share, exchange and reuse resources within communities.',
    icon: ArrowLeftRight,
    color: 'teal',
    tag: 'Circular Economy'
  },
  {
    title: 'Green Points',
    description: 'Earn rewards for verified sustainable activities.',
    icon: Trophy,
    color: 'yellow',
    tag: 'Rewards'
  },
  {
    title: 'Environmental Impact',
    description: 'Track waste diverted, food rescued and resources reused.',
    icon: Leaf,
    color: 'green',
    tag: 'Impact Tracking'
  }
]

const emptyDashboardData = {
  loading: true,
  error: '',
  balance: null,
  impact: null,
  pointsHistory: [],
  impactHistory: []
}

function App() {
  const [user, setUser] = useState(null)
  const [checkingSession, setCheckingSession] = useState(true)
  const [activePage, setActivePage] = useState('Overview')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [dashboardData, setDashboardData] = useState(emptyDashboardData)

  // Validate the saved login session.
  useEffect(() => {
    const validateSession = async () => {
      const token = localStorage.getItem('circuvia_token')

      if (!token) {
        localStorage.removeItem('circuvia_user')
        setCheckingSession(false)
        return
      }

      try {
        const response = await api.get('/api/auth/me')
        const profile = response.data

        localStorage.setItem('circuvia_user', JSON.stringify(profile))
        setUser(profile)
      } catch {
        localStorage.removeItem('circuvia_token')
        localStorage.removeItem('circuvia_user')
        setUser(null)
      } finally {
        setCheckingSession(false)
      }
    }

    validateSession()
  }, [])

  // Load account-specific Green Points and Environmental Impact.
  useEffect(() => {
    if (!user?.id) {
      return
    }

    let cancelled = false

    const loadDashboardData = async () => {
      const results = await Promise.allSettled([
        api.get('/api/green-points/balance'),
        api.get('/api/green-points/history'),
        api.get('/api/environmental-impact/summary'),
        api.get('/api/environmental-impact/history')
      ])

      if (cancelled) return

      const [balance, pointsHistory, impact, impactHistory] = results

      setDashboardData({
        loading: false,
        error: results.some((result) => result.status === 'rejected')
          ? 'Some dashboard information could not be loaded. Please refresh the page.'
          : '',
        balance:
          balance.status === 'fulfilled' ? balance.value.data : null,
        pointsHistory:
          pointsHistory.status === 'fulfilled'
            ? pointsHistory.value.data
            : [],
        impact:
          impact.status === 'fulfilled' ? impact.value.data : null,
        impactHistory:
          impactHistory.status === 'fulfilled'
            ? impactHistory.value.data
            : []
      })
    }

    loadDashboardData()

    return () => {
      cancelled = true
    }
  }, [user?.id])

  const handleAuthenticated = (profile) => {
    localStorage.setItem('circuvia_user', JSON.stringify(profile))
    setUser(profile)
  }

  const handleLogout = () => {
    localStorage.removeItem('circuvia_token')
    localStorage.removeItem('circuvia_user')
    setUser(null)
    setDashboardData(emptyDashboardData)
    setActivePage('Overview')
  }

  const handleNavigation = (page) => {
    setActivePage(page)
    setSidebarOpen(false)
  }

  if (checkingSession) {
    return (
      <div className="auth-loading">
        <div className="auth-loading-spinner" />
        <p>Verifying your CIRCUVIA AI session...</p>
      </div>
    )
  }

  if (!user) {
    return <Auth onAuthenticated={handleAuthenticated} />
  }

  const activeModule = modules.find(
    (module) => module.title === activePage
  )

  return (
    <div className="app-shell">
      {sidebarOpen && (
        <div
          className="sidebar-overlay"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside className={`sidebar ${sidebarOpen ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <div className="brand-icon">
            <Sprout size={25} />
          </div>

          <div className="brand-text">
            <h2>
              CIRCUVIA <span>AI</span>
            </h2>
            <p>COMMUNITY CIRCULAR ECOSYSTEM</p>
          </div>

          <button
            className="mobile-close"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
          >
            <X size={20} />
          </button>
        </div>

        <div className="sidebar-label">WORKSPACE</div>

        <nav className="navigation">
          {navigation.map((item) => {
            const Icon = item.icon
            const isActive = activePage === item.title

            return (
              <button
                key={item.title}
                className={`nav-item ${isActive ? 'active' : ''}`}
                onClick={() => handleNavigation(item.title)}
              >
                <Icon size={19} strokeWidth={1.8} />
                <span>{item.title}</span>
                {isActive && <span className="active-indicator" />}
              </button>
            )
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-promo">
            <div className="promo-icon">
              <Sparkles size={19} />
            </div>

            <h4>Small actions. Big impact.</h4>
            <p>
              Build a sustainable future through everyday community actions.
            </p>

            <div className="promo-decoration">
              <Leaf size={54} />
            </div>
          </div>

          <div className="sidebar-footer">
            <div className="avatar">
              {user.full_name?.charAt(0)?.toUpperCase() || 'U'}
            </div>

            <div className="profile-info">
              <strong>{user.full_name}</strong>
              <span>{user.role}</span>
            </div>

            <button
              className="logout-button"
              onClick={handleLogout}
              title="Log out"
              aria-label="Log out"
            >
              <LogOut size={17} />
            </button>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="mobile-menu"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={22} />
            </button>

            <div>
              <div className="breadcrumb">
                Workspace / <strong>{activePage}</strong>
              </div>

              <h1>
                {activePage === 'Overview' ? 'Dashboard' : activePage}
              </h1>
            </div>
          </div>

          <div className="topbar-actions">
            <div className="search-box">
              <Search size={17} />
              <input type="text" placeholder="Search anything..." />
              <span>⌘ K</span>
            </div>

            <button
              className="icon-button notification-button"
              aria-label="Notifications"
            >
              <Bell size={19} />
              <span className="notification-dot" />
            </button>

            <div className="top-avatar">
              {user.full_name?.charAt(0)?.toUpperCase() || 'U'}
            </div>
          </div>
        </header>

        {activePage === 'Overview' ? (
          <div className="dashboard-content">
            <section className="welcome-banner">
              <div className="welcome-content">
                <div className="welcome-label">
                  <Sparkles size={15} />
                  <span>YOUR CIRCULAR COMMUNITY STARTS HERE</span>
                </div>

                <h2>
                  Turning waste into wealth,
                  <br />
                  one action at a time.
                </h2>

                <p>
                  Welcome, {user.full_name}! Your integrated platform
                  for smarter resource management and a greener future.
                </p>

                <button
                  className="welcome-button"
                  onClick={() => handleNavigation('AI Waste Segregation')}
                >
                  Explore the ecosystem <ArrowUpRight size={17} />
                </button>
              </div>

              <div className="welcome-art">
                <div className="art-circle circle-one" />
                <div className="art-circle circle-two" />

                <div className="art-leaf">
                  <Sprout size={110} strokeWidth={1.1} />
                </div>

                <div className="art-floating floating-one">
                  <Recycle size={25} />
                </div>

                <div className="art-floating floating-two">
                  <Leaf size={23} />
                </div>

                <div className="art-floating floating-three">
                  <Droplets size={22} />
                </div>
              </div>
            </section>

            <section className="section-block">
              <div className="section-heading">
                <div>
                  <div className="eyebrow">
                    YOUR COMMUNITY AT A GLANCE
                  </div>
                  <h2>Impact overview</h2>
                </div>

                <span className="demo-label">LIVE ACCOUNT DATA</span>
              </div>

              {dashboardData.loading ? (
                <p>Loading your account information...</p>
              ) : (
                <>
                  {dashboardData.error && (
                    <p role="alert">{dashboardData.error}</p>
                  )}

                  <div className="stats-grid">
                    <StatCard
                      icon={Recycle}
                      label="Waste diverted"
                      value={formatKg(
                        dashboardData.impact?.total_waste_diverted_kg
                      )}
                      detail="Recorded waste recovery"
                      color="green"
                    />

                    <StatCard
                      icon={Utensils}
                      label="Food rescued"
                      value={formatKg(
                        dashboardData.impact?.total_food_rescued_kg
                      )}
                      detail="Recorded food rescue weight"
                      color="orange"
                    />

                    <StatCard
                      icon={Package}
                      label="Resources reused"
                      value={formatKg(
                        dashboardData.impact?.total_resources_reused_kg
                      )}
                      detail="Completed resource exchanges"
                      color="blue"
                    />

                    <StatCard
                      icon={Trophy}
                      label="Green points"
                      value={formatNumber(
                        dashboardData.balance?.current_balance
                      )}
                      detail="Your current reward balance"
                      color="purple"
                    />
                  </div>
                </>
              )}
            </section>

            <section className="section-block modules-section">
              <div className="section-heading">
                <div>
                  <div className="eyebrow">ONE CONNECTED ECOSYSTEM</div>
                  <h2>Explore your modules</h2>

                  <p className="section-description">
                    Everything your community needs to close the resource loop.
                  </p>
                </div>

                <button
                  className="text-button"
                  onClick={() => handleNavigation('AI Waste Segregation')}
                >
                  Explore modules <ChevronRight size={17} />
                </button>
              </div>

              <div className="modules-grid">
                {modules.map((module) => (
                  <ModuleCard
                    key={module.title}
                    module={module}
                    onClick={() => handleNavigation(module.title)}
                  />
                ))}
              </div>
            </section>

            <section className="bottom-grid">
              <div className="activity-panel">
                <div className="panel-heading">
                  <div>
                    <div className="eyebrow">RECENT ACTIVITY</div>
                    <h3>Your recorded contributions</h3>
                  </div>

                  <Activity size={19} />
                </div>

                {dashboardData.loading ? (
                  <p>Loading activity...</p>
                ) : dashboardData.impactHistory.length > 0 ? (
                  dashboardData.impactHistory.slice(0, 4).map((item) => (
                    <ActivityItem
                      key={item.id}
                      icon={getActivityIcon(item.activity_type)}
                      title={item.activity_type.replaceAll('_', ' ')}
                      detail={item.description || 'Environmental activity recorded'}
                      time={formatDate(item.created_at)}
                      color="green"
                    />
                  ))
                ) : (
                  <p>No environmental activities recorded yet.</p>
                )}
              </div>

              <div className="quick-panel">
                <div className="eyebrow">QUICK ACTIONS</div>
                <h3>Make a difference today</h3>

                <p>
                  Take a simple action to contribute to your circular community.
                </p>

                <QuickAction
                  icon={Recycle}
                  title="Classify waste"
                  onClick={() => handleNavigation('AI Waste Segregation')}
                />

                <QuickAction
                  icon={Plus}
                  title="List surplus food"
                  onClick={() => handleNavigation('Surplus Food Rescue')}
                />

                <QuickAction
                  icon={ArrowLeftRight}
                  title="Exchange a resource"
                  onClick={() => handleNavigation('Community Exchange')}
                />
              </div>
            </section>

            <footer className="dashboard-footer">
              <span>© 2026 CIRCUVIA AI</span>
              <span>Turning resources into opportunities.</span>
            </footer>
          </div>
        ) : activePage === 'AI Waste Segregation' ? (
          <WasteSegregation />
        ) : activePage === 'Surplus Food Rescue' ? (
          <FoodRescue />
        ) : activePage === 'WaterLoop AI' ? (
          <WaterLoop />
        ) : activePage === 'Resource Recovery' ? (
          <ResourceRecovery user={user} />
        ) : activePage === 'Community Exchange' ? (
          <CommunityExchange user={user} />
        ) : activePage === 'Green Points' ? (
          <GreenPointsPage data={dashboardData} />
        ) : activePage === 'Environmental Impact' ? (
          <EnvironmentalImpactPage data={dashboardData} />
        ) : (
          <div className="module-placeholder">
            <div className={`placeholder-icon ${activeModule?.color || 'green'}`}>
              {activeModule && <activeModule.icon size={38} />}
            </div>

            <div className="eyebrow">CIRCUVIA AI MODULE</div>
            <h2>{activePage}</h2>

            <p>
              {activeModule?.description ||
                'Explore your community circular ecosystem.'}
            </p>

            <div className="coming-soon">
              <Clock size={16} />
              <span>Module interface is being developed</span>
            </div>

            <button
              className="welcome-button"
              onClick={() => handleNavigation('Overview')}
            >
              Return to dashboard <ArrowUpRight size={17} />
            </button>
          </div>
        )}
      </main>
    </div>
  )
}

function GreenPointsPage({ data }) {
  const balance = data.balance

  return (
    <div className="dashboard-content">
      <section className="section-block">
        <div className="section-heading">
          <div>
            <div className="eyebrow">YOUR REWARDS</div>
            <h2>Green Points balance</h2>
            <p className="section-description">
              Earn points through verified sustainable activities.
            </p>
          </div>
          <Trophy size={28} />
        </div>

        {data.loading ? (
          <p>Loading Green Points...</p>
        ) : balance ? (
          <>
            <div className="stats-grid">
              <StatCard
                icon={Trophy}
                label="Current balance"
                value={formatNumber(balance.current_balance)}
                detail="Available Green Points"
                color="purple"
              />
              <StatCard
                icon={TrendingUp}
                label="Total earned"
                value={formatNumber(balance.total_points_earned)}
                detail="Points earned from activities"
                color="green"
              />
              <StatCard
                icon={Package}
                label="Total spent"
                value={formatNumber(balance.total_points_spent)}
                detail="Points used"
                color="orange"
              />
            </div>
          </>
        ) : (
          <p>Green Points balance could not be loaded.</p>
        )}

        {data.error && <p role="alert">{data.error}</p>}
      </section>

      <section className="section-block">
        <div className="activity-panel">
          <div className="panel-heading">
            <div>
              <div className="eyebrow">REWARD RECORDS</div>
              <h3>Green Points history</h3>
            </div>
            <Activity size={19} />
          </div>

          {data.loading ? (
            <p>Loading reward history...</p>
          ) : data.pointsHistory.length > 0 ? (
            data.pointsHistory.map((item) => (
              <ActivityItem
                key={item.id}
                icon={Trophy}
                title={item.activity_type.replaceAll('_', ' ')}
                detail={item.description}
                time={`${item.transaction_type} · ${formatDate(item.created_at)}`}
                color="green"
              />
            ))
          ) : (
            <p>No reward transactions recorded yet.</p>
          )}
        </div>
      </section>
    </div>
  )
}

function EnvironmentalImpactPage({ data }) {
  const impact = data.impact

  return (
    <div className="dashboard-content">
      <section className="section-block">
        <div className="section-heading">
          <div>
            <div className="eyebrow">YOUR SUSTAINABILITY RECORD</div>
            <h2>Environmental Impact</h2>
            <p className="section-description">
              View the environmental activities recorded for your account.
            </p>
          </div>
          <Leaf size={28} />
        </div>

        {data.loading ? (
          <p>Loading environmental impact...</p>
        ) : impact ? (
          <div className="stats-grid">
            <StatCard
              icon={Recycle}
              label="Waste diverted"
              value={formatKg(impact.total_waste_diverted_kg)}
              detail="Recorded waste recovery"
              color="green"
            />
            <StatCard
              icon={Utensils}
              label="Food rescued"
              value={formatKg(impact.total_food_rescued_kg)}
              detail="Recorded food rescue weight"
              color="orange"
            />
            <StatCard
              icon={Package}
              label="Resources reused"
              value={formatKg(impact.total_resources_reused_kg)}
              detail="Recorded resource reuse"
              color="blue"
            />
            <StatCard
              icon={Droplets}
              label="Water saved"
              value={`${formatNumber(impact.total_water_saved_liters)} L`}
              detail="Recorded water savings"
              color="purple"
            />
            <StatCard
              icon={Leaf}
              label="CO₂e saved"
              value={formatKg(impact.total_co2e_saved_kg)}
              detail="Recorded CO₂e savings"
              color="green"
            />
            <StatCard
              icon={Activity}
              label="Total activities"
              value={formatNumber(impact.total_activities)}
              detail="Recorded impact activities"
              color="blue"
            />
          </div>
        ) : (
          <p>Environmental impact summary could not be loaded.</p>
        )}

        {data.error && <p role="alert">{data.error}</p>}
      </section>

      <section className="section-block">
        <div className="activity-panel">
          <div className="panel-heading">
            <div>
              <div className="eyebrow">IMPACT RECORDS</div>
              <h3>Environmental activity history</h3>
            </div>
            <Activity size={19} />
          </div>

          {data.loading ? (
            <p>Loading impact history...</p>
          ) : data.impactHistory.length > 0 ? (
            data.impactHistory.map((item) => (
              <ActivityItem
                key={item.id}
                icon={getActivityIcon(item.activity_type)}
                title={item.activity_type.replaceAll('_', ' ')}
                detail={item.description}
                time={formatDate(item.created_at)}
                color="green"
              />
            ))
          ) : (
            <p>No environmental activities recorded yet.</p>
          )}
        </div>
      </section>

      <p className="section-description">
        Values are based on recorded application activities. They are not
        independent measurements of environmental savings.
      </p>
    </div>
  )
}

function formatNumber(value) {
  if (value === null || value === undefined) return '—'
  return Number(value).toLocaleString('en-IN', {
    maximumFractionDigits: 2
  })
}

function formatKg(value) {
  if (value === null || value === undefined) return '—'
  return `${formatNumber(value)} kg`
}

function formatDate(value) {
  if (!value) return 'Date unavailable'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return 'Date unavailable'

  return date.toLocaleString()
}

function getActivityIcon(activityType) {
  if (activityType?.includes('food')) return Utensils
  if (activityType?.includes('water')) return Droplets
  if (activityType?.includes('waste')) return Recycle
  return ArrowLeftRight
}

function StatCard({ icon: Icon, label, value, detail, color }) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${color}`}>
        <Icon size={21} />
      </div>

      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>

      <div className="stat-detail">
        <TrendingUp size={13} />
        <span>{detail}</span>
      </div>
    </div>
  )
}

function ModuleCard({ module, onClick }) {
  const Icon = module.icon

  return (
    <button className="module-card" onClick={onClick}>
      <div className="module-card-top">
        <div className={`module-icon ${module.color}`}>
          <Icon size={23} />
        </div>

        <ArrowUpRight className="module-arrow" size={19} />
      </div>

      <span className="module-tag">{module.tag}</span>
      <h3>{module.title}</h3>
      <p>{module.description}</p>

      <div className="module-link">
        Open module <ChevronRight size={15} />
      </div>
    </button>
  )
}

function ActivityItem({ icon: Icon, title, detail, time, color }) {
  return (
    <div className="activity-item">
      <div className={`activity-icon ${color}`}>
        <Icon size={19} />
      </div>

      <div className="activity-info">
        <strong>{title}</strong>
        <p>{detail}</p>
      </div>

      <span className="activity-time">{time}</span>
    </div>
  )
}

function QuickAction({ icon: Icon, title, onClick }) {
  return (
    <button className="quick-action" onClick={onClick}>
      <Icon size={18} />
      <span>{title}</span>
      <ChevronRight size={17} />
    </button>
  )
}

export default App
