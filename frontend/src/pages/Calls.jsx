import { useEffect, useState } from 'react'
import { supabase } from '../supabaseClient'
import { Link } from 'react-router-dom'
import Layout from '../components/Layout'
import PillWaveform from '../components/PillWaveform'

function ScoreBadge({ score }) {
  const color = score >= 7 ? 'text-positive border-positive/30 bg-positive/10'
    : score >= 4 ? 'text-amber border-amber/30 bg-amber/10'
    : 'text-negative border-negative/30 bg-negative/10'
  return (
    <span className={`font-mono text-sm px-3 py-1 rounded-full border ${color}`}>
      {score?.toFixed(1) ?? '—'}
    </span>
  )
}

function avatarColor(score) {
  if (score >= 7) return 'bg-positive/20 text-positive'
  if (score >= 4) return 'bg-amber/20 text-amber'
  return 'bg-negative/20 text-negative'
}

function Calls() {
  const [calls, setCalls] = useState([])
  const [search, setSearch] = useState('')
  const [minScore, setMinScore] = useState(0)

  useEffect(() => {
    async function fetchCalls() {
      const { data, error } = await supabase.from('calls').select('*').order('created_at', { ascending: false })
      if (!error) setCalls(data)
    }
    fetchCalls()
  }, [])

  const filtered = calls.filter(c =>
    (c.agent_name || '').toLowerCase().includes(search.toLowerCase()) &&
    (c.overall_score || 0) >= minScore
  )

  return (
    <Layout>
      <div className="h-full flex flex-col min-h-0">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4 sm:mb-6 shrink-0">
          <h1 className="font-display font-bold text-2xl sm:text-3xl">Calls</h1>
          <span className="text-text-muted text-sm">{filtered.length} of {calls.length}</span>
        </div>

        <div className="flex flex-col sm:flex-row sm:items-center gap-3 mb-4 sm:mb-6 shrink-0">
          <input
            type="text"
            placeholder="Search by agent..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="bg-panel border border-hairline rounded-lg px-4 py-2 text-sm w-full sm:w-64 focus:outline-none focus:border-amber/50"
          />
          <select
            value={minScore}
            onChange={e => setMinScore(Number(e.target.value))}
            className="bg-panel border border-hairline rounded-lg px-4 py-2 text-sm w-full sm:w-auto focus:outline-none focus:border-amber/50"
          >
            <option value={0}>All scores</option>
            <option value={7}>7.0+</option>
            <option value={4}>4.0+</option>
          </select>
        </div>

        <div className="bg-panel border border-hairline rounded-xl overflow-hidden flex-1 min-h-0 flex flex-col">
          <div className="flex-1 overflow-y-auto min-h-0 scrollbar-hide">
            {filtered.map(call => (
              <Link
                to={`/call/${call.id}`}
                key={call.id}
                className="flex flex-col sm:flex-row sm:items-center gap-3 sm:gap-4 px-4 sm:px-5 py-4 hover:bg-console/40 transition-colors border-b border-hairline last:border-0"
              >
                <div className={`w-9 h-9 rounded-full flex items-center justify-center text-xs font-medium shrink-0 ${avatarColor(call.overall_score)}`}>
                  {(call.agent_name || '?').slice(0, 2).toUpperCase()}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium truncate">{call.agent_name || 'Unknown'}</p>
                  <p className="text-xs text-text-muted">{call.duration_seconds}s · {new Date(call.created_at).toLocaleDateString()}</p>
                </div>
                <div className="hidden sm:block">
                  <PillWaveform utterances={call.transcript?.utterances} />
                </div>
                <ScoreBadge score={call.overall_score} />
              </Link>
            ))}
            {filtered.length === 0 && (
              <p className="text-text-muted text-sm px-5 py-8 text-center">No calls match your filters.</p>
            )}
          </div>
        </div>
      </div>
    </Layout>
  )
}
export default Calls