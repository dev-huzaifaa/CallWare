import { useState, useRef, useEffect } from 'react'
import { Link } from 'react-router-dom'
import Layout from '../components/Layout'

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

function AskAI() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const handleAsk = async () => {
    const question = input.trim()
    if (!question || loading) return

    setMessages(prev => [...prev, { role: 'user', text: question }])
    setInput('')
    setLoading(true)

    try {
      const url = `${API_BASE}/ask?${new URLSearchParams({ query: question })}`
      const res = await fetch(url)
      if (!res.ok) throw new Error(`Request failed: ${res.status}`)
      const data = await res.json()
      setMessages(prev => [...prev, { role: 'assistant', text: data.answer }])
    } catch (err) {
      setMessages(prev => [...prev, { role: 'assistant', text: `Something went wrong: ${err.message}`, error: true }])
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleAsk()
    }
  }

  return (
    <Layout>
      <div className="h-full flex flex-col min-h-0 max-w-3xl mx-auto">
        <header className="mb-4 sm:mb-6 shrink-0">
        <Link to="/" className="text-text-muted text-xs hover:text-amber transition-colors">
  {'<- '}Back to Dashboard
</Link>
          <h1 className="font-display text-xl font-semibold mt-2">Ask about your calls</h1>
          <p className="text-text-muted text-sm mt-1">
            Ask questions grounded in your analyzed call data.
          </p>
        </header>

        <div className="flex-1 min-h-0 space-y-4 mb-4 overflow-y-auto scrollbar-hide">
          {messages.length === 0 && (
            <div className="bg-panel border border-hairline rounded-lg p-4">
              <p className="text-text-muted text-sm">
                Try something like: "which agents struggled with billing complaints this month?"
              </p>
            </div>
          )}

          {messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[90%] sm:max-w-[85%] rounded-lg px-4 py-2.5 text-sm leading-relaxed ${
                m.role === 'user'
                  ? 'bg-amber text-console font-medium'
                  : m.error
                    ? 'bg-negative/10 border border-negative/30 text-negative'
                    : 'bg-panel border border-hairline'
              }`}>
                {m.text}
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex justify-start">
              <div className="bg-panel border border-hairline rounded-lg px-4 py-2.5">
                <p className="text-text-muted text-sm font-mono">Thinking…</p>
              </div>
            </div>
          )}

          <div ref={bottomRef} />
        </div>

        <div className="flex flex-col sm:flex-row gap-2 shrink-0">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a question about your calls…"
            rows={1}
            className="flex-1 bg-panel border border-hairline rounded-md px-3 py-2.5 text-sm resize-none min-h-[44px] max-h-32 focus:outline-none focus:border-amber transition-colors scrollbar-hide"
          />
          <button
            onClick={handleAsk}
            disabled={!input.trim() || loading}
            className="bg-amber text-console font-medium text-sm px-4 py-2.5 rounded-md disabled:opacity-40 disabled:cursor-not-allowed hover:bg-amber/90 transition-colors w-full sm:w-auto"
          >
            Ask
          </button>
        </div>
      </div>
    </Layout>
  )
}

export default AskAI