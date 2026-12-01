import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPass, setShowPass] = useState(false)
  const [error, setError] = useState('')
  const [info, setInfo] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await login(email, password)
      navigate('/dashboard')
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed')
    }
  }

  const handleForgot = async () => {
    if (!email) return setError('Enter your email first to request recovery.')
    const res = await api.post('/api/auth/forgot-password', { email })
    setInfo(res.data.message)
  }

  return (
    <div className="max-w-md mx-auto glass-card rounded-3xl p-8 space-y-5">
      <h2 className="text-2xl font-bold text-white">Sign In to HealthCare AI</h2>
      {error && <div className="p-3 rounded-xl bg-rose-500/20 border border-rose-500/40 text-xs text-rose-200">{error}</div>}
      {info && <div className="p-3 rounded-xl bg-cyan-500/20 border border-cyan-500/40 text-xs text-cyan-100">{info}</div>}
      <form onSubmit={handleSubmit} className="space-y-4">
        <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email address" className="w-full px-4 py-2.5 rounded-xl bg-slate-900 border border-slate-700 text-sm" />
        <div className="relative">
          <input type={showPass ? 'text' : 'password'} required value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" className="w-full px-4 py-2.5 rounded-xl bg-slate-900 border border-slate-700 text-sm pr-16" />
          <button type="button" onClick={() => setShowPass(!showPass)} className="absolute right-3 top-2.5 text-xs text-cyan-400">
            {showPass ? 'Hide' : 'Show'}
          </button>
        </div>
        <button type="submit" className="w-full py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 text-white font-semibold text-sm">
          Sign In
        </button>
      </form>
      <div className="flex justify-between text-xs text-slate-400">
        <button onClick={handleForgot} className="text-cyan-400 hover:underline">Forgot password?</button>
        <Link to="/register" className="text-cyan-400 hover:underline">Create account</Link>
      </div>
    </div>
  )
}
