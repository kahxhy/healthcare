import React, { useState } from 'react'
import api from '../services/api'

export default function ReportUploadPage() {
  const [file, setFile] = useState(null)
  const [category, setCategory] = useState('Complete Blood Count (CBC)')
  const [report, setReport] = useState(null)
  const [error, setError] = useState('')

  const handleUpload = async (e) => {
    e.preventDefault()
    if (!file) return
    setError('')
    const fd = new FormData()
    fd.append('file', file)
    fd.append('report_category', category)
    try {
      const res = await api.post('/api/reports/upload', fd)
      setReport(res.data.report)
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload failed')
    }
  }

  return (
    <div className="space-y-6">
      <div className="glass-card rounded-3xl p-6 space-y-4">
        <h2 className="text-2xl font-bold text-white">Medical Report Upload &amp; Extraction</h2>
        {error && <div className="p-3 rounded-xl bg-rose-500/20 text-rose-200 text-xs">{error}</div>}
        <form onSubmit={handleUpload} className="space-y-4 text-sm">
          <select value={category} onChange={(e) => setCategory(e.target.value)} className="w-full px-3.5 py-2.5 rounded-xl bg-slate-900 border border-slate-700">
            <option>Complete Blood Count (CBC)</option>
            <option>Blood Glucose Report</option>
            <option>Lipid Profile</option>
            <option>Thyroid Function Test</option>
            <option>General Laboratory Report</option>
          </select>
          <input type="file" accept=".pdf,.jpg,.jpeg,.png" onChange={(e) => setFile(e.target.files[0])} className="w-full text-xs text-slate-300" />
          <button type="submit" className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 text-white font-semibold">Upload &amp; Extract</button>
        </form>
      </div>

      {report && (
        <div className="glass-card rounded-3xl p-6 space-y-3">
          <h3 className="font-bold text-white">{report.original_filename}</h3>
          <p className="text-xs text-slate-300">{report.summary_text}</p>
          {report.lab_values.map((lv, i) => (
            <div key={i} className="p-3 rounded-xl bg-slate-900/70 flex justify-between text-xs">
              <span>{lv.test_name}: <strong>{lv.measured_value} {lv.unit}</strong></span>
              <span className="text-cyan-300">{lv.status_indicator}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
