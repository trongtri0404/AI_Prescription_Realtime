import { useState, useEffect } from 'react'
import { api } from '../services/api'

export default function AlertsPage() {
  const [alerts, setAlerts] = useState([])
  const [filter, setFilter] = useState({ severity: '', type: '' })
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadAlerts()
  }, [filter])

  const loadAlerts = async () => {
    setLoading(true)
    try {
      const data = await api.getAlerts(filter.severity || null, filter.type || null)
      setAlerts(data)
    } catch (err) { console.error(err) }
    finally { setLoading(false) }
  }

  const handleOverride = async (alertId) => {
    const reason = prompt('Nhập lý do bỏ qua cảnh báo:')
    if (!reason) return
    try {
      await api.overrideAlert(alertId, reason)
      loadAlerts()
    } catch (err) { alert(err.message) }
  }

  return (
    <div>
      <div className="page-header">
        <h2>🔔 Lịch sử cảnh báo</h2>
        <p>Tất cả cảnh báo từ hệ thống AI</p>
      </div>

      {/* Filters */}
      <div className="card mb-24">
        <div className="flex gap-16 items-center">
          <div>
            <label className="form-label">Mức độ</label>
            <select className="form-select" value={filter.severity}
              onChange={(e) => setFilter(f => ({ ...f, severity: e.target.value }))}>
              <option value="">Tất cả</option>
              <option value="critical">🔴 Critical</option>
              <option value="major">🟡 Major</option>
              <option value="moderate">🔵 Moderate</option>
              <option value="minor">🟢 Minor</option>
            </select>
          </div>
          <div>
            <label className="form-label">Loại</label>
            <select className="form-select" value={filter.type}
              onChange={(e) => setFilter(f => ({ ...f, type: e.target.value }))}>
              <option value="">Tất cả</option>
              <option value="ddi">💊 DDI</option>
              <option value="dosage">📏 Liều lượng</option>
              <option value="contraindication">🚫 Chống chỉ định</option>
              <option value="duplicate">🔄 Trùng lặp</option>
            </select>
          </div>
          <div style={{ flex: 1, textAlign: 'right', alignSelf: 'flex-end' }}>
            <span style={{ color: 'var(--text-muted)', fontSize: '13px' }}>
              {alerts.length} cảnh báo
            </span>
          </div>
        </div>
      </div>

      {/* Alerts list */}
      {loading ? (
        <div className="text-center" style={{ padding: '60px' }}>⏳ Đang tải...</div>
      ) : alerts.length === 0 ? (
        <div className="card text-center" style={{ padding: '60px' }}>
          <div style={{ fontSize: '48px', marginBottom: '12px' }}>✅</div>
          <p style={{ color: 'var(--text-muted)' }}>Không có cảnh báo nào</p>
        </div>
      ) : (
        alerts.map(alert => (
          <div key={alert.id} className={`alert-card ${alert.severity}`}>
            <div className="alert-card-header">
              <div className="flex items-center gap-8">
                <span className="alert-card-type">
                  {alert.alert_type === 'ddi' ? '💊 Tương tác thuốc' :
                   alert.alert_type === 'dosage' ? '📏 Liều lượng' :
                   alert.alert_type === 'contraindication' ? '🚫 Chống chỉ định' : '🔄 Trùng lặp'}
                </span>
                <span className={`alert-badge ${alert.severity}`}>{alert.severity}</span>
                {alert.is_overridden && (
                  <span className="alert-badge minor" style={{ background: 'rgba(100,116,139,0.2)', color: '#94a3b8' }}>
                    ĐÃ BỎ QUA
                  </span>
                )}
              </div>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                Đơn #{alert.prescription_id}
              </span>
            </div>
            <div className="alert-card-message">{alert.message}</div>
            {alert.suggestion && (
              <div className="alert-card-suggestion">💡 {alert.suggestion}</div>
            )}
            {alert.drug_names && (
              <div style={{ marginTop: '8px', fontSize: '12px', color: 'var(--text-muted)' }}>
                Thuốc: {alert.drug_names}
              </div>
            )}
            {!alert.is_overridden && (
              <div style={{ marginTop: '10px' }}>
                <button className="btn btn-outline btn-sm" onClick={() => handleOverride(alert.id)}>
                  Bỏ qua cảnh báo
                </button>
              </div>
            )}
            {alert.override_reason && (
              <div style={{ marginTop: '8px', fontSize: '12px', color: '#94a3b8', fontStyle: 'italic' }}>
                Lý do bỏ qua: {alert.override_reason}
              </div>
            )}
          </div>
        ))
      )}
    </div>
  )
}
