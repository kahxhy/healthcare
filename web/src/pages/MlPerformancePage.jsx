import React, { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import api from '../services/api'

export default function MlPerformancePage() {
  const [ev, setEv] = useState(null)

  useEffect(() => {
    api.get('/api/ml/performance').then((r) => setEv(r.data.evaluation))
  }, [])

  if (!ev) return <div className="text-sm text-slate-400">Loading evaluation metrics...</div>

  const chartData = [
    { metric: 'Accuracy', score: ev.accuracy },
    { metric: 'Precision', score: ev.precision_macro },
    { metric: 'Recall', score: ev.recall_macro },
    { metric: 'F1-Score', score: ev.f1_macro },
  ]

  return (
    <div className="glass-card rounded-3xl p-6 space-y-5">
      <h2 className="text-2xl font-bold text-white">Experimental ML Model Evaluation</h2>
      <p className="text-xs text-amber-300 bg-amber-500/10 border border-amber-500/30 rounded-xl p-3">{ev.disclaimer}</p>
      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData}>
            <XAxis dataKey="metric" stroke="#94a3b8" />
            <YAxis domain={[0, 100]} stroke="#94a3b8" />
            <Tooltip />
            <Bar dataKey="score" fill="#22d3ee" radius={[8, 8, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="text-xs text-slate-300 space-y-1">
        <p><strong>Algorithm:</strong> {ev.algorithm}</p>
        <p><strong>Dataset:</strong> {ev.dataset_provenance} ({ev.dataset_rows} rows)</p>
      </div>
    </div>
  )
}
