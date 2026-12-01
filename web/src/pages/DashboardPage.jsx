import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../services/api'

export default function DashboardPage() {
  const [summary, setSummary] = useState(null)

  useEffect(() => {
    api.get('/api/dashboard/summary').then((res) => setSummary(res.data))
  }, [])

  if (!summary) return <div className="text-sm text-slate-400">Loading dashboard...</div>

  return (
    <div className="space-y-6">
      <div className="glass-card rounded-3xl p-6 flex flex-wrap justify-between items-center gap-4">
        <div>
          <p className="text-xs text-cyan-400 uppercase tracking-wider">Patient Dashboard</p>
          <h2 className="text-2xl font-bold text-white">Welcome, {summary.user.full_name}</h2>
          <p className="text-xs text-slate-400">Age: {summary.user.age || 'N/A'} • Gender: {summary.user.gender || 'N/A'}</p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <Link to="/symptoms" className="px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 text-white font-semibold">Analyze Symptoms</Link>
          <Link to="/reports" className="px-4 py-2 rounded-xl glass-card text-cyan-300">Upload Medical Report</Link>
          <Link to="/combined" className="px-4 py-2 rounded-xl glass-card text-purple-300">Combined Assessment</Link>
        </div>
      </div>

      <div className="grid sm:grid-cols-4 gap-4">
        <div className="glass-card rounded-2xl p-5"><p className="text-xs text-slate-400">Symptom Assessments</p><p className="text-3xl font-bold text-cyan-400">{summary.stats.total_assessments}</p></div>
        <div className="glass-card rounded-2xl p-5"><p className="text-xs text-slate-400">Medical Reports</p><p className="text-3xl font-bold text-blue-400">{summary.stats.total_reports}</p></div>
        <div className="glass-card rounded-2xl p-5"><p className="text-xs text-slate-400">Combined Reviews</p><p className="text-3xl font-bold text-purple-400">{summary.stats.total_combined}</p></div>
        <div className="glass-card rounded-2xl p-5"><p className="text-xs text-slate-400">Emergency Alerts</p><p className="text-3xl font-bold text-rose-400">{summary.stats.emergency_alerts}</p></div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="glass-card rounded-2xl p-6 space-y-2">
          <h3 className="font-semibold text-white">Recent Symptom Assessments</h3>
          {summary.recent_assessments.length === 0 ? <p className="text-xs text-slate-400">No assessments yet.</p> :
            summary.recent_assessments.map((a) => (
              <div key={a.id} className="p-3 rounded-xl bg-slate-900/70 flex justify-between text-sm">
                <span>{a.main_symptom} ({a.severity})</span>
                <span className="text-xs text-slate-400">{a.created_at?.slice(0, 10)}</span>
              </div>
            ))}
        </div>
        <div className="glass-card rounded-2xl p-6 space-y-2">
          <h3 className="font-semibold text-white">Recent Reports</h3>
          {summary.recent_reports.length === 0 ? <p className="text-xs text-slate-400">No reports uploaded yet.</p> :
            summary.recent_reports.map((r) => (
              <div key={r.id} className="p-3 rounded-xl bg-slate-900/70 flex justify-between text-sm">
                <span>{r.original_filename}</span>
                <span className="text-xs text-cyan-300">{r.lab_values.length} values</span>
              </div>
            ))}
        </div>
      </div>
    </div>
  )
}
