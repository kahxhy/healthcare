import React, { useEffect, useState } from 'react'
import api from '../services/api'

export default function HistoryPage() {
  const [symptoms, setSymptoms] = useState([])
  const [reports, setReports] = useState([])

  const load = async () => {
    const [s, r] = await Promise.all([api.get('/api/symptoms/history'), api.get('/api/reports')])
    setSymptoms(s.data.history)
    setReports(r.data.reports)
  }

  useEffect(() => { load() }, [])

  return (
    <div className="glass-card rounded-3xl p-6 space-y-4">
      <h2 className="text-2xl font-bold text-white">Personal Health History</h2>
      <div className="space-y-3 text-sm">
        {symptoms.map((s) => (
          <div key={`s-${s.id}`} className="p-4 rounded-2xl bg-slate-900/70 flex justify-between items-center">
            <div><p className="font-semibold text-white">Symptom: {s.main_symptom}</p><p className="text-xs text-slate-400">{s.severity} • {s.duration}</p></div>
            <button onClick={() => api.delete(`/api/symptoms/history/${s.id}`).then(load)} className="text-xs text-rose-400">Delete</button>
          </div>
        ))}
        {reports.map((r) => (
          <div key={`r-${r.id}`} className="p-4 rounded-2xl bg-slate-900/70 flex justify-between items-center">
            <div><p className="font-semibold text-cyan-300">Report: {r.original_filename}</p><p className="text-xs text-slate-400">{r.lab_values.length} values</p></div>
            <button onClick={() => api.delete(`/api/reports/${r.id}`).then(load)} className="text-xs text-rose-400">Delete</button>
          </div>
        ))}
      </div>
    </div>
  )
}
