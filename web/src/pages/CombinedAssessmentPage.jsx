import React, { useEffect, useState } from 'react'
import api from '../services/api'

export default function CombinedAssessmentPage() {
  const [symptoms, setSymptoms] = useState([])
  const [reports, setReports] = useState([])
  const [saId, setSaId] = useState('')
  const [repId, setRepId] = useState('')
  const [result, setResult] = useState(null)

  useEffect(() => {
    api.get('/api/symptoms/history').then((r) => setSymptoms(r.data.history))
    api.get('/api/reports').then((r) => setReports(r.data.reports))
  }, [])

  const runCombined = async () => {
    const res = await api.post('/api/assessment/combined', {
      symptom_assessment_id: saId ? Number(saId) : null,
      medical_report_id: repId ? Number(repId) : null,
    })
    setResult(res.data.combined_assessment)
  }

  return (
    <div className="space-y-6">
      <div className="glass-card rounded-3xl p-6 space-y-4">
        <h2 className="text-2xl font-bold text-white">Combined Health Assessment</h2>
        <div className="grid sm:grid-cols-2 gap-4 text-sm">
          <select value={saId} onChange={(e) => setSaId(e.target.value)} className="px-3.5 py-2.5 rounded-xl bg-slate-900 border border-slate-700">
            <option value="">-- Select Symptom Check --</option>
            {symptoms.map((s) => <option key={s.id} value={s.id}>{s.main_symptom} ({s.created_at?.slice(0, 10)})</option>)}
          </select>
          <select value={repId} onChange={(e) => setRepId(e.target.value)} className="px-3.5 py-2.5 rounded-xl bg-slate-900 border border-slate-700">
            <option value="">-- Select Medical Report --</option>
            {reports.map((r) => <option key={r.id} value={r.id}>{r.original_filename}</option>)}
          </select>
        </div>
        <button onClick={runCombined} className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 text-white font-semibold text-sm">Generate Combined Summary</button>
      </div>
      {result && (
        <div className="glass-card rounded-3xl p-6 space-y-2 text-sm">
          <p className="text-slate-200">{result.preliminary_summary}</p>
          <p className="text-xs text-slate-400">{result.disclaimer}</p>
        </div>
      )}
    </div>
  )
}
