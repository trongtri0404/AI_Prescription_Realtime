import { useState, useEffect } from 'react'
import { api } from '../services/api'

export default function DashboardPage() {
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadStats()
  }, [])

  const loadStats = async () => {
    try {
      const data = await api.getDashboardStats()
      setStats(data)
    } catch (err) {
      console.error('Lỗi load stats:', err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) return <div className="text-center" style={{ padding: '60px' }}>⏳ Đang tải...</div>

  return (
    <div>
      <div className="page-header">
        <h2>📊 Dashboard</h2>
        <p>Tổng quan hệ thống phát hiện sai sót kê đơn</p>
      </div>

      {/* Stat Cards */}
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon blue">📋</div>
          <div className="stat-info">
            <div className="stat-value">{stats?.total_prescriptions || 0}</div>
            <div className="stat-label">Tổng đơn thuốc</div>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon red">⚠️</div>
          <div className="stat-info">
            <div className="stat-value">{stats?.total_alerts || 0}</div>
            <div className="stat-label">Tổng cảnh báo</div>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon yellow">🚨</div>
          <div className="stat-info">
            <div className="stat-value">{stats?.critical_alerts || 0}</div>
            <div className="stat-label">Cảnh báo nghiêm trọng</div>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon green">👤</div>
          <div className="stat-info">
            <div className="stat-value">{stats?.total_patients || 0}</div>
            <div className="stat-label">Bệnh nhân</div>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon purple">💊</div>
          <div className="stat-info">
            <div className="stat-value">{stats?.total_drugs || 0}</div>
            <div className="stat-label">Thuốc trong CSDL</div>
          </div>
        </div>
      </div>

      {/* Charts row */}
      <div className="grid-2 mt-24">
        {/* Alerts by Type */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">📊 Cảnh báo theo loại</h3>
          </div>
          <div>
            {stats?.alerts_by_type && Object.entries(stats.alerts_by_type).map(([type, count]) => (
              <div key={type} style={{ marginBottom: '12px' }}>
                <div className="flex justify-between items-center mb-4" style={{ marginBottom: '4px' }}>
                  <span style={{ fontSize: '13px', textTransform: 'uppercase' }}>
                    {type === 'ddi' ? '💊 Tương tác thuốc' :
                     type === 'dosage' ? '📏 Liều lượng' :
                     type === 'contraindication' ? '🚫 Chống chỉ định' :
                     type === 'duplicate' ? '🔄 Trùng lặp' : type}
                  </span>
                  <span style={{ fontWeight: '700' }}>{count}</span>
                </div>
                <div style={{
                  height: '8px',
                  background: 'var(--bg-input)',
                  borderRadius: '4px',
                  overflow: 'hidden'
                }}>
                  <div style={{
                    height: '100%',
                    width: `${Math.min((count / (stats.total_alerts || 1)) * 100, 100)}%`,
                    background: type === 'ddi' ? 'var(--accent-blue)' :
                               type === 'dosage' ? 'var(--accent-yellow)' :
                               type === 'contraindication' ? 'var(--accent-red)' :
                               'var(--accent-purple)',
                    borderRadius: '4px',
                    transition: 'width 0.5s ease'
                  }}></div>
                </div>
              </div>
            ))}
            {(!stats?.alerts_by_type || Object.keys(stats.alerts_by_type).length === 0) && (
              <p style={{ color: 'var(--text-muted)', textAlign: 'center', padding: '20px' }}>
                Chưa có dữ liệu cảnh báo
              </p>
            )}
          </div>
        </div>

        {/* Alerts by Severity */}
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">🎯 Cảnh báo theo mức độ</h3>
          </div>
          <div>
            {['critical', 'major', 'moderate', 'minor'].map(sev => {
              const count = stats?.alerts_by_severity?.[sev] || 0
              const labels = {
                critical: { emoji: '🔴', label: 'Nghiêm trọng' },
                major: { emoji: '🟡', label: 'Quan trọng' },
                moderate: { emoji: '🔵', label: 'Trung bình' },
                minor: { emoji: '🟢', label: 'Nhẹ' },
              }
              return (
                <div key={sev} style={{
                  display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                  padding: '12px 0', borderBottom: '1px solid var(--border-color)'
                }}>
                  <div className="flex items-center gap-8">
                    <span>{labels[sev].emoji}</span>
                    <span style={{ fontSize: '14px' }}>{labels[sev].label}</span>
                  </div>
                  <div className="flex items-center gap-12">
                    <span className={`alert-badge ${sev}`}>{count}</span>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      {/* Recent Alerts */}
      <div className="card mt-24">
        <div className="card-header">
          <h3 className="card-title">🕐 Cảnh báo gần đây</h3>
        </div>
        {stats?.recent_alerts && stats.recent_alerts.length > 0 ? (
          stats.recent_alerts.map((alert) => (
            <div key={alert.id} className={`alert-card ${alert.severity}`}>
              <div className="alert-card-header">
                <span className="alert-card-type">
                  {alert.alert_type === 'ddi' ? '💊 DDI' :
                   alert.alert_type === 'dosage' ? '📏 Liều' :
                   alert.alert_type === 'contraindication' ? '🚫 CCĐ' : '🔄 Trùng'}
                </span>
                <span className={`alert-badge ${alert.severity}`}>{alert.severity}</span>
              </div>
              <div className="alert-card-message">{alert.message}</div>
              {alert.suggestion && (
                <div className="alert-card-suggestion">💡 {alert.suggestion}</div>
              )}
            </div>
          ))
        ) : (
          <div className="no-alerts">
            <div className="icon">✅</div>
            <p>Chưa có cảnh báo nào</p>
          </div>
        )}
      </div>
    </div>
  )
}
