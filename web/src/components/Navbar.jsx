import React from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Activity, LogOut } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  return (
    <>
      <div className="bg-slate-950/90 border-b border-cyan-500/20 px-4 py-2 text-center text-xs text-slate-300">
        <span className="text-cyan-400 font-semibold">Medical Safety Notice:</span>{' '}
        HealthCare AI is an educational healthcare assistance tool. It does not provide a confirmed medical diagnosis or prescribe treatment. In an emergency, call{' '}
        <strong className="text-rose-400">112</strong> immediately.
      </div>
      <nav className="sticky top-0 z-40 glass-card border-b border-cyan-500/20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link to={user ? '/dashboard' : '/'} className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-cyan-400 to-indigo-600 flex items-center justify-center">
              <Activity className="w-5 h-5 text-white" />
            </div>
            <span className="font-bold text-lg text-white">
              HealthCare <span className="text-cyan-400">AI</span>
            </span>
          </Link>

          {!user ? (
            <div className="flex items-center gap-4 text-sm">
              <Link to="/" className="text-slate-300 hover:text-cyan-300">Home</Link>
              <Link to="/login" className="px-4 py-1.5 rounded-lg border border-cyan-500/30 text-cyan-300">Login</Link>
              <Link to="/register" className="px-4 py-1.5 rounded-lg bg-gradient-to-r from-cyan-500 to-indigo-600 text-white font-semibold">Register</Link>
            </div>
          ) : (
            <div className="flex items-center gap-3 text-xs sm:text-sm overflow-x-auto">
              <Link to="/dashboard" className="px-2.5 py-1.5 rounded-lg hover:bg-slate-800">Dashboard</Link>
              <Link to="/symptoms" className="px-2.5 py-1.5 rounded-lg hover:bg-slate-800">Symptoms</Link>
              <Link to="/reports" className="px-2.5 py-1.5 rounded-lg hover:bg-slate-800">Reports</Link>
              <Link to="/combined" className="px-2.5 py-1.5 rounded-lg hover:bg-slate-800">Combined</Link>
              <Link to="/chat" className="px-2.5 py-1.5 rounded-lg hover:bg-slate-800">AI Chat</Link>
              <Link to="/history" className="px-2.5 py-1.5 rounded-lg hover:bg-slate-800">History</Link>
              <Link to="/ml-metrics" className="px-2.5 py-1.5 rounded-lg hover:bg-slate-800 text-purple-300">ML Metrics</Link>
              <Link to="/profile" className="px-2.5 py-1.5 rounded-lg hover:bg-slate-800 text-cyan-300">Profile</Link>
              <button onClick={handleLogout} className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-rose-500/15 border border-rose-500/30 text-rose-300">
                <LogOut className="w-3.5 h-3.5" /> Logout
              </button>
            </div>
          )}
        </div>
      </nav>
    </>
  )
}
