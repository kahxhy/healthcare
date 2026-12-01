import React from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import Navbar from './components/Navbar'
import { useAuth } from './context/AuthContext'
import LandingPage from './pages/LandingPage'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import DashboardPage from './pages/DashboardPage'
import SymptomAnalysisPage from './pages/SymptomAnalysisPage'
import ReportUploadPage from './pages/ReportUploadPage'
import CombinedAssessmentPage from './pages/CombinedAssessmentPage'
import ChatbotPage from './pages/ChatbotPage'
import HistoryPage from './pages/HistoryPage'
import MlPerformancePage from './pages/MlPerformancePage'
import ProfilePage from './pages/ProfilePage'

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="p-8 text-center text-sm text-slate-400">Loading...</div>
  return user ? children : <Navigate to="/login" replace />
}

export default function App() {
  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
          <Route path="/symptoms" element={<ProtectedRoute><SymptomAnalysisPage /></ProtectedRoute>} />
          <Route path="/reports" element={<ProtectedRoute><ReportUploadPage /></ProtectedRoute>} />
          <Route path="/combined" element={<ProtectedRoute><CombinedAssessmentPage /></ProtectedRoute>} />
          <Route path="/chat" element={<ProtectedRoute><ChatbotPage /></ProtectedRoute>} />
          <Route path="/history" element={<ProtectedRoute><HistoryPage /></ProtectedRoute>} />
          <Route path="/ml-metrics" element={<ProtectedRoute><MlPerformancePage /></ProtectedRoute>} />
          <Route path="/profile" element={<ProtectedRoute><ProfilePage /></ProtectedRoute>} />
        </Routes>
      </main>
    </div>
  )
}
