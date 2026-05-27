import { useState } from 'react'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import PrescriptionPage from './pages/PrescriptionPage'
import DrugsPage from './pages/DrugsPage'
import AlertsPage from './pages/AlertsPage'

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: '📊' },
  { id: 'prescription', label: 'Kê đơn thuốc', icon: '📝' },
  { id: 'drugs', label: 'Quản lý thuốc', icon: '💊' },
  { id: 'alerts', label: 'Lịch sử cảnh báo', icon: '🔔' },
]

export default function App() {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('user')
      return saved ? JSON.parse(saved) : null
    } catch { return null }
  })
  const [currentPage, setCurrentPage] = useState('dashboard')

  const handleLogin = (userData) => {
    setUser(userData)
  }

  const handleLogout = () => {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    setUser(null)
  }

  if (!user) {
    return <LoginPage onLogin={handleLogin} />
  }

  const renderPage = () => {
    switch (currentPage) {
      case 'dashboard': return <DashboardPage />
      case 'prescription': return <PrescriptionPage />
      case 'drugs': return <DrugsPage />
      case 'alerts': return <AlertsPage />
      default: return <DashboardPage />
    }
  }

  return (
    <div className="app-layout">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-logo">
          <div className="logo-icon">🏥</div>
          <div>
            <h1>AI Prescription</h1>
            <small>Guard System v1.0</small>
          </div>
        </div>

        <nav className="sidebar-nav">
          {NAV_ITEMS.map(item => (
            <button
              key={item.id}
              className={`nav-item ${currentPage === item.id ? 'active' : ''}`}
              onClick={() => setCurrentPage(item.id)}
            >
              <span className="icon">{item.icon}</span>
              {item.label}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="user-info">
            <div className="user-avatar">
              {user.full_name?.charAt(0) || 'U'}
            </div>
            <div className="user-details">
              <div className="name">{user.full_name}</div>
              <div className="role">
                {user.role === 'doctor' ? '👨‍⚕️ Bác sĩ' :
                 user.role === 'pharmacist' ? '💊 Dược sĩ' : '⚙️ Admin'}
              </div>
            </div>
          </div>
          <button
            className="nav-item"
            onClick={handleLogout}
            style={{ marginTop: '8px', color: 'var(--accent-red)' }}
          >
            <span className="icon">🚪</span>
            Đăng xuất
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="main-content">
        {renderPage()}
      </main>
    </div>
  )
}
