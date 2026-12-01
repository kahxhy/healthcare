import React from 'react'
import { Link } from 'react-router-dom'
import { ShieldAlert, FileText, Bot, ArrowRight } from 'lucide-react'

export default function LandingPage() {
  return (
    <div className="space-y-16 py-6">
      <section className="grid lg:grid-cols-2 gap-10 items-center">
        <div className="space-y-6">
          <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-500/10 border border-cyan-400/30 text-cyan-300 text-xs">
            AI-Powered Healthcare Assistance Platform
          </span>
          <h1 className="text-4xl sm:text-5xl font-extrabold text-white leading-tight">
            Your Health. Your Data.{' '}
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 via-blue-400 to-purple-400">
              Smarter Healthcare.
            </span>
          </h1>
          <p className="text-lg text-slate-300">
            Understand your symptoms and medical reports with AI-powered healthcare assistance.
          </p>
          <div className="flex flex-wrap gap-4">
            <Link to="/register" className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 text-white font-semibold text-sm">
              Get Started <ArrowRight className="w-4 h-4" />
            </Link>
            <a href="#features" className="px-6 py-3 rounded-xl glass-card text-cyan-300 text-sm font-medium">
              Explore Features
            </a>
          </div>
        </div>
        <div className="glass-card rounded-3xl p-8 space-y-4">
          <h3 className="text-lg font-bold text-white">Safety-First Healthcare Architecture</h3>
          <p className="text-sm text-slate-300">
            Combines red-flag emergency triage, PyMuPDF + OCR laboratory report extraction, and transparent educational ML insights.
          </p>
        </div>
      </section>

      <section id="features" className="grid md:grid-cols-3 gap-6">
        <div className="glass-card rounded-2xl p-6 space-y-2">
          <ShieldAlert className="w-7 h-7 text-cyan-400" />
          <h3 className="font-semibold text-white">Symptom Analysis &amp; Triage</h3>
          <p className="text-sm text-slate-300">Immediate 112 emergency warnings for red-flag symptoms and transparent ML pattern associations.</p>
        </div>
        <div className="glass-card rounded-2xl p-6 space-y-2">
          <FileText className="w-7 h-7 text-purple-400" />
          <h3 className="font-semibold text-white">Medical Report Extraction</h3>
          <p className="text-sm text-slate-300">Upload CBC, glucose, lipid, or thyroid PDFs/images and compare against printed reference ranges.</p>
        </div>
        <div className="glass-card rounded-2xl p-6 space-y-2">
          <Bot className="w-7 h-7 text-blue-400" />
          <h3 className="font-semibold text-white">AI Health Assistant</h3>
          <p className="text-sm text-slate-300">Plain-language medical term explanations and general precautions with consented context.</p>
        </div>
      </section>
    </div>
  )
}
