import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function RegisterPage() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    full_name: '', email: '', phone: '', age: '', gender: '', password: '', confirm_password: '', consent_accepted: false,
  })
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await register({ ...form, age: Number(form.age) })
      navigate('/dashboard')
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed')
    }
  }

  return (
    <div className="max-w-lg mx-auto glass-card rounded-3xl p-8 space-y-5">
      <h2 className="text-2xl font-bold text-white">Create Patient Account</h2>
      {error && <div className="p-3 rounded-xl bg-rose-500/20 border border-rose-500/40 text-xs text-rose-200">{error}</div>}
      <form onSubmit={handleSubmit} className="space-y-3 text-sm">
        <input required placeholder="Full Name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="w-full px-3.5 py-2.5 rounded-xl bg-slate-900 border border-slate-700" />
        <input type="email" required placeholder="Email Address" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full px-3.5 py-2.5 rounded-xl bg-slate-900 border border-slate-700" />
        <div className="grid grid-cols-3 gap-3">
          <input type="number" required min="1" max="120" placeholder="Age" value={form.age} onChange={(e) => setForm({ ...form, age: e.target.value })} className="px-3 py-2.5 rounded-xl bg-slate-900 border border-slate-700" />
          <select value={form.gender} onChange={(e) => setForm({ ...form, gender: e.target.value })} className="px-3 py-2.5 rounded-xl bg-slate-900 border border-slate-700">
            <option value="">Gender</option><option value="Female">Female</option><option value="Male">Male</option><option value="Other">Other</option>
          </select>
          <input placeholder="Phone (optional)" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="px-3 py-2.5 rounded-xl bg-slate-900 border border-slate-700" />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <input type="password" required minLength={8} placeholder="Password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="px-3 py-2.5 rounded-xl bg-slate-900 border border-slate-700" />
          <input type="password" required minLength={8} placeholder="Confirm Password" value={form.confirm_password} onChange={(e) => setForm({ ...form, confirm_password: e.target.value })} className="px-3 py-2.5 rounded-xl bg-slate-900 border border-slate-700" />
        </div>
        <label className="flex items-start gap-2 text-xs text-slate-300">
          <input type="checkbox" required checked={form.consent_accepted} onChange={(e) => setForm({ ...form, consent_accepted: e.target.checked })} className="mt-0.5 accent-cyan-400" />
          <span>I consent to HealthCare AI storing my health information securely for educational assistance.</span>
        </label>
        <button type="submit" className="w-full py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 text-white font-semibold">Create Account</button>
      </form>
    </div>
  )
}
