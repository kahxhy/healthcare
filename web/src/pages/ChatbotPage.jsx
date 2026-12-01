import React, { useEffect, useState } from 'react'
import api from '../services/api'

export default function ChatbotPage() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')

  const load = () => api.get('/api/chat/history').then((r) => setMessages(r.data.messages))
  useEffect(() => { load() }, [])

  const send = async (e) => {
    e.preventDefault()
    if (!input.trim()) return
    const text = input
    setInput('')
    await api.post('/api/chat/message', { message: text, include_context: true, consent_confirmed: true })
    load()
  }

  return (
    <div className="max-w-4xl mx-auto glass-card rounded-3xl p-6 space-y-4">
      <h2 className="text-xl font-bold text-white">AI Health Assistant</h2>
      <div className="h-80 overflow-y-auto space-y-3 p-4 rounded-2xl bg-slate-950/60 border border-slate-800 text-sm">
        {messages.map((m) => (
          <div key={m.id} className={`flex ${m.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-lg px-4 py-2 rounded-2xl ${m.sender === 'user' ? 'bg-cyan-600/30 text-white' : m.is_emergency ? 'bg-rose-600/30 border border-rose-500 text-rose-100' : 'bg-slate-900 text-slate-200'}`}>
              {m.message}
            </div>
          </div>
        ))}
      </div>
      <form onSubmit={send} className="flex gap-2">
        <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask a health or lab term question..." className="flex-1 px-4 py-2.5 rounded-xl bg-slate-900 border border-slate-700 text-sm" />
        <button type="submit" className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 text-white font-semibold text-sm">Send</button>
      </form>
    </div>
  )
}
