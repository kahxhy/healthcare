import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'

export default function ProfilePage() {
  const { logout } = useAuth()
  const navigate = useNavigate()
  const [profile, setProfile] = useState({ full_name: '', age: '', phone: '', blood_group: '', known_conditions: '', allergies: '' })
  const [msg, setMsg] = useState('')

  useEffect(() => {
    api.get('/api/patient/profile').then((r) => setProfile(r.data.profile))
  }, [])

  const save = async (e) => {
    e.preventDefault()
    await api.put('/api/patient/profile', { ...profile, age: profile.age ? Number(profile.age) : null })
    setMsg('Profile updated!')
  }

  const removeAccount = async () => {
    if (!window.confirm('Delete your account and all data permanently?')) return
    await api.delete('/api/patient/account')
    logout()
    navigate('/')
  }

  return (
    <div className="max-w-xl mx-auto glass-card rounded-3xl p-6 space-y-4 text-sm">
      <h2 className="text-2xl font-bold text-white">Profile &amp; Privacy Settings</h2>
      {msg && <p className="text-xs text-cyan-300">{msg}</p>}
      <form onSubmit={save} className="space-y-3">
        <input value={profile.full_name || ''} onChange={(e) => setProfile({ ...profile, full_name: e.target.value })} placeholder="Full Name" className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-700" />
        <input type="number" value={profile.age || ''} onChange={(e) => setProfile({ ...profile, age: e.target.value })} placeholder="Age" className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-700" />
        <input value={profile.phone || ''} onChange={(e) => setProfile({ ...profile, phone: e.target.value })} placeholder="Phone" className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-700" />
        <input value={profile.blood_group || ''} onChange={(e) => setProfile({ ...profile, blood_group: e.target.value })} placeholder="Blood Group" className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-700" />
        <button type="submit" className="w-full py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 text-white font-semibold">Save Profile</button>
      </form>
      <button onClick={removeAccount} className="px-4 py-2 rounded-xl bg-rose-500/20 border border-rose-500/40 text-rose-300 text-xs">Delete Account</button>
    </div>
  )
}
