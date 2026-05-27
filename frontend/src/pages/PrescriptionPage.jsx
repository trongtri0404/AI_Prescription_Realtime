import { useState, useEffect, useRef } from 'react'
import { api } from '../services/api'

export default function PrescriptionPage() {
  const [patients, setPatients] = useState([])
  const [selectedPatient, setSelectedPatient] = useState(null)
  const [drugs, setDrugs] = useState([])
  const [drugSearch, setDrugSearch] = useState('')
  const [searchResults, setSearchResults] = useState([])
  const [showSearchResults, setShowSearchResults] = useState(false)
  const [prescriptionItems, setPrescriptionItems] = useState([])
  const [alerts, setAlerts] = useState([])
  const [responseTime, setResponseTime] = useState(null)
  const [diagnosis, setDiagnosis] = useState('')
  const [saving, setSaving] = useState(false)
  const [checking, setChecking] = useState(false)
  const [saveSuccess, setSaveSuccess] = useState(false)
  const searchRef = useRef(null)

  useEffect(() => {
    loadPatients()
  }, [])

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (searchRef.current && !searchRef.current.contains(e.target)) {
        setShowSearchResults(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  // Auto AI check khi thay đổi thuốc
  useEffect(() => {
    if (selectedPatient && prescriptionItems.length > 0) {
      const timer = setTimeout(runAICheck, 300) // debounce 300ms
      return () => clearTimeout(timer)
    } else {
      setAlerts([])
      setResponseTime(null)
    }
  }, [prescriptionItems, selectedPatient])

  const loadPatients = async () => {
    try {
      const data = await api.getPatients()
      setPatients(data)
    } catch (err) { console.error(err) }
  }

  const searchDrugs = async (query) => {
    setDrugSearch(query)
    if (query.length < 1) {
      setSearchResults([])
      setShowSearchResults(false)
      return
    }
    try {
      const results = await api.getDrugs(query)
      setSearchResults(results)
      setShowSearchResults(true)
    } catch (err) { console.error(err) }
  }

  const addDrug = (drug) => {
    if (prescriptionItems.find(i => i.drug_id === drug.id)) return
    setPrescriptionItems(prev => [...prev, {
      drug_id: drug.id,
      drug_name: drug.name,
      generic_name: drug.generic_name,
      category: drug.category,
      dosage: drug.standard_dose_min || 0,
      standard_dose_min: drug.standard_dose_min,
      standard_dose_max: drug.standard_dose_max,
      unit: drug.unit || 'mg',
      frequency: '2 lần/ngày',
      duration_days: 7,
      instructions: '',
    }])
    setDrugSearch('')
    setShowSearchResults(false)
  }

  const removeDrug = (drugId) => {
    setPrescriptionItems(prev => prev.filter(i => i.drug_id !== drugId))
  }

  const updateItem = (drugId, field, value) => {
    setPrescriptionItems(prev => prev.map(item =>
      item.drug_id === drugId ? { ...item, [field]: value } : item
    ))
  }

  const runAICheck = async () => {
    if (!selectedPatient || prescriptionItems.length === 0) return
    setChecking(true)

    try {
      const startTime = performance.now()
      const result = await api.aiCheck(
        selectedPatient.id,
        prescriptionItems.map(i => ({
          drug_id: i.drug_id,
          dosage: parseFloat(i.dosage) || 0,
          frequency: i.frequency,
          duration_days: i.duration_days,
        }))
      )
      const endTime = performance.now()
      setAlerts(result.alerts || [])
      setResponseTime(Math.round(endTime - startTime))
    } catch (err) {
      console.error('AI Check error:', err)
    } finally {
      setChecking(false)
    }
  }

  const savePrescription = async () => {
    if (!selectedPatient || prescriptionItems.length === 0) return
    setSaving(true)
    setSaveSuccess(false)

    try {
      await api.createPrescription({
        patient_id: selectedPatient.id,
        diagnosis,
        items: prescriptionItems.map(i => ({
          drug_id: i.drug_id,
          dosage: parseFloat(i.dosage) || 0,
          frequency: i.frequency,
          duration_days: i.duration_days,
          instructions: i.instructions,
        })),
      })
      setSaveSuccess(true)
      setTimeout(() => {
        setPrescriptionItems([])
        setAlerts([])
        setDiagnosis('')
        setSelectedPatient(null)
        setSaveSuccess(false)
      }, 2000)
    } catch (err) {
      alert('Lỗi lưu đơn: ' + err.message)
    } finally {
      setSaving(false)
    }
  }

  const parsePatientInfo = (patient) => {
    let allergies = []
    let conditions = []
    try { allergies = JSON.parse(patient.allergies || '[]') } catch {}
    try { conditions = JSON.parse(patient.medical_conditions || '[]') } catch {}
    return { allergies, conditions }
  }

  return (
    <div>
      <div className="page-header">
        <h2>📝 Kê đơn thuốc</h2>
        <p>Tạo đơn thuốc mới với kiểm tra AI real-time</p>
      </div>

      {saveSuccess && (
        <div style={{
          background: 'rgba(16, 185, 129, 0.15)', border: '1px solid rgba(16, 185, 129, 0.3)',
          color: '#34d399', padding: '14px 20px', borderRadius: 'var(--radius-sm)',
          marginBottom: '20px', fontSize: '14px', fontWeight: '600'
        }}>
          ✅ Đơn thuốc đã được lưu thành công!
        </div>
      )}

      <div className="prescription-layout">
        {/* LEFT: Form kê đơn */}
        <div>
          {/* Chọn bệnh nhân */}
          <div className="card mb-24">
            <h3 className="card-title" style={{ marginBottom: '16px' }}>👤 Chọn bệnh nhân</h3>
            <select
              id="patient-select"
              className="form-select"
              value={selectedPatient?.id || ''}
              onChange={(e) => {
                const p = patients.find(p => p.id === parseInt(e.target.value))
                setSelectedPatient(p || null)
              }}
            >
              <option value="">-- Chọn bệnh nhân --</option>
              {patients.map(p => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.gender}, {p.date_of_birth})
                </option>
              ))}
            </select>

            {selectedPatient && (() => {
              const { allergies, conditions } = parsePatientInfo(selectedPatient)
              return (
                <div style={{
                  marginTop: '16px', padding: '14px',
                  background: 'var(--bg-input)', borderRadius: 'var(--radius-sm)',
                  border: '1px solid var(--border-color)'
                }}>
                  <div className="grid-2" style={{ fontSize: '13px' }}>
                    <div><strong>Cân nặng:</strong> {selectedPatient.weight || 'N/A'} kg</div>
                    <div><strong>Chiều cao:</strong> {selectedPatient.height || 'N/A'} cm</div>
                    <div><strong>Chức năng thận:</strong> <span style={{
                      color: selectedPatient.kidney_function === 'severe' ? 'var(--accent-red)' :
                             selectedPatient.kidney_function === 'moderate' ? 'var(--accent-yellow)' : 'var(--accent-green)'
                    }}>{selectedPatient.kidney_function}</span></div>
                    <div><strong>Chức năng gan:</strong> <span style={{
                      color: selectedPatient.liver_function === 'severe' ? 'var(--accent-red)' :
                             selectedPatient.liver_function === 'moderate' ? 'var(--accent-yellow)' : 'var(--accent-green)'
                    }}>{selectedPatient.liver_function}</span></div>
                  </div>
                  {allergies.length > 0 && (
                    <div style={{ marginTop: '8px' }}>
                      <strong style={{ color: 'var(--accent-red)' }}>⚠️ Dị ứng: </strong>
                      {allergies.map(a => (
                        <span key={a} style={{
                          background: 'rgba(239,68,68,0.15)', color: '#f87171',
                          padding: '2px 8px', borderRadius: '12px', fontSize: '12px',
                          marginRight: '6px', fontWeight: '600'
                        }}>{a}</span>
                      ))}
                    </div>
                  )}
                  {conditions.length > 0 && (
                    <div style={{ marginTop: '8px' }}>
                      <strong>🏥 Bệnh lý: </strong>
                      {conditions.map(c => (
                        <span key={c} style={{
                          background: 'rgba(59,130,246,0.15)', color: '#60a5fa',
                          padding: '2px 8px', borderRadius: '12px', fontSize: '12px',
                          marginRight: '6px'
                        }}>{c}</span>
                      ))}
                    </div>
                  )}
                </div>
              )
            })()}
          </div>

          {/* Chẩn đoán */}
          <div className="card mb-24">
            <div className="form-group" style={{ marginBottom: 0 }}>
              <label className="form-label">📋 Chẩn đoán</label>
              <textarea
                id="diagnosis-input"
                className="form-textarea"
                value={diagnosis}
                onChange={(e) => setDiagnosis(e.target.value)}
                placeholder="Nhập chẩn đoán bệnh..."
              />
            </div>
          </div>

          {/* Tìm & thêm thuốc */}
          <div className="card mb-24">
            <h3 className="card-title" style={{ marginBottom: '16px' }}>💊 Thêm thuốc vào đơn</h3>
            <div ref={searchRef} style={{ position: 'relative' }}>
              <input
                id="drug-search"
                type="text"
                className="form-input"
                placeholder="🔍 Tìm thuốc theo tên... (VD: Warfarin, Aspirin)"
                value={drugSearch}
                onChange={(e) => searchDrugs(e.target.value)}
                onFocus={() => drugSearch && setShowSearchResults(true)}
              />
              {showSearchResults && searchResults.length > 0 && (
                <div className="drug-search-results">
                  {searchResults.map(drug => (
                    <div key={drug.id} className="drug-search-item" onClick={() => addDrug(drug)}>
                      <div className="drug-name">{drug.name}</div>
                      <div className="drug-info">
                        {drug.generic_name} | {drug.category} |
                        Liều: {drug.standard_dose_min}-{drug.standard_dose_max}{drug.unit}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Danh sách thuốc đã chọn */}
          {prescriptionItems.length > 0 && (
            <div className="card mb-24">
              <h3 className="card-title" style={{ marginBottom: '16px' }}>
                📦 Thuốc trong đơn ({prescriptionItems.length})
              </h3>
              {prescriptionItems.map(item => (
                <div key={item.drug_id} className="drug-list-item" style={{ flexDirection: 'column', alignItems: 'stretch' }}>
                  <div className="flex justify-between items-center" style={{ marginBottom: '10px' }}>
                    <div className="drug-detail">
                      <h4>{item.drug_name}</h4>
                      <p>{item.generic_name} | {item.category}</p>
                    </div>
                    <button className="remove-drug-btn" onClick={() => removeDrug(item.drug_id)} title="Xóa thuốc">
                      ✕
                    </button>
                  </div>
                  <div className="grid-3" style={{ gap: '10px' }}>
                    <div>
                      <label className="form-label">Liều ({item.unit})</label>
                      <input
                        type="number"
                        className="form-input"
                        value={item.dosage}
                        onChange={(e) => updateItem(item.drug_id, 'dosage', e.target.value)}
                        step="any"
                      />
                      <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                        Chuẩn: {item.standard_dose_min}-{item.standard_dose_max}{item.unit}
                      </span>
                    </div>
                    <div>
                      <label className="form-label">Tần suất</label>
                      <select className="form-select" value={item.frequency} onChange={(e) => updateItem(item.drug_id, 'frequency', e.target.value)}>
                        <option value="1 lần/ngày">1 lần/ngày</option>
                        <option value="2 lần/ngày">2 lần/ngày</option>
                        <option value="3 lần/ngày">3 lần/ngày</option>
                        <option value="4 lần/ngày">4 lần/ngày</option>
                      </select>
                    </div>
                    <div>
                      <label className="form-label">Số ngày</label>
                      <input
                        type="number"
                        className="form-input"
                        value={item.duration_days}
                        onChange={(e) => updateItem(item.drug_id, 'duration_days', parseInt(e.target.value) || 7)}
                        min="1"
                      />
                    </div>
                  </div>
                </div>
              ))}

              <div className="flex gap-12 mt-16">
                <button
                  id="save-prescription"
                  className="btn btn-primary"
                  onClick={savePrescription}
                  disabled={saving || !selectedPatient}
                >
                  {saving ? '⏳ Đang lưu...' : '💾 Lưu đơn thuốc'}
                </button>
                <button className="btn btn-outline" onClick={runAICheck} disabled={checking}>
                  {checking ? '⏳ Đang kiểm tra...' : '🤖 Kiểm tra AI'}
                </button>
              </div>
            </div>
          )}
        </div>

        {/* RIGHT: Alert Panel */}
        <div className="alert-panel">
          <div className="alert-panel-header">
            <span style={{ fontSize: '20px' }}>🤖</span>
            <h3>AI Alerts</h3>
            {alerts.length > 0 && (
              <div className="alert-count">{alerts.length}</div>
            )}
            {checking && <span style={{ fontSize: '12px', color: 'var(--accent-cyan)' }}>Đang kiểm tra...</span>}
          </div>

          {alerts.length > 0 ? (
            <>
              {alerts.map((alert, idx) => (
                <div key={idx} className={`alert-card ${alert.severity}`}>
                  <div className="alert-card-header">
                    <span className="alert-card-type">
                      {alert.alert_type === 'ddi' ? '💊 Tương tác thuốc' :
                       alert.alert_type === 'dosage' ? '📏 Liều lượng' :
                       alert.alert_type === 'contraindication' ? '🚫 Chống chỉ định' :
                       '🔄 Trùng lặp'}
                    </span>
                    <span className={`alert-badge ${alert.severity}`}>{alert.severity}</span>
                  </div>
                  <div className="alert-card-message">{alert.message}</div>
                  {alert.suggestion && (
                    <div className="alert-card-suggestion">💡 {alert.suggestion}</div>
                  )}
                </div>
              ))}
              {responseTime && (
                <div className="response-time">
                  ⚡ Phản hồi trong {responseTime}ms
                </div>
              )}
            </>
          ) : (
            <div className="no-alerts">
              <div className="icon">
                {prescriptionItems.length === 0 ? '📝' : '✅'}
              </div>
              <p>
                {prescriptionItems.length === 0
                  ? 'Thêm thuốc vào đơn để AI kiểm tra'
                  : 'Không phát hiện sai sót!'}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
