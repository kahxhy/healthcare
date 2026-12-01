import React, { useEffect, useState } from 'react'
import api from '../services/api'

export default function SymptomAnalysisPage() {
  const [catalog, setCatalog] = useState([])
  const [selected, setSelected] = useState([])
  const [search, setSearch] = useState('')
  const [mainSymptom, setMainSymptom] = useState('')
  const [duration, setDuration] = useState('1-3 days')
  const [severity, setSeverity] = useState('Moderate')
  const [notes, setNotes] = useState('')
  const [result, setResult] = useState(null)

  useEffect(() => {
    api.get('/api/symptoms/catalog').then((res) => setCatalog(res.data.symptoms))
  }, [])

  const toggle = (id) => {
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    const res = await api.post('/api/symptoms/analyze', {
      main_symptom: mainSymptom,
      additional_symptoms: selected,
      duration,
      severity,
      additional_notes: notes || null,
    })
    setResult(res.data)
  }

  return (
    <div className="space-y-6">
      <div className="glass-card rounded-3xl p-6 space-y-4">
        <h2 className="text-2xl font-bold text-white">Symptom Analysis &amp; Safety Triage</h2>
        <form onSubmit={handleSubmit} className="space-y-4 text-sm">
          <div className="grid sm:grid-cols-3 gap-4">
            <input required placeholder="Main symptom (e.g. Fever)" value={mainSymptom} onChange={(e) => setMainSymptom(e.target.value)} className="px-3.5 py-2.5 rounded-xl bg-slate-900 border border-slate-700" />
            <select value={duration} onChange={(e) => setDuration(e.target.value)} className="px-3.5 py-2.5 rounded-xl bg-slate-900 border border-slate-700">
              <option>Less than 24 hours</option><option>1-3 days</option><option>4-7 days</option><option>More than 1 week</option>
            </select>
            <select value={severity} onChange={(e) => setSeverity(e.target.value)} className="px-3.5 py-2.5 rounded-xl bg-slate-900 border border-slate-700">
              <option>Mild</option><option>Moderate</option><option>Severe</option>
            </select>
          </div>
          <input placeholder="Search additional symptoms..." value={search} onChange={(e) => setSearch(e.target.value)} className="w-full px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-700 text-xs" />
          <div className="flex flex-wrap gap-2 max-h-48 overflow-y-auto p-3 rounded-2xl bg-slate-900/60 border border-slate-800">
            {catalog.filter((s) => s.label.toLowerCase().includes(search.toLowerCase())).map((s) => (
              <button type="button" key={s.id} onClick={() => toggle(s.id)} className={`px-3 py-1 rounded-xl border text-xs ${selected.includes(s.id) ? 'border-cyan-400 bg-cyan-500/20 text-cyan-200' : 'border-slate-700 text-slate-300'}`}>
                {s.label}
              </button>
            ))}
          </div>
          <textarea rows={2} placeholder="Additional notes..." value={notes} onChange={(e) => setNotes(e.target.value)} className="w-full px-3.5 py-2.5 rounded-xl bg-slate-900 border border-slate-700" />
          <button type="submit" className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 text-white font-semibold">Run Safety Check &amp; Analysis</button>
        </form>
      </div>

      {result && (
        <div className="glass-card rounded-3xl p-6 space-y-4">
          {result.emergency_alert.is_emergency ? (
            <div className="p-4 rounded-2xl bg-rose-500/20 border border-rose-500 text-rose-100">
              <h3 className="font-bold text-lg">{result.emergency_alert.warning_message}</h3>
            </div>
          ) : (
            <div className="grid md:grid-cols-3 gap-4">
              {result.assessment.associations.map((a, idx) => (
                <div key={idx} className="p-4 rounded-2xl bg-slate-900/70 border border-slate-700">
                  <p className="font-semibold text-white text-sm">{a.pattern_name}</p>
                  <p className="text-xs text-cyan-400">Experimental Score: {a.relative_match_score}%</p>
                  <p className="text-xs text-slate-300 mt-1">{a.description}</p>
                </div>
              ))}
            </div>
          )}
          <p className="text-xs text-slate-400">{result.disclaimer}</p>
        </div>
      )}
    </div>
  )
}
