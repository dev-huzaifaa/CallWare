import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { supabase } from '../supabaseClient'
import Layout from '../components/Layout'
import ScoreDial from '../components/ScoreDial'

function StatusPill({ label, active }) {
  return (
    <span className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-xs font-medium ${
      active ? 'border-positive/40 bg-positive/10 text-positive' : 'border-hairline text-text-muted'
    }`}>
      <span className={`w-1.5 h-1.5 rounded-full ${active ? 'bg-positive' : 'bg-text-muted'}`} />
      {label}
    </span>
  )
}

function CallDetail() {
  const { id } = useParams()
  const [call, setCall] = useState(null)

  useEffect(() => {
    let intervalId

    async function fetchCall() {
      const { data } = await supabase.from('calls').select('*').eq('id', id).single()
      setCall(data)

      if (data?.overall_score != null || data?.scores?.status === 'failed') {
        if (intervalId) clearInterval(intervalId)
      }
    }

    fetchCall()
    intervalId = setInterval(fetchCall, 3000)

    return () => clearInterval(intervalId)
  }, [id])

  if (!call) return <Layout><p className="text-text-muted text-sm">Loading…</p></Layout>

  if (call.overall_score == null && call.scores?.status !== 'failed') {
    return (
      <Layout>
        <Link to="/" className="text-text-muted text-xs hover:text-amber transition-colors">
          {'<- '}Back to Dashboard
        </Link>
        <div className="flex flex-col items-center justify-center py-24">
          <div className="w-8 h-8 border-2 border-amber border-t-transparent rounded-full animate-spin mb-4" />
          <p className="font-display text-lg mb-1">Analyzing call…</p>
          <p className="text-text-muted text-sm">Transcribing and scoring — this usually takes 10-30 seconds.</p>
        </div>
      </Layout>
    )
  }

  const scores = call.scores || {}
  const utterances = call.transcript?.utterances || []

  return (
    <Layout>
      <div className="h-full flex flex-col min-h-0">
        <Link to="/" className="text-text-muted text-xs hover:text-amber transition-colors shrink-0">
          {'<- '}Back to Dashboard
        </Link>

        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mt-4 mb-4 sm:mb-6 shrink-0">
          <div>
            <h1 className="font-display font-bold text-2xl sm:text-3xl">{call.agent_name || 'Unknown'}</h1>
            <p className="text-text-muted text-sm mt-1">{call.customer_label} · {call.duration_seconds}s</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <StatusPill label="Greeting" active={scores.greeting_present} />
            <StatusPill label="Resolved" active={scores.issue_resolved} />
            <StatusPill label="Closing" active={scores.closing_present} />
          </div>
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-3 gap-4 md:gap-6 mb-4 sm:mb-6 shrink-0">
          <div className="col-span-1 xl:col-span-2 bg-panel border border-hairline rounded-xl p-4 sm:p-6 h-[240px]">
            <p className="text-amber text-xs font-medium mb-1">SENTIMENT ANALYSIS</p>
            <p className="text-text-muted text-sm mb-6">Dynamic emotional progression during interaction</p>
            <div className="flex items-end gap-1 h-28 overflow-x-auto scrollbar-hide">
              {utterances.map((u, i) => {
                const base = u.sentiment === 'POSITIVE' ? 75 : u.sentiment === 'NEGATIVE' ? 45 : 30
                const variation = (Math.sin(i * 1.7) + 1) / 2 * 20
                const h = base + variation
                const color = u.sentiment === 'POSITIVE' ? 'bg-positive' : u.sentiment === 'NEGATIVE' ? 'bg-negative' : 'bg-text-muted/40'
                return <div key={i} className={`w-2 rounded-full ${color}`} style={{ height: `${h}%` }} />
              })}
            </div>
          </div>

          <div className="bg-panel border border-hairline rounded-xl p-4 sm:p-6 flex flex-col items-center justify-center gap-4 h-[240px]">
            <ScoreDial score={call.overall_score} size="lg" />
            <p className="text-text-muted text-xs">Quality Score</p>
          </div>
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-3 gap-4 md:gap-6 flex-1 min-h-0">
          <div className="col-span-1 space-y-4 md:space-y-6 overflow-y-auto scrollbar-hide">
            {scores.resolution_summary && (
              <div className="bg-panel border border-hairline rounded-xl p-5">
                <p className="font-display font-medium mb-2">Resolution Summary</p>
                <p className="text-sm text-text-muted leading-relaxed">{scores.resolution_summary}</p>
              </div>
            )}
          </div>

          <div className="col-span-1 xl:col-span-2 bg-panel border border-hairline rounded-xl p-4 sm:p-5 h-full min-h-0 flex flex-col">
            <p className="font-display font-medium mb-4 shrink-0">Call Transcript</p>
            <div className="space-y-4 flex-1 overflow-y-auto min-h-0 scrollbar-hide">
              {utterances.map((u, i) => (
                <div key={i}>
                  <p className={`text-xs font-medium mb-1 ${u.speaker === 'A' ? 'text-amber' : 'text-text-muted'}`}>
                    {u.speaker === 'A' ? 'AGENT' : 'CUSTOMER'} · {i * 12}s
                  </p>
                  <p className="text-sm leading-relaxed">{u.text}</p>
                  {u.sentiment === 'NEGATIVE' && (
                    <span className="inline-block mt-1 text-xs text-negative bg-negative/10 border border-negative/20 rounded-full px-2 py-0.5">
                      Negative sentiment detected
                    </span>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </Layout>
  )
}
export default CallDetail