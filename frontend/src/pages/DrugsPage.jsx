import { useState, useEffect } from 'react'
import { api } from '../services/api'

export default function DrugsPage() {
  const [drugs, setDrugs] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadDrugs()
  }, [])

  const loadDrugs = async (q = '') => {
    setLoading(true)
    try {
      const data = await api.getDrugs(q)
      setDrugs(data)
    } catch (err) { console.error(err) }
    finally { setLoading(false) }
  }

  const handleSearch = (e) => {
    setSearch(e.target.value)
    loadDrugs(e.target.value)
  }

  return (
    <div>
      <div className="page-header">
        <h2>💊 Quản lý thuốc</h2>
        <p>Danh sách thuốc trong CSDL hệ thống</p>
      </div>

      <div className="card mb-24">
        <div className="flex justify-between items-center" style={{ marginBottom: '16px' }}>
          <input
            id="drug-table-search"
            type="text"
            className="form-input"
            placeholder="🔍 Tìm thuốc..."
            value={search}
            onChange={handleSearch}
            style={{ maxWidth: '400px' }}
          />
          <span style={{ color: 'var(--text-muted)', fontSize: '13px' }}>
            {drugs.length} thuốc
          </span>
        </div>

        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th>Tên thuốc</th>
                <th>Hoạt chất</th>
                <th>Nhóm</th>
                <th>Dạng bào chế</th>
                <th>Liều chuẩn</th>
                <th>Tần suất</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan="7" style={{ textAlign: 'center', padding: '40px' }}>⏳ Đang tải...</td></tr>
              ) : drugs.length === 0 ? (
                <tr><td colSpan="7" style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>Không tìm thấy thuốc</td></tr>
              ) : drugs.map((drug, idx) => (
                <tr key={drug.id}>
                  <td style={{ color: 'var(--text-muted)' }}>{idx + 1}</td>
                  <td>
                    <strong>{drug.name}</strong>
                  </td>
                  <td style={{ color: 'var(--text-secondary)' }}>{drug.generic_name || '-'}</td>
                  <td>
                    <span style={{
                      background: 'rgba(139, 92, 246, 0.15)',
                      color: '#a78bfa',
                      padding: '2px 10px',
                      borderRadius: '12px',
                      fontSize: '12px'
                    }}>
                      {drug.category || '-'}
                    </span>
                  </td>
                  <td style={{ color: 'var(--text-secondary)' }}>{drug.dosage_form || '-'}</td>
                  <td>
                    {drug.standard_dose_min && drug.standard_dose_max ? (
                      <span style={{ color: 'var(--accent-cyan)' }}>
                        {drug.standard_dose_min}-{drug.standard_dose_max} {drug.unit}
                      </span>
                    ) : '-'}
                  </td>
                  <td style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>{drug.frequency || '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
